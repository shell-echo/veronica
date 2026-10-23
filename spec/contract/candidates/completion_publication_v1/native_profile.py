"""One explicit r28 registration specialization; no protocol copy or global patch."""
import ast
import copy
import hashlib
import sys
import types

BASE_PATH = 'spec/contract/candidates/publication_v1/validate_publication.py'
BASE_SHA = '92e376b0eca21b1ca36a0ddac6df8d558ce1fd93cf3cade666ecfad75433d9a1'
OWNER_GATE = "need(all(x['owner'] not in (PUBLICATION,INBOX,*[r[0] for r in ROLE_MAP.values()]) for x in self._streams.values()),'owner-role')"
STREAMS = {'context': 'BP01-Context', 'execution': 'BP01-Execution',
           'resource': 'BP04-ResourceLifecycle'}


def owner_policy(config):
    """Registration only: Resource is a destination, never a guard/source alias."""
    streams, routes = config['streams'], config['routes']
    if len(streams) != 3 or {row['id']: row['owner'] for row in streams} != STREAMS:
        return False
    if len(routes) != 2 or len({row['id'] for row in routes}) != 2:
        return False
    if {row['destination'] for row in routes} != {'execution', 'resource'}:
        return False
    return all(row['source'] == 'context' and row['external_idempotency'] is None and
               row['purpose'] == 'publish Context completion to '+row['destination'] for row in routes)


def specialize(tree):
    """Reject anything other than the single exact native constructor assertion."""
    before = ast.dump(tree, include_attributes=False)
    tree = copy.deepcopy(tree)
    models = [node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'Model']
    if len(models) != 1:
        raise RuntimeError('CT125 native Model shape')
    constructors = [node for node in models[0].body if isinstance(node, ast.FunctionDef) and node.name == '__init__']
    if len(constructors) != 1:
        raise RuntimeError('CT125 native constructor shape')
    calls = [node for node in ast.walk(constructors[0]) if isinstance(node, ast.Call) and
             isinstance(node.func, ast.Name) and node.func.id == 'need' and len(node.args) >= 2 and
             isinstance(node.args[1], ast.Constant) and node.args[1].value == 'owner-role']
    expected = ast.parse(OWNER_GATE).body[0].value
    if len(calls) != 1 or ast.dump(calls[0], include_attributes=False) != ast.dump(expected, include_attributes=False):
        raise RuntimeError('CT125 native owner gate drift')
    call = calls[0]
    original = call.args[0]
    call.args[0] = ast.copy_location(ast.parse('_ct125_owner_policy(self.config)', mode='eval').body, original)
    ast.fix_missing_locations(tree)
    after = ast.dump(tree, include_attributes=False)
    call.args[0] = original
    if ast.dump(tree, include_attributes=False) != before:
        raise RuntimeError('CT125 native extra AST change')
    call.args[0] = ast.copy_location(ast.parse('_ct125_owner_policy(self.config)', mode='eval').body, original)
    ast.fix_missing_locations(tree)
    return tree, dict(base_ast=hashlib.sha256(before.encode()).hexdigest(),
                     qualified_ast=hashlib.sha256(after.encode()).hexdigest(),
                     changed_condition='Model.__init__.owner-role', other_ast_unchanged=True)


def build(raw, base_path, publication_launcher):
    if hashlib.sha256(raw).hexdigest() != BASE_SHA:
        raise RuntimeError('CT125 native base bytes')
    tree, proof = specialize(ast.parse(raw))
    module = types.ModuleType('_ct125_qualified_publication')
    module.__file__ = str(base_path)  # Original Schema/catalog/root are still exact inputs.
    module._ct125_owner_policy = owner_policy
    previous = sys.modules.get('run')
    try:
        sys.modules['run'] = publication_launcher
        exec(compile(tree, str(base_path)+'::ct125-owner-profile', 'exec'), module.__dict__)
    finally:
        if previous is None:
            sys.modules.pop('run', None)
        else:
            sys.modules['run'] = previous
    if module.Model.__init__.__globals__['Model'] is not module.Model:
        raise RuntimeError('CT125 native reconstruction namespace')
    module.registration_proof = dict(proof, base_sha=BASE_SHA)
    return module
