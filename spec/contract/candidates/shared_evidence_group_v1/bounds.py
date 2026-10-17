"""Private full-state accounting; native aggregate and segment limits stay fixed."""
from shared import base
CAPACITY={'aggregate-nodes','aggregate-depth','aggregate-size','history-limit','event-limit','state-limit','size','depth'}

def budget_state(value):
    """Lossless container tags without repeated scalar type wrappers.

    JSON already distinguishes null/bool/int/string. Containers stay tagged so
    user lists cannot collide with encoded tuples or maps. No owner field, key,
    repeated value or history entry is omitted. This is not an integrity codec.
    """
    active=set();count=0
    def project(item,depth):
        nonlocal count
        count+=1
        base.need(count<=200000,'aggregate-nodes')
        base.need(depth<=96,'aggregate-depth')
        kind=type(item)
        if item is None or kind in (bool,int,str):return item
        base.need(kind in (dict,list,tuple),'aggregate-value')
        identity=id(item);base.need(identity not in active,'aggregate-value')
        active.add(identity)
        try:
            if kind is dict:
                if all(type(key) is str for key in item):
                    return ['dict',{project(key,depth+1):project(item[key],depth+1) for key in sorted(item)}]
                pairs=[[project(key,depth+1),project(child,depth+1)] for key,child in item.items()]
                return ['map',sorted(pairs,key=lambda pair:base.l.a.raw(pair[0]))]
            return ['list' if kind is list else 'tuple',[project(child,depth+1) for child in item]]
        finally:active.remove(identity)
    return project(value,0)

def within_state(value,closing=False):
    try:return within(budget_state(value),closing)
    except base.ERRORS as error:
        if error.code in CAPACITY:return False
        raise

def within(value,closing=False):
    pending=[value];count=0
    while pending:
        item=pending.pop();count+=1
        if count>(200000 if closing else 180000):return False
        if type(item) is dict:pending.extend(item.keys());pending.extend(item.values())
        elif type(item) in (list,tuple):pending.extend(item)
    try:return len(base.l.a.raw(value))<=(32 if closing else 30)*1024*1024
    except base.ERRORS as error:
        if error.code in CAPACITY:return False
        raise
