"""Server-owned declarative packages. Discovery never opens methodology files."""
from dataclasses import dataclass, asdict
from evidence_trust_r36.model import Ref
from collections import Counter
import re
import hashlib
import shlex
import json
from pathlib import Path
import time
from typing import Optional
from uuid import uuid4

from capability_governance_r36 import definitions as bd, governance_stores as cap
from data_handling_r36 import common as dc
from safety_guards_r36 import safety_stores as safety
from veronica import external_skills
from veronica.trust_runtime import LocalHmacTrustRuntime, make_ref as ref

ROOT = Path(__file__).resolve().parents[2] / 'extensions' / 'skills'
# Reviewed, closed distribution. A package cannot authorize a change to its own manifest.
CATALOG_DIGEST = '05bfd575432ce3a310b7b99fbe7226ea2ab8138d22647a816d8afcaa924c8432'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def catalog(root=ROOT):
    raw = (root / 'registry.json').read_bytes()
    if digest(raw) != CATALOG_DIGEST:
        raise PermissionError('untrusted-skill-registry')
    return json.loads(raw)


def discover(tools, allowed=None, *, include_external=False, external_allowed=None,
             extra_dir=None, extra_digest=None):
    try:
        listing = catalog()
    except OSError:
        listing = {}
    items = [dict(name=name, **{k: spec[k] for k in ('version', 'description', 'requires')})
             for name, spec in listing.items() if set(spec['requires']) <= tools
             and (allowed is None or name in allowed)]
    if include_external:
        # External skills are NEVER implicitly allowed: caller must provide explicit allowlist.
        if external_allowed is not None:
            ext_items = external_skills.discover_external_skills(
                tools,
                builtin_names=listing.keys(),
                allowed=external_allowed,
                extra_dir=extra_dir,
                expected_digest=extra_digest,
            )
            items.extend(ext_items)
    return items


@dataclass(frozen=True)
class SkillPackageRevision:
    name: str
    version: str
    revision: str
    manifest: dict
    guide: str
    template: str
    catalog_source: str = 'builtin'
    catalog_digest: str = CATALOG_DIGEST
    catalog_root: Optional[str] = None


def package(name, version, root=ROOT, *, extra_dir=None, extra_digest=None):
    if external_skills.is_external_skill_name(name):
        builtin_names = ()
        try:
            builtin_names = tuple(catalog(root).keys())
        except OSError:
            builtin_names = ()
        (
            ext_name,
            ext_ver,
            ext_rev,
            ext_manifest,
            ext_guide,
            ext_template,
            ext_cat_digest,
            ext_cat_root,
        ) = external_skills.load_external_package_snapshot(
            name,
            version,
            builtin_names=builtin_names,
            extra_dir=extra_dir,
            expected_digest=extra_digest,
        )
        return SkillPackageRevision(
            ext_name,
            ext_ver,
            ext_rev,
            ext_manifest,
            ext_guide,
            ext_template,
            catalog_source='external',
            catalog_digest=ext_cat_digest,
            catalog_root=str(ext_cat_root),
        )
    spec = catalog(root).get(name)
    if not spec or spec['version'] != version:
        raise ValueError('unknown-skill-revision')
    folder = root / name
    if folder.is_symlink() or set(p.name for p in folder.iterdir()) != set(spec['files']):
        raise PermissionError('skill-closure-mismatch')
    content = {}
    for filename, (length, checksum) in spec['files'].items():
        p = folder / filename
        if p.is_symlink() or not p.is_file() or p.stat().st_size != length:
            raise PermissionError('skill-file-mismatch')
        data = p.read_bytes()
        if digest(data) != checksum:
            raise PermissionError('skill-digest-mismatch')
        content[filename] = data.decode()
    revision = digest(json.dumps(spec, sort_keys=True).encode())
    return SkillPackageRevision(name, version, revision, json.loads(content['manifest.json']),
                                content['SKILL.md'], content['template.md'])


def authorize_revision(directory, owner, model, revision, *, revoke=False):
    """Record B07 definition and B14 permission to read guidance only, with local prototype trust."""
    now = int(time.time())
    tenant, principal, sid = owner
    key = uuid4().hex
    scope = ref('Scope Authority', digest(json.dumps(owner).encode()))
    lineage = dc.DataLineage(*(ref(dc.LINEAGE_OWNER, digest((role + value).encode()))
                              for role, value in [('app', 'delivery'), ('client', 'studio'),
                                                  ('tenant', tenant), ('principal', principal)]))
    ca = ref(bd.CAPABILITY_GOV_OWNER, 'declarative-skills')
    sa = ref(safety.SKILL_SAFETY_OWNER, 'packaged-skill-safety')
    issuer = ref(dc.BP03_AUTH_OWNER, 'session-authorization')
    trust = LocalHmacTrustRuntime()
    if revision.catalog_source == 'external':
        if not revision.catalog_digest or revision.catalog_digest == CATALOG_DIGEST:
            raise PermissionError('external-skill-catalog-digest-invalid')
        evidence = digest(json.dumps([
            revision.catalog_source,
            revision.catalog_digest,
            revision.name,
            revision.version,
            revision.revision,
            owner,
            model,
            'declarative_only',
            ['read-guidance'],
        ]).encode())
    else:
        evidence = digest(json.dumps([CATALOG_DIGEST, revision.revision, owner, model,
                                      'declarative_only', ['read-guidance']]).encode())
    path = directory / 'skills' / evidence
    try:
        path.mkdir(mode=0o700, parents=True)
        first = True
    except FileExistsError:
        first = False
    common = dict(scope=scope, lineage=lineage, create=first)
    registry = cap.CapabilityRegistryStore(path / 'registry.sqlite', authority=ca, **common)
    store = safety.SkillSafetyStore(path / 'safety.sqlite', authority=sa, **common)

    def frame(policy, execution, artifact, kind, signer, purpose):
        return trust.make_frame(policy_ref=policy, scope=scope, execution=execution, artifact=artifact,
            artifact_class=kind, issuer=signer, purpose=purpose, reader=policy,
            lineage_principal=lineage.principal, now=now)

    def request(store, authority, command, purpose):
        cmd = dc.seal_record(command, store.FORMAT)
        auth = dc.seal_record(dc.ActionAuthorization(ref(dc.BP03_AUTH_OWNER, 'auth-' + cmd.reference.identity),
            issuer, cmd.reference, lineage, now, now + 60, 'allowed'), store.FORMAT)
        return dict(selected=cmd, observed=cmd, authorization=auth,
                    auth_frame=frame(authority, cmd.reference, auth.reference, store.AUTH_CLASS, issuer, purpose),
                    lineage_ref=lineage.principal, now=now, verify=trust.verify)

    with trust.frame_scope():
        operations = ('read-guidance',)
        binding = path / 'binding.json'
        if first:
            grant = registry.register_capability(**request(registry, ca, cap.RegisterCapabilityCommand(
                ref(bd.CAPABILITY_GOV_OWNER, 'cap-' + key), scope, ca, lineage, 'guidance',
                operations, True, True, 'cap-' + key, now), 'capability-register')).entity
            definition = registry.register_skill(**request(registry, ca, cap.RegisterSkillCommand(
                ref(bd.CAPABILITY_GOV_OWNER, 'skill-' + key), scope, ca, lineage, revision.revision,
                grant.reference, operations, 'skill-' + key, now), 'skill-register')).entity
            req = request(store, sa, safety.IssueSkillSafetyCommand(
                ref(safety.SKILL_SAFETY_OWNER, 'check-' + key), scope, sa, lineage, 'decision-' + key,
                definition.reference, ref('Local Package Inspection', evidence), operations, (), 'safe',
                now, now + 3600, 'check-' + key, now), 'skill-safety-issue')
            proof = frame(sa, req['selected'].reference, definition.reference, 'capgov-current-skill',
                          ca, 'skill-safety-issue')
            decision = store.issue_decision(skill_definition=definition, skill_def_authority=ca,
                                            skill_def_frame=proof, **req).decision
            expected = decision.reference
            definition_ref = definition.reference
            with binding.open('x') as f:
                json.dump([asdict(expected), asdict(definition_ref)], f)
        else:
            if not binding.is_file():
                raise PermissionError('skill-binding-missing')
            expected, definition_ref = (Ref(**item) for item in json.loads(binding.read_bytes()))
        if revoke:
            return store.revoke_decision(**request(store, sa, safety.RevokeSkillSafetyCommand(
                ref(safety.SKILL_SAFETY_OWNER, 'revoke-' + key), scope, sa, lineage, expected.identity,
                'withdrawn', 'revoke-' + key, expected, now), 'skill-safety-revoke')).decision
        current_definition = registry.read_current(target_kind='skill', expected=definition_ref,
            frame=frame(ca, definition_ref, definition_ref, 'capgov-current-skill', ca, registry.READ_PURPOSE),
            reader=ca, lineage_ref=lineage.principal, now=now, verify=trust.verify)
        if current_definition.skill_identity != revision.revision or current_definition.declared_operations != operations:
            raise PermissionError('skill-definition-mismatch')
        current = store.read_current(expected=expected, frame=frame(sa, expected, expected,
            'skillsafe-current-decision', sa, store.READ_PURPOSE), reader=sa,
            lineage_ref=lineage.principal, now=now, verify=trust.verify)
        if (not safety.skill_safety_valid(current) or current.allowed_operations != operations
                or current.scanner_evidence_ref != ref('Local Package Inspection', evidence)
                or current.skill_definition_ref != definition_ref):
            raise PermissionError('skill-safety-denied')
        return current


def validate_set(revision, files, execute):
    """Check exact batch inputs. Bind preflight to publication by server-computed digests."""
    import csv
    from io import BytesIO, StringIO
    from urllib.parse import urlsplit
    from xml.etree import ElementTree as ET
    from zipfile import ZipFile, BadZipFile
    from veronica.adapters.artifact_blob_boundary import snapshot
    from veronica.adapters.artifact_scan_boundary import inspect_content
    from veronica.artifact_acceptance import describe

    names = {}
    bound = []
    for item in files:
        if not isinstance(item, dict) or not isinstance(item.get('path'), str):
            raise ValueError('invalid-skill-file')
        name = Path(item['path']).name
        if name in names:
            raise ValueError('duplicate-skill-output')
        names[name] = item
    if any(not set(choice.split('|')).intersection(names) for choice in revision.manifest['outputs']):
        raise ValueError('missing-skill-output')
    parts = {}
    total = 0
    for name, item in names.items():
        data, _ = snapshot(item['path'], execute)
        total += len(data)
        if total > 32 << 20:
            raise ValueError('skill-batch-limit')
        if item.get('expected_sha256', digest(data)) != digest(data):
            raise ValueError('source_changed')
        parts[name] = data
        bound.append(dict(item, expected_sha256=digest(data)))

    if revision.name == 'deep-research':
        sources = json.loads(parts['sources.json'])
        if not isinstance(sources, list) or not sources:
            raise ValueError('missing-sources')
        seen = set()
        cited = set(re.findall(r'\[([A-Za-z0-9_-]+)\]', parts['report.md'].decode()))
        for source in sources:
            if not isinstance(source, dict) or not all(isinstance(source.get(k), str) and source[k].strip()
                                                     for k in ('source_id', 'title', 'url')):
                raise ValueError('invalid-source')
            url = urlsplit(source['url'])
            if (url.scheme not in ('http', 'https') or not url.hostname or url.username is not None
                    or url.port not in (None, 80, 443) or source['source_id'] in seen or source['source_id'] not in cited):
                raise ValueError('invalid-source')
            seen.add(source['source_id'])
        if cited != seen:
            raise ValueError('unregistered-source')
    elif revision.name == 'frontend-design':
        from html.parser import HTMLParser
        class Page(HTMLParser):
            def handle_starttag(self, tag, attrs):
                tags.add(tag)
        tags = set()
        page = Page()
        page.feed(parts['index.html'].decode())
        page.close()
        if not {'title', 'h1', 'main'} <= tags:
            raise ValueError('incomplete-html')
    elif revision.name == 'data-analysis-viz':
        from decimal import Decimal, InvalidOperation
        rows = csv.DictReader(StringIO(parts['data.csv'].decode('utf-8-sig')))
        if rows.fieldnames != ['category', 'value', 'unit']:
            raise ValueError('invalid-data-columns')
        table = [tuple(s.strip() for s in line.strip('|').split('|')) for line in parts['report.md'].decode().splitlines()
                 if line.startswith('|')]
        if len(table) < 3 or table[0] != ('category', 'value', 'unit'):
            raise ValueError('invalid-report-table')
        observed = Counter()
        for row in rows:
            try:
                cells = tuple(row.get(key) for key in rows.fieldnames)
                if not all(cells) or not Decimal(row['value']).is_finite() or None in row:
                    raise ValueError('data-report-mismatch')
            except InvalidOperation as exc:
                raise ValueError('invalid-number') from exc
            observed[cells] += 1
        if observed != Counter(table[2:]):
            raise ValueError('data-report-mismatch')
    elif revision.name in ('ppt-generation', 'document-export'):
        name = 'deck.pptx' if revision.name == 'ppt-generation' else 'document.docx'
        if name in parts:
            data = parts[name]
            if inspect_content(data, describe(name, data)[1], subject=revision.revision).outcome != 'passed':
                raise ValueError('invalid-office-package')
            from veronica.safe_archive import ArchiveLimits, SafeArchiveError, SafeZipArchive, parse_xml_strict
            try:
                with SafeZipArchive(
                    data,
                    limits=ArchiveLimits(
                        max_members=2048,
                        max_total_uncompressed_bytes=48 * 1024 * 1024,
                        max_member_uncompressed_bytes=16 * 1024 * 1024,
                    ),
                ) as archive:
                    if name.endswith('.pptx'):
                        rels = parse_xml_strict(archive.read_member('ppt/_rels/presentation.xml.rels'), 'ppt/_rels/presentation.xml.rels')
                        targets = {r.get('Id'): r.get('Target', '') for r in rels}
                        ids = parse_xml_strict(archive.read_member('ppt/presentation.xml'), 'ppt/presentation.xml').findall('./{*}sldIdLst/{*}sldId')
                        slides = [targets.get(next((v for k, v in n.attrib.items() if k.endswith('}id')), None))
                                  for n in ids]
                        if not 1 <= len(ids) <= 100 or len(set(slides)) != len(ids):
                            raise ValueError('slide-count-mismatch')
                        for slide in slides:
                            if not slide or not re.fullmatch(r'slides/slide[0-9]+\.xml', slide):
                                raise ValueError('missing-slide')
                            root = parse_xml_strict(archive.read_member('ppt/' + slide), 'ppt/' + slide)
                            if not any(any(node.get('type') in ('title', 'ctrTitle') for node in shape.findall('.//{*}ph'))
                                       and ''.join(shape.itertext()).strip() for shape in root.findall('.//{*}sp')):
                                raise ValueError('missing-slide-title')
                        script = Path(__file__).with_name('adapters').joinpath('slide_render_worker.py').read_text()
                        cmd = shlex.join(['python3', '-B', '-I', '-c', script, names[name]['path'], digest(data), str(len(ids))])
                        run = execute(command=cmd, capability='office', timeout_seconds=90)['exec']['result']
                        try:
                            rendered = json.loads(run.get('stdout') or '')
                        except (ValueError, TypeError) as exc:
                            raise ValueError('slide-render-unverified') from exc
                        if (run.get('exit_code') != 0 or run.get('truncated') or rendered !=
                                dict(source=digest(data), pages=len(ids), preview=digest(parts['preview.png']))):
                            raise ValueError('slide-render-unverified')
                    else:
                        text = ''.join(parse_xml_strict(archive.read_member('word/document.xml'), 'word/document.xml').itertext())
                        if any(h not in text for h in revision.manifest['headings']):
                            raise ValueError('missing-document-section')
            except (SafeArchiveError, BadZipFile, KeyError, ET.ParseError) as exc:
                raise ValueError('invalid-office-package') from exc
        if 'document.pdf' in parts:
            from veronica.adapters.document_conversion_boundary import convert
            status, text = convert(parts['document.pdf'], '.pdf')
            if status != 'success' or any(h.encode() not in text for h in revision.manifest['headings']):
                raise ValueError('unverified-pdf-sections')
    elif revision.catalog_source == 'external':
        # Re-verify external catalog integrity & revocation at publication time (CAP-08)
        builtin_names = ()
        try:
            builtin_names = tuple(catalog().keys())
        except OSError:
            builtin_names = ()
        external_skills.assert_external_revision_not_revoked(
            name=revision.name,
            version=revision.version,
            revision=revision.revision,
            expected_catalog_digest=revision.catalog_digest,
            builtin_names=builtin_names,
            extra_dir=revision.catalog_root,
        )
        # Strict closed output set: reject ANY extra file not declared in outputs/optional_outputs
        declared_outputs = set()
        for choice in revision.manifest['outputs']:
            declared_outputs.update(choice.split('|'))
        for opt in revision.manifest.get('optional_outputs', ()):
            declared_outputs.add(opt)
        unexpected = set(names.keys()) - declared_outputs
        if unexpected:
            raise ValueError('unexpected-skill-output')
        for out_name, out_bytes in parts.items():
            _, out_repr = describe(out_name, out_bytes)
            if inspect_content(out_bytes, out_repr, subject=revision.revision).outcome != 'passed':
                raise ValueError('unsafe-skill-output')
    return bound
