"""Authored synthetic HTTP/SSE provider: SQLite persistence, one retained server socket."""
from http.server import BaseHTTPRequestHandler
from socketserver import UnixStreamServer
import json
from pathlib import Path
import sqlite3
import sys


def apply(db, request):
    identity,payload,op=request['id'],request['payload'],request['op']
    with db:
        prior=db.execute('SELECT payload,status,output FROM jobs WHERE id=?',(identity,)).fetchone()
        if prior:
            old,status,output=prior
            if old!=payload:status,output='conflict',''
        else:
            status='cancelled' if op=='cancel' else 'completed'
            output='' if status=='cancelled' else 'OK:'+payload.upper()
            db.execute('INSERT INTO jobs VALUES (?,?,?,?)',(identity,payload,status,output))
    return dict(id=identity,status=status,output=output)


def main():
    db=sqlite3.connect('provider.sqlite');db.execute('CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,payload TEXT,status TEXT,output TEXT)')
    token=sys.argv[1]
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_POST(self):
            if self.path!='/invoke' or self.headers.get('X-Fixture-Token')!=token:
                self.send_error(403);return
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=4096:self.send_error(413);return
            req=json.loads(self.rfile.read(size))
            if set(req)!={'id','payload','op'} or req['op'] not in ('invoke','cancel'):
                self.send_error(400);return
            if req['payload']=='INJECT_PRIVATE':
                reply=dict(id=req['id'],status='completed',output='OK',sqlite_row=1)
            elif req['payload']=='INJECT_WRONG_ID':
                reply=dict(id='foreign',status='completed',output='OK')
            else:reply=apply(db,req)
            payload=('event: result\ndata: '+json.dumps({'data':reply,'sqlite_driver':'stdlib'})+'\n\n').encode()
            self.send_response(200);self.send_header('Content-Type','text/event-stream');self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload)
    server=UnixStreamServer('provider.sock',Handler)
    print(json.dumps({'ready':True,'socket':'provider.sock','token':token}),flush=True)
    try:server.serve_forever(poll_interval=.05)
    finally:server.server_close();Path('provider.sock').unlink();db.close()


if __name__=='__main__':main()
