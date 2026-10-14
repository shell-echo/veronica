#!/usr/bin/env python3
"""CT56 selected artifact assembly, never complete semantic conformance or a Gate."""
import gzip
import io
import json
import zlib
from pathlib import Path, PurePosixPath
import run as launcher

ROOT = Path(__file__).resolve().parent
s = launcher.load_checked('_ct56_subject', ROOT.parent / 'subject_v1/validate_subject.py',
    'b4ed2fb2aa591dc3deba877abdc321d8d4fa5d3c9ff66f67306903ae8dd2b02c')
launcher.checked(ROOT.parent / 'subject_v1/schemas/subject.schema.json',
    '33ea9a5bbab1b9552d7add0a06a93d9d397d4cda4d2d82a8a09e7922ec3133c1')
common, need, Rejection = s.common, s.need, s.Rejection
ASSEMBLY_SHA = '00ccf1fc48f3d6e45ac09d0f6cbadf8af9f17ff651ff336341b06f8116e37e0b'
GROUP_LIMIT = 384 * 1024
CORPUS_LIMIT = 10 * 1024 * 1024
ROLES = ('schema', 'fixture', 'conformance')
FORMAT = 'ct56-jcs-gzip-group-v1'
ENCODING = dict(kind='contract-encoding-revision', owner='Contract revision authority',
    id='ct56-fixture-encoding', revision='1', payload=dict(
        format=FORMAT, text='strict UTF-8, exact original bytes', json='RFC8785',
        compression='gzip level 9, mtime 0, empty filename', group_limit=GROUP_LIMIT,
        roles=list(ROLES), order='role order, then ASCII path; greedy bounded groups',
        status='unissued finite encoding; no runtime extraction'))
COMPATIBILITY = dict(kind='contract-compatibility-revision', owner='Contract revision authority',
    id='ct56-fixture-compatibility', revision='1', payload=dict(
        tier='internal_governed', consumer='offline Contract assembly validators',
        status='unissued', predecessor='none issued', compatibility='unresolved',
        migration='no issued consumer or persisted Contract state is migrated',
        mixed_authority='CT01-CT05 retain r26; explicit r27 semantic bridge pending',
        public_extension_promise=False, application_facing_promise=False))


def json_bytes(value, limit=GROUP_LIMIT):
    """Bound this string/integer JSON profile, then use the admitted JCS library."""
    budget = 0
    def visit(x, depth):
        nonlocal budget
        budget += 1
        need(depth <= 32 and budget <= limit, 'json-resource')
        if type(x) is str:
            try: budget += len(x.encode('utf-8', 'strict'))
            except UnicodeError: raise Rejection('parse', 'unicode') from None
        elif type(x) is int:
            need(abs(x) <= 2**53-1, 'json-number')
        elif x is None or type(x) is bool:
            pass
        elif type(x) is dict:
            for key, child in x.items():
                need(type(key) is str, 'json-key'); visit(key, depth+1); visit(child, depth+1)
        elif type(x) is list:
            for child in x: visit(child, depth+1)
        else:
            need(False, 'json-type')
        need(budget <= limit, 'json-resource')
    visit(value, 0)
    raw = common.rfc8785.dumps(value)
    need(len(raw) <= limit, 'json-resource')
    return raw


def parse(raw, limit=GROUP_LIMIT):
    need(type(raw) is bytes and len(raw) <= limit, 'json-resource')
    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, 'duplicate-key'); result[key] = value
        return result
    def forbidden(_):
        need(False, 'json-number')
    try:
        text = raw.decode('utf-8', 'strict')
        need(not text.startswith('\ufeff'), 'json-bom')
        value = json.loads(text, object_pairs_hook=pairs, parse_float=forbidden,
                           parse_constant=forbidden)
        json_bytes(value, limit)
        return value
    except Rejection:
        raise
    except (UnicodeError, ValueError, RecursionError, OverflowError):
        raise Rejection('parse', 'json') from None


def safe_path(path):
    need(type(path) is str and path.isascii() and len(path) <= 200 and
         '\\' not in path and '\x00' not in path and
         all(p not in ('', '.', '..') for p in path.split('/')) and
         not PurePosixPath(path).is_absolute(), 'file-path')


def assembly():
    raw = launcher.checked(ROOT / 'assembly.json', ASSEMBLY_SHA)
    value = parse(raw)
    need(set(value) == {'format', 'scope', 'candidates'} and
         value['format'] == 'ct56-selected-corpus-v1', 'assembly-shape')
    need(len(value['candidates']) == 55, 'candidate-closure')
    paths = set()
    for number, row in enumerate(value['candidates'], 1):
        need(set(row) == {'slice', 'directory', 'blueprint_revision', 'files'} and
             row['slice'] == f'CT{number:02}', 'candidate-order')
        safe_path(row['directory'])
        need('/' not in row['directory'], 'candidate-directory')
        need(row['blueprint_revision'] == 'veronica-blueprint-kernel-v1-revision-00' +
             ('26' if number <= 5 else '27'), 'candidate-authority')
        need(row['files'] and [x['path'] for x in row['files']] ==
             sorted(x['path'] for x in row['files']), 'file-order')
        for item in row['files']:
            need(set(item) == {'path', 'role', 'digest', 'length'}, 'file-descriptor')
            safe_path(item['path'])
            need(item['path'].startswith(row['directory'] + '/') and
                 item['path'] not in paths, 'file-identity')
            paths.add(item['path'])
            need(item['role'] == ('schema' if '/schemas/' in item['path'] else
                 'fixture' if '/fixtures/' in item['path'] else 'conformance'), 'file-role')
            need(type(item['length']) is int and 0 <= item['length'] <= 1048576,
                 'file-length')
    need(len(paths) == 457, 'file-closure')
    return value


def metadata(catalog):
    return {'metadata/assembly.json': json_bytes(catalog),
            'metadata/encoding.json': json_bytes(ENCODING),
            'metadata/compatibility.json': json_bytes(COMPATIBILITY)}


def descriptors(catalog):
    rows = {x['path']: x for c in catalog['candidates'] for x in c['files']}
    for path, raw in metadata(catalog).items():
        rows[path] = dict(path=path, role='conformance', digest=s.digest_bytes(raw), length=len(raw))
    return rows


def exact_finish(tree, files):
    expected = set(files)
    for name in files:
        expected.update(str(p) for p in PurePosixPath(name).parents if str(p) != '.')
    need(set(tree.before) == expected, 'physical-closure')
    tree.finish(files)


def read_corpus(root, catalog=None):
    """Read selected candidate trees with CT49 descriptor-anchored, bounded I/O."""
    catalog = assembly() if catalog is None else catalog
    # Do not accept a caller's rehashed subset or an alternative authority selection.
    need(catalog == assembly(), 'selected-corpus')
    result = {}; total = 0
    for candidate in catalog['candidates']:
        tree = None
        try:
            tree = s.SafeTree(str(Path(root) / candidate['directory']))
            names = []
            for item in candidate['files']:
                name = item['path'].split('/', 1)[1]; names.append(name)
                raw = tree.read(name, 1048576)
                need(len(raw) == item['length'] and s.digest_bytes(raw) == item['digest'], 'corpus-integrity')
                total += len(raw); need(total <= CORPUS_LIMIT, 'corpus-resource')
                result[item['path']] = raw
            exact_finish(tree, names)
        except OSError:
            raise Rejection('semantic', 'corpus-filesystem') from None
        finally:
            if tree is not None: tree.close()
    result.update(metadata(catalog))
    return result


def check_files(files, catalog):
    expected = descriptors(catalog)
    need(set(files) == set(expected), 'corpus-file-closure')
    total = 0
    for path, raw in files.items():
        row = expected[path]
        need(type(raw) is bytes and len(raw) == row['length'] and
             s.digest_bytes(raw) == row['digest'], 'corpus-integrity')
        total += len(raw); need(total <= CORPUS_LIMIT, 'corpus-resource')
    return expected


def compressed(raw):
    stream = io.BytesIO()
    with gzip.GzipFile(filename='', mode='wb', compresslevel=9, fileobj=stream, mtime=0) as out:
        out.write(raw)
    return stream.getvalue()


def expand(raw):
    need(type(raw) is bytes and len(raw) <= 1048576, 'compressed-resource')
    try:
        with gzip.GzipFile(fileobj=io.BytesIO(raw), mode='rb') as source:
            result = source.read(GROUP_LIMIT+1)
        need(len(result) <= GROUP_LIMIT, 'expanded-resource')
        need(compressed(result) == raw, 'noncanonical-gzip')
        return result
    except (OSError, EOFError, zlib.error):
        raise Rejection('parse', 'gzip') from None


def groups(files, catalog):
    expected = check_files(files, catalog)
    result = []
    for role in ROLES:
        entries = []
        def encode(rows): return json_bytes(dict(format=FORMAT, role=role, files=rows))
        for path in sorted(p for p in files if expected[p]['role'] == role):
            try: text = files[path].decode('utf-8', 'strict')
            except UnicodeError: raise Rejection('parse', 'corpus-unicode') from None
            entry = dict(expected[path], text=text)
            try: encode([*entries, entry])
            except Rejection as error:
                need(error.code == 'json-resource' and bool(entries), 'group-resource')
                result.append((role, compressed(encode(entries)))); entries = []
            entries.append(entry)
        if entries: result.append((role, compressed(encode(entries))))
    need(3 <= len(result) <= 64, 'group-count')
    return result


def source_ref(value):
    return {k: value[k] for k in ('kind', 'owner', 'id', 'revision')} | {'digest': s.digest_bytes(json_bytes(value))}


def package(files, catalog=None):
    """Create bytes only; never extract, execute or publish the contained corpus."""
    catalog = assembly() if catalog is None else catalog
    need(catalog == assembly(), 'selected-corpus')
    binary = {}; members = []
    for role, raw in groups(files, catalog):
        digest = s.digest_bytes(raw); path = s.member_path(role, digest)
        need(path not in binary, 'group-duplicate'); binary[path] = raw
        members.append(dict(role=role, path=path, digest=digest, length=len(raw)))
    document = s.make_subject('ContractRevision', 'ct56-fixture-contract-corpus', dict(
        blueprint=s.blueprint(), members=s.ordered(members),
        encoding=source_ref(ENCODING), compatibility=source_ref(COMPATIBILITY)))
    reference = s.subject_ref(document)
    binary[s.subject_path(reference)] = s.canonical_subject(document)
    binary['index.json'] = common.canonical_json(dict(format='ct49-package-v1', root=reference, subjects=[reference]))
    return document, binary


def fixture_context(document):
    """Explicit synthetic owner-current premise for tests, never live authentication."""
    reference = s.subject_ref(document)
    return dict(format='ct49-protected-cut-v1', root=reference,
        subjects=[dict(ref=reference, disposition='current')],
        sources=s.ordered([dict(ref=source_ref(x), disposition='current') for x in (ENCODING, COMPATIBILITY)]))


def schema_closure(files, catalog):
    expected = check_files(files, catalog)
    documents = {}
    for path, raw in files.items():
        if expected[path]['role'] != 'schema': continue
        doc = common.parse_json(raw)
        need(type(doc) is dict and doc.get('$schema') == common.DIALECT and
             type(doc.get('$id')) is str and doc['$id'].startswith('urn:veronica:') and
             doc['$id'] not in documents, 'schema-identity')
        s.c.Draft202012Validator.check_schema(doc); documents[doc['$id']] = doc
    registry = s.c.Registry(retrieve=s.c.no_retrieve).with_resources(
        (identity, s.c.Resource.from_contents(doc)) for identity, doc in documents.items())
    count = 0
    for identity, doc in documents.items():
        resolver = registry.resolver(identity)
        def walk(value, field_map=False):
            nonlocal count
            if type(value) is dict:
                if not field_map:
                    need(not any(k in value for k in ('format', '$dynamicRef', '$dynamicAnchor', '$anchor')),
                         'schema-feature')
                    if '$id' in value: need(value is doc, 'nested-schema-identity')
                    if '$ref' in value:
                        ref = value['$ref']; need(type(ref) is str, 'schema-reference')
                        try: resolver.lookup(ref)
                        except Exception: raise Rejection('semantic', 'schema-reference') from None
                        count += 1
                for key, child in value.items():
                    walk(child, not field_map and key in ('properties', '$defs', 'patternProperties', 'dependentSchemas'))
            elif type(value) is list:
                for child in value: walk(child)
        walk(doc)
    return dict(schemas=len(documents), references=count)


def verify(path, reference, context):
    """Actual CT49 resolution plus every subordinate file, schema and framing check."""
    catalog = assembly()
    resolved = s.resolve(path, reference, context)
    tree = None
    try:
        tree = s.SafeTree(path)
        doc = common.parse_json(tree.read(s.subject_path(reference)))
        need(doc['branch'] == 'ContractRevision', 'contract-branch')
        files = {}; selected = {'index.json', s.subject_path(reference)}
        for member in doc['content']['members']:
            raw = tree.read(member['path'], 1048576); selected.add(member['path'])
            expanded = expand(raw); group = parse(expanded)
            need(json_bytes(group) == expanded, 'noncanonical-group')
            need(type(group) is dict and set(group) == {'format', 'role', 'files'} and
                 group['format'] == FORMAT and group['role'] == member['role'] and
                 type(group['files']) is list and group['files'], 'group-shape')
            paths = []
            for row in group['files']:
                need(type(row) is dict and set(row) == {'path', 'role', 'digest', 'length', 'text'}, 'group-file')
                safe_path(row['path']); paths.append(row['path'])
                need(row['path'] not in files and row['role'] == group['role'] and
                     type(row['text']) is str and type(row['length']) is int, 'group-file-identity')
                content = row['text'].encode('utf-8', 'strict')
                need(len(content) == row['length'] and s.digest_bytes(content) == row['digest'], 'group-file-integrity')
                files[row['path']] = content
            need(paths == sorted(paths), 'group-file-order')
        tree.finish(selected)
        expected, binary = package(files, catalog)
        need(doc == expected and reference == s.subject_ref(expected), 'assembly-subject')
        # The repeated exact snapshot also checks the group split and bytes, not only content hashes.
        for name, raw in binary.items(): need(tree.read(name, 1048576) == raw, 'assembly-bytes')
        tree.finish(binary)
        schemas = schema_closure(files, catalog)
        return dict(corpus='CT01-CT55', candidates=55, candidate_files=457,
            metadata_files=3, group_members=len(doc['content']['members']),
            artifact_assembly='verified', **schemas, semantic_conformance='unresolved',
            compatibility='unresolved', upstream_tests_executed=False,
            candidate_runtime_standalone=False, authority_bridge='CT01-CT05 r26 to r27 pending',
            protected_current_cut=resolved['protected_current_cut'], **s.NO_GRANTS)
    except OSError:
        raise Rejection('semantic', 'assembly-filesystem') from None
    finally:
        if tree is not None: tree.close()


if __name__ == '__main__':
    import argparse
    import sys
    parser = argparse.ArgumentParser(); parser.add_argument('--self-test', action='store_true', required=True)
    parser.parse_args(); sys.path.insert(0, str(ROOT / 'tests'))
    from test_composition_contract import run_cases
    print(json.dumps(run_cases(), sort_keys=True))
