import json
from pathlib import Path
import sqlite3
import sys
import unittest
HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE))
import boundary
import http_provider


class BoundaryTests(unittest.TestCase):
    def test_two_wire_formats_converge(self):
        value={'id':'x','status':'completed','output':'OK:VALUE'}
        http=('event: result\ndata: '+json.dumps({'data':value,'sqlite_driver':'stdlib'})+'\n\n').encode()
        stdio=json.dumps({'reply':value,'process_sequence':19})
        self.assertEqual(boundary.from_http(http,'x'),boundary.from_stdio(stdio,'x'))

    def test_private_wrong_identity_and_status_rejected(self):
        for value in ({'id':'x','status':'completed','output':'ok','pid':1},
                      {'id':'foreign','status':'completed','output':'ok'},
                      {'id':'x','status':'provider-running','output':'ok'},
                      {'id':'x','status':'completed','output':{'private':'object'}}):
            with self.assertRaises(ValueError):boundary.normalize(value,'x')

    def test_malformed_sse_rejected(self):
        for wire in (b'data: {}\n\n',b'event: secret\ndata: {}\n\n',b'event: result\ndata: {}\n\n'):
            with self.assertRaises(ValueError):boundary.from_http(wire,'x')

    def test_replacement_preserves_core_and_failed_calls_do_not_write(self):
        class Fake:
            def request(self,request):return dict(id=request['id'],status='completed',output='same')
        class Failed:
            def request(self,request):raise RuntimeError('unavailable')
        core=boundary.Consumer(Fake());core.invoke('x','p');before=list(core.facts)
        core.replace(Failed())
        with self.assertRaises(RuntimeError):core.invoke('y','p')
        self.assertEqual(core.facts,before)
        core.replace(Fake());core.invoke('x','p');self.assertEqual(core.facts,[before[0]]*2)

    def test_sqlite_idempotency_binding_and_cancel(self):
        db=sqlite3.connect(':memory:');db.execute('CREATE TABLE jobs(id TEXT PRIMARY KEY,payload TEXT,status TEXT,output TEXT)')
        try:
            request=dict(id='x',payload='a',op='invoke')
            self.assertEqual(http_provider.apply(db,request),dict(id='x',status='completed',output='OK:A'))
            self.assertEqual(http_provider.apply(db,request),dict(id='x',status='completed',output='OK:A'))
            self.assertEqual(http_provider.apply(db,dict(request,payload='b'))['status'],'conflict')
            self.assertEqual(db.execute('SELECT COUNT(*) FROM jobs').fetchone()[0],1)
            self.assertEqual(http_provider.apply(db,dict(id='c',payload='x',op='cancel'))['status'],'cancelled')
            self.assertEqual(http_provider.apply(db,dict(id='c',payload='x',op='invoke'))['status'],'cancelled')
        finally:db.close()


if __name__=='__main__':unittest.main()
