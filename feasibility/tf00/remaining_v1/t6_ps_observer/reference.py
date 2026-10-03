"""Independent, non-durable lease/reference model; no mature isolation claims."""
import copy


class Reference:
    def __init__(self):
        self.current = None
        self.epoch = 0
        self.requests = []
        self.cli_count = 0
        self.effects = 0
        self.resource_present = False

    def call(self, request):
        self.requests.append(copy.deepcopy(request))
        s = self.current
        op = request['op']; t = request['now']
        valid = (s is not None and s['active'] and t < s['expires'] and isinstance(request.get('grant'), dict)
                 and {k: request['grant'].get(k) for k in ('resource','subject','scope','generation','token','head')}
                 == {k: s[k] for k in ('resource','subject','scope','generation','token','head')})
        if op == 'acquire':
            if request['expected'] != self.epoch or (s and s['active']):
                return {'accepted': False, 'reason': 'cas-conflict'}
            s = {k: request[k] for k in ('resource','subject','scope')}
            s.update(active=True, generation=1 if self.current is None else self.current['generation']+1, expires=t+10)
        elif op == 'expire':
            if s is None or not s['active'] or t < s['expires'] or request['expected'] != self.epoch:
                return {'accepted': False, 'reason': 'expiry-cas-rejected'}
            s = dict(s, active=False)
        elif op in ('renew','authorize'):
            if not valid: return {'accepted': False, 'reason': 'authorization-rejected'}
            if op == 'authorize': return {'accepted': True, 'state': copy.deepcopy(s)}
            s = dict(s, generation=s['generation']+1, expires=t+10)
        else:
            raise ValueError('unknown reference operation')
        self.epoch += 1
        s.update(head=self.epoch, token='reference-'+str(self.epoch))
        self.current = s
        return {'accepted': True, 'state': copy.deepcopy(s)}

    def crash(self):
        snapshot = copy.deepcopy(self.current)
        self.current = None
        self.current = snapshot
        return {'mode': 'reference-state-reload', 'physical_kill': False}

    def close(self):
        pass
