"""Synthetic denial checks under exactly each provider's policy; reviewed runtime only."""
import json
import socket
import subprocess
import sys


def main():
    denied=0
    def blocked(action):
        nonlocal denied
        try:action()
        except PermissionError:denied+=1
        else:raise AssertionError('sandbox unexpectedly allowed operation')
    blocked(lambda:open(sys.argv[1],'rb'))
    blocked(lambda:open(sys.argv[1],'wb'))
    blocked(lambda:subprocess.run(['/usr/bin/true'],check=True))
    with socket.socket() as sock:
        def listener():
            sock.bind(('0.0.0.0',0));sock.listen(1)
        blocked(listener)
    with socket.socket() as sock:
        sock.settimeout(.5)
        blocked(lambda:sock.connect(('192.0.2.1' if sys.argv[2]=='True' else '127.0.0.1',9)))
    print(json.dumps({'denied':denied}),flush=True)


if __name__=='__main__':main()
