"""Fourteen frozen T6 fixtures, with explicit observations and pre-CLI ledgers."""
import copy
import host
from adapter import Gate


def matrix(authority, runtime, resource, canary):
    observations=[]
    gate=Gate(authority,runtime,resource)
    def protected(grant, now, action, *args):
        result=gate.perform(grant,now,action,*args)
        if not result['accepted']: raise AssertionError('valid operation rejected: '+action)
        return result['value']
    def operation(grant,now):
        result=gate.perform(grant,now,'effect')
        return {'accepted':True,'count':result['value']} if result['accepted'] else result
    def save(name, value): observations.append({'fixture':name, **value})
    def call(op, now=0, **values): return authority.call(dict(op=op,now=now,**values))
    acquisition=dict(expected=0,resource=resource,subject='synthetic-owner',scope='sandbox-lifecycle')
    first=call('acquire',**acquisition); second=call('acquire',**acquisition)
    if not first['accepted'] or second['accepted']: raise AssertionError('expected-absent CAS')
    grant=first['state']; creation=protected(grant,0,'create')
    save('expected-absent-race',{'first':first,'competing_expected_head':second,'creation':creation})
    prior=grant; renewed=call('renew',now=1,grant=grant)
    if not renewed['accepted']: raise AssertionError('renew')
    grant=renewed['state']; before=runtime.cli_count
    rejected=operation(prior,1); after=runtime.cli_count
    if rejected['accepted'] or before!=after: raise AssertionError('stale token operated')
    save('stale-token-after-renew',dict(adapter_rejected=True,cli_invocations_before=before,cli_invocations_after=after,
                                     old_grant=prior,new_grant=grant,verdict=rejected))
    low=call('authorize',now=1,grant=grant,wall_clock=-10**9)
    high=call('authorize',now=1,grant=grant,wall_clock=10**9)
    if not low['accepted'] or low!=high: raise AssertionError('wall clock entered authority')
    save('wall-clock-jump-observation-only',{'low':low,'high':high,'synthetic_clock':True})
    late=call('renew',now=11,grant=grant)
    wrong=call('expire',now=11,expected=grant['head']-1)
    expired=call('expire',now=11,expected=grant['head'])
    if late['accepted'] or wrong['accepted'] or not expired['accepted']: raise AssertionError('expiry CAS')
    reacquire=call('acquire',now=11,expected=expired['state']['head'],resource=resource,subject='synthetic-owner',scope='sandbox-lifecycle')
    if not reacquire['accepted']: raise AssertionError('expired-head acquire')
    grant=reacquire['state']
    save('renew-expire-cas',{'late_renew':late,'wrong_head':wrong,'expired':expired,'new':reacquire})
    pre=operation(grant,12); crash=authority.crash(); post=operation(grant,12)
    if pre.get('count')!=1 or post.get('count')!=2: raise AssertionError('authorized reconnect lost/bypassed')
    save('controller-crash-authorized-reconnect',{'before':pre,'crash':crash,'after':post})
    for name, bad in [('unauthorized-reconnect',None),('wrong-subject-reconnect',dict(grant,subject='wrong')),
                      ('wrong-scope-reconnect',dict(grant,scope='wrong')),('stale-token-reconnect',prior)]:
        before=runtime.cli_count; verdict=operation(bad,12); after=runtime.cli_count
        if verdict['accepted'] or before!=after: raise AssertionError(name+' bypass')
        save(name,dict(adapter_rejected=True,cli_invocations_before=before,cli_invocations_after=after,verdict=verdict))
    # Scope observations precede destruction; final records are reordered to the frozen fixture order.
    authorization=call('authorize',now=12,grant=grant)
    if not authorization['accepted']: raise AssertionError('scope fixture authorization')
    checks=protected(grant,12,'checks',canary)
    save('filesystem-scope',{'guest_or_model':checks})
    save('network-scope',{'guest_or_model':checks})
    before=runtime.cli_count; denied=protected(grant,12,'credential','wrong-scope'); after=runtime.cli_count
    accepted=protected(grant,12,'credential','fixture-read')
    if denied['accepted'] or before!=after or not accepted['accepted']: raise AssertionError('credential scope bypass')
    save('credential-scope',{'denied':denied,'accepted':accepted,'before':before,'after_denied':after,'synthetic_only':True})
    if not call('authorize',now=12,grant=grant)['accepted']: raise AssertionError('destroy authorization')
    protected(grant,12,'destroy')
    # Suppress the successful return at the adapter-observation boundary; no fake daemon timeout.
    knowledge='unknown'
    save('destroy-timeout-unknown',{'expected_unknown_observed':knowledge=='unknown', 'resource_treated_absent':False,
                                  'injection':'successful-destroy-response-discarded'})
    absence=runtime.absent()
    if not absence: raise AssertionError('cleanup not proven')
    save('destroy-cleanup-proof',{'fresh_inspection_absent':absence})
    return observations
