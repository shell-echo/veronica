import unittest,hashlib,json
import provider as p
A='Provider Lifecycle Authority'
def ident(n,rev=None,owner=A):
 d={'space':'provider','namespace_owner':owner,'local_identity':n}
 if rev:d['revision']=rev
 return d
def fact(kind='ProviderDefinitionRef',name='x',payload=None):
 if payload is None:
  payload={'name':'demo','scope':'tenant'} if kind=='ProviderDefinitionRef' else {'service':'demo','source':'projection'} if kind=='ExternalProviderServiceRef' else {'definition_ref':'d','external_service_ref':'s','port_profiles':['p'],'scope_ref':'scope','configuration_refs':['c']}
 return {'kind':kind,'issuer':A,'identity':ident(name,'v1'),'allocation':ident('alloc'),'lineage':{k:ident(k,'', 'Lineage Authority') for k in ('business_application','client_application','tenant','principal')},'scope':{'purpose':'provider-use','visibility':'tenant'},'payload':payload,'payload_digest':p.digest(p.canonical(payload))}
def key(v):return p.key(v)
class Provider(unittest.TestCase):
 def test_three_fact_kinds_require_exact_complete_content(self):
  for kind in p.KINDS.values():
   v=fact(kind);self.assertEqual(p.compare(v,v,key(v),key(v)).state,'revalidated')
 def test_expected_actual_bytes_and_key_are_independent(self):
  e=fact();a=fact(payload={'name':'other'});a['payload_digest']=p.digest(p.canonical(a['payload']))
  with self.assertRaises(ValueError):p.compare(e,a,key(e),key(e))
  with self.assertRaises(ValueError):p.compare(e,e,key(e),dict(key(e),identity=ident('other')))
 def test_payload_digest_and_future_ref_fail_closed(self):
  v=fact();v['payload_digest']='sha256:'+'0'*64
  with self.assertRaises(ValueError):p.encode(v)
  v=fact(payload={'binding':'future-activation'});v['payload_digest']=p.digest(p.canonical(v['payload']))
  with self.assertRaises(ValueError):p.encode(v)
 def test_foreign_key_namespace_rejects(self):
  v=fact();v['identity']['namespace_owner']='Foreign Authority'
  with self.assertRaises(ValueError):p.encode(v)
 def test_wrong_issuer_lineage_scope_and_kind_reject(self):
  for field in ('issuer','kind'):
   v=fact();v[field]='wrong'
   with self.assertRaises(ValueError):p.encode(v)
  v=fact();v['lineage'].pop('tenant')
  with self.assertRaises(ValueError):p.encode(v)
 def test_binding_payload_requires_all_association_refs(self):
  v=fact(kind='ProviderBindingRef',payload={'x':'1'});v['payload_digest']=p.digest(p.canonical(v['payload']))
  with self.assertRaises(ValueError):p.encode(v)
 def test_runtime_role_requires_binding_definition_and_basis_refs(self):
  bad={'role':'binding-bound-runtime','issuer':'Provider Lifecycle Authority','identity':ident('runtime-bad'),'refs':[{'kind':'ActivationRef','identity':ident('activation','v1')}]}
  with self.assertRaises(ValueError):p.encode(bad)
 def test_role_basis_and_runtime_are_immutable_distinct(self):
  basis={'role':'definition-bound-basis','issuer':'Provider Lifecycle Authority','identity':ident('basis'),'refs':[{'kind':k,'identity':ident(k,'v1')} for k in ('ProviderDefinitionRef','ExternalProviderServiceRef','CapabilityPortProfileRef','CapabilityScopeRef','ProviderConfigurationRevision')]}
  runtime={'role':'binding-bound-runtime','issuer':'Provider Lifecycle Authority','identity':ident('runtime'),'refs':[{'kind':'ProviderBindingRef','identity':ident('binding','v1')},{'kind':'ProviderDefinitionRef','identity':ident('definition','v1')},{'kind':'ProviderConfigurationRevision','identity':ident('basis','v1')}]}
  self.assertEqual(p.compare_role(basis,basis).state,'revalidated');self.assertEqual(p.compare_role(runtime,runtime).state,'revalidated')
  bad=dict(basis);bad['refs']=[{'kind':'Other','identity':ident('binding','v1')}]
  with self.assertRaises(ValueError):p.encode(bad)
  duplicate=dict(basis);duplicate['refs']=basis['refs']+[basis['refs'][0]]
  with self.assertRaises(ValueError):p.encode(duplicate)
  unknown=dict(runtime);unknown['refs']=runtime['refs']+[{'kind':'Other','identity':ident('other','v1')}]
  with self.assertRaises(ValueError):p.encode(unknown)
  for payload in ({'binding':'binding-v1'},{'definition':'definition-v1'},{'activation':'activation-v1'}):
   v=fact(payload=payload);v['payload_digest']=p.digest(p.canonical(payload))
   with self.assertRaises(ValueError):p.encode(v)
 def test_role_foreign_issuer_rejects(self):
  for role,refs in (
   ('definition-bound-basis',[{'kind':k,'identity':ident(k,'v1')} for k in ('ProviderDefinitionRef','ExternalProviderServiceRef','CapabilityPortProfileRef','CapabilityScopeRef','ProviderConfigurationRevision')]),
   ('binding-bound-runtime',[{'kind':k,'identity':ident(k,'v1')} for k in ('ProviderBindingRef','ProviderDefinitionRef','ProviderConfigurationRevision')]),
  ):
   x={'role':role,'issuer':'Foreign Authority','identity':ident(role),'refs':refs}
   with self.assertRaises(ValueError):p.encode(x)
 def test_role_foreign_identity_owner_rejects(self):
  x={'role':'definition-bound-basis','issuer':'Provider Lifecycle Authority','identity':ident('foreign','', 'Foreign Authority'),'refs':[{'kind':k,'identity':ident(k,'v1')} for k in ('ProviderDefinitionRef','ExternalProviderServiceRef','CapabilityPortProfileRef','CapabilityScopeRef','ProviderConfigurationRevision')]}
  with self.assertRaises(ValueError):p.encode(x)
 def test_role_drift_and_missing_refs_reject(self):
  x={'role':'definition-bound-basis','issuer':'Provider Lifecycle Authority','identity':ident('b'),'refs':[]}
  with self.assertRaises(ValueError):p.encode(x)
 def test_results_never_authorize_source_current_or_activation(self):
  r=p.compare(fact(),fact(),key(fact()),key(fact()));self.assertTrue(r.unresolved);self.assertFalse(r.usable);self.assertFalse(r.source_verified);self.assertFalse(r.current_verified);self.assertFalse(r.activation_authorized)
if __name__=='__main__':unittest.main()
