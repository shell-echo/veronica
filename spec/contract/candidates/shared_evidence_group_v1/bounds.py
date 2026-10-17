"""Reserved capacity in the unchanged native aggregate codec."""
from shared import base
CAPACITY={'aggregate-nodes','aggregate-depth','aggregate-size','history-limit','event-limit','state-limit','size','depth'}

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
