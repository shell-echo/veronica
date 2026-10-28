"""Harness-only normalization; this is not a Veronica Contract."""
import json


def normalize(value,identity):
    if not isinstance(value,dict) or set(value)!={'id','status','output'}:
        raise ValueError('private or missing normalized fields')
    if value['id']!=identity or value['status'] not in ('completed','cancelled','conflict') or not isinstance(value['output'],str):
        raise ValueError('wrong normalized identity/status')
    return value


def from_http(body,identity):
    lines=body.decode().splitlines()
    if len(lines)!=3 or lines[0]!='event: result' or lines[2]!='' or not lines[1].startswith('data: '):
        raise ValueError('invalid SSE envelope')
    wrapped=json.loads(lines[1][6:])
    if set(wrapped)!={'data','sqlite_driver'}:raise ValueError('HTTP envelope')
    return normalize(wrapped['data'],identity)


def from_stdio(body,identity):
    wrapped=json.loads(body)
    if set(wrapped)!={'reply','process_sequence'}:raise ValueError('stdio envelope')
    return normalize(wrapped['reply'],identity)


class Consumer:
    def __init__(self,adapter):self.adapter=adapter;self.facts=[]
    def replace(self,adapter):self.adapter=adapter
    def invoke(self,identity,payload,op='invoke'):
        result=self.adapter.request(dict(id=identity,payload=payload,op=op))
        self.facts.append(dict(result))
        return result
