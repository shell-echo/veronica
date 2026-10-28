"""Durable one-shot records and controlled terminal cleanup/publication."""
import json
import os
from pathlib import Path
import signal


class Signals:
    def __init__(self):
        self.previous = {}

    def __enter__(self):
        try:
            for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGALRM):
                self.previous[sig] = signal.signal(sig,self.interrupted)
        except BaseException:
            self.__exit__(None,None,None)
            raise
        return self

    def interrupted(self, signum, frame):
        raise RuntimeError('interrupted-'+str(signum))

    def finalizing(self):
        # Handled termination becomes a terminal unknown; repeated TERM/INT cannot
        # interrupt owned-child reaping or atomic publication. SIGKILL is excluded.
        for sig in self.previous:
            signal.signal(sig,signal.SIG_IGN)
        signal.setitimer(signal.ITIMER_REAL,0)

    def __exit__(self, *exc):
        signal.setitimer(signal.ITIMER_REAL,0)
        for sig,old in self.previous.items():
            signal.signal(sig,old)


def exclusive_json(path, value):
    path = Path(path)
    pending = path.with_name('.'+path.name+'.pending')
    payload = (json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
    if len(payload)>4<<20:
        raise RuntimeError('record cap')
    fd = os.open(pending,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    try:
        at = 0
        while at<len(payload):
            count = os.write(fd,payload[at:])
            if count<=0:
                raise OSError('record short write')
            at += count
        os.fsync(fd)
    finally:
        os.close(fd)
    # link is atomic and refuses an existing destination; never replace raw bytes.
    os.link(pending,path)
    directory = os.open(path.parent,os.O_RDONLY)
    try:
        os.fsync(directory)
        pending.unlink()
        os.fsync(directory)
    finally:
        os.close(directory)


def finalize(record, cleanup, reducer, observation, result):
    """Caller keeps Signals.finalizing active until this returns."""
    try:
        cleanup()
    except BaseException as exc:
        record['errors'].append('cleanup: '+type(exc).__name__+': '+str(exc))
    # Always preserve raw observations before a potentially faulty reduction.
    exclusive_json(observation,record)
    try:
        record['reduction'] = reducer(record)
    except BaseException as exc:
        record['errors'].append('reduction: '+type(exc).__name__+': '+str(exc))
        record['reduction'] = {'T2':'unknown','T3':'unknown','reason':'reduction-failed'}
    exclusive_json(result,record)
    return 0 if not record['errors'] and record['cleanup'] else 2
