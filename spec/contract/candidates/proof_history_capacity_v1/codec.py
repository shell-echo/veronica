"""CT74 bounded, lossless private carriage; storage keys are never domain facts."""
import copy
import hashlib
import json
import re

import rfc8785

ENCODING='veronica-ct74-flat-proof-history-jcs-v1'
EXPANDED_NODES=1000000
NATIVE_NODES=200000
DEPTH=96
MIB=1024*1024
BUDGET_CONTEXT='sha256:'+'0'*64
_SHA=re.compile(r'sha256:[0-9a-f]{64}\Z')
_INTEGER=re.compile(r'-?(?:0|[1-9][0-9]{0,15})\Z')
_ESCAPE=re.compile(r'[\x00-\x1f"\\]')


class Invalid(ValueError): pass
class Capacity(ValueError): pass


def require(condition,reason):
    if not condition:raise Invalid(reason)


def _string_bytes(value,remaining):
    # Each occurrence pays for quotes, exact UTF-8 and JCS escapes. Never build
    # a complete encoded/escaped string while deciding whether it fits.
    if len(value)+2>remaining:raise Capacity('bytes')
    total=2
    for start in range(0,len(value),4096):
        chunk=value[start:start+4096]
        try:total+=len(chunk.encode('utf-8'))
        except UnicodeError as error:raise Invalid('canonical') from error
        for match in _ESCAPE.finditer(chunk):
            total+=1 if match.group() in '\b\t\n\f\r"\\' else 5
        if total>remaining:raise Capacity('bytes')
    return total


def measure(value,*,nodes=NATIVE_NODES,size=32*MIB,depth=DEPTH):
    """Count all occurrences, keys and containers before bounded canonicalization."""
    stack=[(value,0,False)];active=set();count=0;height=0;queued=1;cost=0
    while stack:
        item,level,leave=stack.pop()
        if leave:active.remove(id(item));continue
        queued-=1
        count+=1;height=max(height,level)
        if count>nodes:raise Capacity('nodes')
        if level>depth:raise Capacity('depth')
        kind=type(item)
        if kind in (dict,list):
            children_count=2*len(item) if kind is dict else len(item)
            if count+queued+children_count>nodes:raise Capacity('nodes')
            require(id(item) not in active,'cycle')
            cost+=2+max(0,len(item)-1)+(len(item) if kind is dict else 0)
            if cost>size:raise Capacity('bytes')
            active.add(id(item));stack.append((item,level,True))
            if kind is dict:
                require(all(type(key) is str for key in item),'key')
                children=[*item.keys(),*item.values()]
            else:children=item
            queued+=children_count
            stack.extend((child,level+1,False) for child in children)
        else:
            require(item is None or kind in (str,bool) or kind is int and abs(item)<=9007199254740991,'value')
            if kind is str:cost+=_string_bytes(item,size-cost)
            elif item is None:cost+=4
            elif kind is bool:cost+=4 if item else 5
            else:cost+=len(str(item))
            if cost>size:raise Capacity('bytes')
    try:data=rfc8785.dumps(value)
    except (ValueError,UnicodeError) as error:raise Invalid('canonical') from error
    require(len(data)==cost,'canonical-byte-accounting')
    return data,dict(nodes=count,bytes=cost,depth=height)


def context(config):
    data,_=measure(config,size=MIB)
    return 'sha256:'+hashlib.sha256(data).hexdigest()


def _context(value):require(type(value) is str and _SHA.fullmatch(value) is not None,'context')


def _digest(context,data):
    return 'sha256:'+hashlib.sha256(ENCODING.encode()+b'\0'+context.encode()+b'\0'+data).hexdigest()


def _ref(value):
    require(type(value) is dict and set(value)=={'digest','length'},'ref-shape')
    _context(value['digest'])
    require(type(value['length']) is int and 0<value['length']<=32*MIB,'ref-length')


def _factored(event):
    return (type(event) is dict and event.get('kind')=='ct72-activation-observation' and
        type(event.get('proof')) is dict and type(event['proof'].get('history')) is list)


def _total(rows,closing):
    nodes=1+sum(row['nodes'] for row in rows)
    size=2+max(0,len(rows)-1)+sum(row['bytes'] for row in rows)
    depth=max([0,*[1+row['depth'] for row in rows]])
    if nodes>EXPANDED_NODES:raise Capacity('expanded-nodes')
    if size>(32 if closing else 30)*MIB:raise Capacity('expanded-bytes')
    if depth>DEPTH:raise Capacity('expanded-depth')
    return dict(nodes=nodes,bytes=size,depth=depth)


def pack(events,owner_context,*,closing=False):
    require(type(closing) is bool,'closing')
    _context(owner_context)
    require(type(events) is list,'events-shape')
    if len(events)>(24 if closing else 23):raise Capacity('events')
    summaries=[];blocks={};raw_blocks={};wrappers=[]
    for event in events:
        _,summary=measure(event);summaries.append(summary)
        _total(summaries,closing)
        if _factored(event):
            refs=[]
            for value in event['proof']['history']:
                data,_=measure(value)
                reference=dict(digest=_digest(owner_context,data),length=len(data))
                identity=reference['digest']
                if identity in blocks:
                    require(raw_blocks[identity]==data,'collision')
                else:
                    raw_blocks[identity]=data
                    blocks[identity]=dict(ref=reference,value=copy.deepcopy(value))
                refs.append(copy.deepcopy(reference))
            template=dict(event,proof={key:value for key,value in event['proof'].items() if key!='history'})
            wrappers.append(dict(event=copy.deepcopy(template),history=refs))
        else:wrappers.append(dict(event=copy.deepcopy(event),history=None))
    wire=dict(encoding=ENCODING,context=owner_context,events=wrappers,
              blocks=[blocks[key] for key in sorted(blocks)])
    measure(wire,nodes=200000 if closing else 180000,size=(32 if closing else 30)*MIB)
    return wire


def _native_summary(base,blocks):
    # Restore the empty field first; compute all repeated block expansion before
    # copying any block. Only this exact proof.history path is interpreted.
    _,summary=measure(base)
    result=dict(nodes=summary['nodes']+sum(row['nodes'] for row in blocks),
        bytes=summary['bytes']+sum(row['bytes'] for row in blocks)+max(0,len(blocks)-1),
        depth=max([summary['depth'],*[3+row['depth'] for row in blocks]]))
    if result['nodes']>NATIVE_NODES:raise Capacity('native-nodes')
    if result['bytes']>32*MIB:raise Capacity('native-bytes')
    if result['depth']>DEPTH:raise Capacity('native-depth')
    return result


def unpack(wire,owner_context,*,closing=False):
    require(type(closing) is bool,'closing')
    _context(owner_context)
    original,_=measure(wire,nodes=200000 if closing else 180000,size=(32 if closing else 30)*MIB)
    require(type(wire) is dict and set(wire)=={'encoding','context','events','blocks'},'wire-shape')
    require(wire['encoding']==ENCODING and wire['context']==owner_context,'wire-context')
    require(type(wire['events']) is list and type(wire['blocks']) is list,'wire-tables')
    if len(wire['events'])>(24 if closing else 23):raise Capacity('events')
    blocks={};summaries={};previous=''
    for row in wire['blocks']:
        require(type(row) is dict and set(row)=={'ref','value'},'block-shape')
        _ref(row['ref']);identity=row['ref']['digest']
        require(identity>previous,'block-order-or-duplicate');previous=identity
        data,summary=measure(row['value'])
        require(row['ref']==dict(digest=_digest(owner_context,data),length=len(data)),'block-integrity')
        blocks[identity]=row;summaries[identity]=summary
    prepared=[];expanded=[];used=set()
    for row in wire['events']:
        require(type(row) is dict and set(row)=={'event','history'},'event-shape')
        template=row['event'];refs=row['history']
        if refs is None:
            require(not _factored(template),'unfactored-history')
            _,summary=measure(template);prepared.append((template,None))
        else:
            require(type(refs) is list and type(template) is dict and
                template.get('kind')=='ct72-activation-observation' and type(template.get('proof')) is dict and
                'history' not in template['proof'],'factored-shape')
            rows=[]
            for reference in refs:
                _ref(reference);identity=reference['digest']
                require(identity in blocks and reference==blocks[identity]['ref'],'unresolved-reference')
                used.add(identity);rows.append(summaries[identity])
            base=dict(template,proof=dict(template['proof'],history=[]))
            summary=_native_summary(base,rows);prepared.append((base,refs))
        expanded.append(summary);_total(expanded,closing)
    require(used==set(blocks),'extra-block')
    events=[]
    for template,refs in prepared:
        event=copy.deepcopy(template)
        if refs is not None:
            event['proof']['history']=[copy.deepcopy(blocks[ref['digest']]['value']) for ref in refs]
        events.append(event)
    # Deterministic factoring verifies full closure, ordering and every field;
    # no alternative interpretation or alias is silently normalized.
    rebuilt=pack(events,owner_context,closing=closing)
    require(measure(rebuilt,nodes=200000 if closing else 180000,size=(32 if closing else 30)*MIB)[0]==original,'noncanonical-carriage')
    return events


def room(history,event,action):
    require(type(history) is list,'history-shape')
    if len(history)>=(24 if action=='invalidate' else 23):return False
    try:
        pack([*history,event],BUDGET_CONTEXT,closing=action=='invalidate')
        return True
    except Capacity:return False


def dumps(wire,owner_context,*,closing=False):
    unpack(wire,owner_context,closing=closing)
    return measure(wire,nodes=200000 if closing else 180000,size=(32 if closing else 30)*MIB)[0]


def _unique(pairs):
    result={}
    for key,value in pairs:
        require(key not in result,'duplicate-json-key');result[key]=value
    return result


def loads(data,owner_context,*,closing=False):
    """Bound lexical nodes/depth/bytes before standard-library JSON allocation."""
    require(type(closing) is bool and type(data) is bytes,'wire-bytes')
    if len(data)>(32 if closing else 30)*MIB:raise Capacity('bytes')
    try:text=data.decode('utf-8')
    except UnicodeError as error:raise Invalid('utf8') from error
    index=0;level=0;count=0
    while index<len(text):
        char=text[index]
        if char in ' \t\r\n:,':index+=1;continue
        if char in '}]':
            level-=1;require(level>=0,'json-depth');index+=1;continue
        count+=1
        if count>(200000 if closing else 180000):raise Capacity('nodes')
        if level>DEPTH:raise Capacity('depth')
        if char in '[{':level+=1;index+=1;continue
        if char=='"':
            index+=1;escaped=False
            while index<len(text):
                current=text[index];index+=1
                if escaped:escaped=False
                elif current=='\\':escaped=True
                elif current=='"':break
            else:raise Invalid('json-string')
        else:
            require(char in '-0123456789tfn','json-token')
            start=index;limit=5 if char in 'tfn' else 17
            while index<len(text) and text[index] not in ',]} \t\r\n':
                index+=1
                require(index-start<=limit,'json-token-length')
            token=text[start:index]
            if char in 'tfn':require(token in ('true','false','null'),'json-token')
            else:
                require(_INTEGER.fullmatch(token) is not None,'json-integer')
                require(abs(int(token))<=9007199254740991,'json-integer-range')
    require(level==0,'json-depth')
    try:wire=json.loads(text,object_pairs_hook=_unique)
    except (ValueError,RecursionError) as error:raise Invalid('json') from error
    encoded=measure(wire,nodes=200000 if closing else 180000,size=(32 if closing else 30)*MIB)[0]
    require(encoded==data,'noncanonical-json')
    unpack(wire,owner_context,closing=closing)
    return wire
