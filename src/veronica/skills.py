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
CATALOG_DIGEST = '651472b208e8c55f5bfa6596073075f128a9d9d5a8d22853f6219748ea43386d'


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
    items = []
    for name, spec in listing.items():
        if set(spec['requires']) <= tools and (allowed is None or name in allowed):
            item = dict(name=name, **{k: spec[k] for k in ('version', 'description', 'requires')})
            if isinstance(spec.get('display_name'), str) and spec['display_name'].strip():
                item['display_name'] = spec['display_name'].strip()
            if isinstance(spec.get('display_name_i18n'), dict):
                item['display_name_i18n'] = dict(spec['display_name_i18n'])
            if isinstance(spec.get('description_i18n'), dict):
                item['description_i18n'] = dict(spec['description_i18n'])
            items.append(item)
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
    def _match_output_choice(choice: str) -> str:
        options = choice.split('|')
        for opt in options:
            if opt in names:
                return opt
        for opt in options:
            ext = Path(opt).suffix.lower()
            if ext in ('.pptx', '.docx', '.pdf', '.html', '.csv', '.png', '.md'):
                for candidate in names:
                    if Path(candidate).suffix.lower() == ext:
                        return candidate
        return ''

    if any(not _match_output_choice(choice) for choice in revision.manifest['outputs']):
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
        sources_name = 'sources.json' if 'sources.json' in parts else _match_output_choice('sources.json')
        report_name = 'report.md' if 'report.md' in parts else _match_output_choice('report.md')
        sources = json.loads(parts[sources_name])
        if not isinstance(sources, list) or not sources:
            raise ValueError('missing-sources')
        seen = set()
        raw_report = parts[report_name].decode()
        # Strip fenced code blocks, inline code, and Markdown links/images before extracting citation IDs
        # so regular Markdown links `[label](url)` or code snippets never trigger false unregistered-source errors.
        stripped_report = re.sub(r'```[\s\S]*?```', '', raw_report)
        stripped_report = re.sub(r'`[^`]+`', '', stripped_report)
        stripped_report = re.sub(r'!?\[[^\]]*\]\([^)]*\)', '', stripped_report)
        cited = set(re.findall(r'\[([A-Za-z0-9_-]+)\]', stripped_report)) - {'x', 'X'}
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
        html_name = 'index.html' if 'index.html' in parts else _match_output_choice('index.html')
        class Page(HTMLParser):
            def handle_starttag(self, tag, attrs):
                tags.add(tag.lower())
        tags = set()
        page = Page()
        page.feed(parts[html_name].decode())
        page.close()
        has_title = 'title' in tags
        has_heading = bool({'h1', 'h2'} & tags)
        has_container = bool({'main', 'section', 'article', 'div'} & tags)
        if not (has_title and has_heading and has_container):
            raise ValueError('incomplete-html')
    elif revision.name == 'data-analysis-viz':
        from decimal import Decimal, InvalidOperation
        csv_name = 'data.csv' if 'data.csv' in parts else _match_output_choice('data.csv')
        report_name = 'report.md' if 'report.md' in parts else _match_output_choice('report.md')
        raw_rows = list(csv.reader(StringIO(parts[csv_name].decode('utf-8-sig'))))
        if not raw_rows:
            raise ValueError('invalid-data-columns')
        fieldnames = [f.strip() for f in raw_rows[0]]
        if len(fieldnames) < 2 or any(not f for f in fieldnames) or len(set(fieldnames)) != len(fieldnames):
            raise ValueError('invalid-data-columns')
        data_rows = raw_rows[1:]
        if not data_rows:
            raise ValueError('data-report-mismatch')
        is_classic_schema = fieldnames == ['category', 'value', 'unit']
        # Parse all contiguous Markdown tables in report.md so rich multi-table reports still reconcile strictly
        tables: list[list[tuple[str, ...]]] = []
        cur_tbl: list[tuple[str, ...]] = []
        for line in parts[report_name].decode().splitlines():
            if line.startswith('|'):
                cur_tbl.append(tuple(s.strip() for s in line.strip('|').split('|')))
            elif cur_tbl:
                tables.append(cur_tbl)
                cur_tbl = []
        if cur_tbl:
            tables.append(cur_tbl)

        def _find_matching_tables(expected_header: tuple[str, ...]) -> list[list[tuple[str, ...]]]:
            out_tbls: list[list[tuple[str, ...]]] = []
            for tbl in tables:
                if (
                    len(tbl) >= 3
                    and tbl[0] == expected_header
                    and len(tbl[1]) == len(expected_header)
                    and all(re.fullmatch(r':?-{2,}:?', c) for c in tbl[1])
                ):
                    out_tbls.append(tbl)
            return out_tbls

        observed = Counter()
        if is_classic_schema:
            candidate_tbls = _find_matching_tables(('category', 'value', 'unit'))
            if not candidate_tbls:
                raise ValueError('invalid-report-table')
            for raw_row in data_rows:
                if len(raw_row) != 3:
                    raise ValueError('data-report-mismatch')
                cells = tuple(c.strip() for c in raw_row)
                try:
                    if not all(cells) or not Decimal(cells[1]).is_finite():
                        raise ValueError('data-report-mismatch')
                except InvalidOperation as exc:
                    raise ValueError('invalid-number') from exc
                observed[cells] += 1
            if not any(observed == Counter(tbl[2:]) for tbl in candidate_tbls):
                raise ValueError('data-report-mismatch')
        else:
            # General multi-column CSV validation: strict uniform row width (rejects short & extra rows),
            # rejects NaN/Inf even after currency/percent normalization, requires finite numeric data,
            # and reconciles against at least one matching Markdown table in report.md.
            candidate_tbls = _find_matching_tables(tuple(fieldnames))
            if not candidate_tbls:
                raise ValueError('invalid-report-table')
            saw_finite_number = False
            for raw_row in data_rows:
                if len(raw_row) != len(fieldnames):
                    raise ValueError('data-report-mismatch')
                cells = tuple(c.strip() for c in raw_row)
                if not any(cells):
                    raise ValueError('data-report-mismatch')
                for cell in cells:
                    cleaned = cell.replace(',', '').strip().lstrip('$€£¥').rstrip('%').strip()
                    if cleaned:
                        try:
                            dec = Decimal(cleaned)
                        except InvalidOperation:
                            pass
                        else:
                            if not dec.is_finite():
                                raise ValueError('invalid-number')
                            saw_finite_number = True
                observed[cells] += 1
            if not saw_finite_number:
                raise ValueError('invalid-number')
            if not any(observed == Counter(tbl[2:]) for tbl in candidate_tbls):
                raise ValueError('data-report-mismatch')
    elif revision.name in ('ppt-generation', 'document-export'):
        if revision.name == 'ppt-generation':
            name = 'deck.pptx' if 'deck.pptx' in parts else _match_output_choice('deck.pptx')
            preview_name = 'preview.png' if 'preview.png' in parts else _match_output_choice('preview.png')
        else:
            name = 'document.docx' if 'document.docx' in parts else _match_output_choice('document.docx')
            preview_name = ''
        if name and name in parts:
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
                        pres_root = parse_xml_strict(archive.read_member('ppt/presentation.xml'), 'ppt/presentation.xml')
                        sld_sz = pres_root.find('.//{*}sldSz')
                        slide_cy = int(sld_sz.get('cy', '5143500')) if sld_sz is not None else 5143500
                        ids = pres_root.findall('./{*}sldIdLst/{*}sldId')
                        slides = [targets.get(next((v for k, v in n.attrib.items() if k.endswith('}id')), None))
                                  for n in ids]
                        if not 1 <= len(ids) <= 100 or len(set(slides)) != len(ids):
                            raise ValueError('slide-count-mismatch')
                        for s_idx, slide in enumerate(slides, 1):
                            if not slide or not re.fullmatch(r'slides/slide[0-9]+\.xml', slide):
                                raise ValueError('missing-slide')
                            root = parse_xml_strict(archive.read_member('ppt/' + slide), 'ppt/' + slide)
                            is_cover = s_idx == 1
                            has_title = False
                            for shape in root.findall('.//{*}sp'):
                                txt = ' '.join(t.text.strip() for t in shape.findall('.//{*}t') if t.text and t.text.strip())
                                if not txt:
                                    continue
                                if any(node.get('type') in ('title', 'ctrTitle') for node in shape.findall('.//{*}ph')):
                                    has_title = True
                                    break
                                if len(txt) <= 180:
                                    cnv = shape.find('.//{*}cNvPr')
                                    sname = (cnv.get('name') or '') if cnv is not None else ''
                                    if re.search(r'(?:^|[\s_-])(?:title|heading|header)(?:$|[\s_-])|标题', sname, re.I):
                                        has_title = True
                                        break
                                    xfrm = shape.find('.//{*}xfrm')
                                    off = xfrm.find('{*}off') if xfrm is not None else None
                                    y_pos = int(off.get('y', '0')) if (off is not None and (off.get('y') or '').lstrip('-').isdigit()) else None
                                    sizes = [
                                        int(n.get('sz'))
                                        for n in list(shape.findall('.//{*}rPr')) + list(shape.findall('.//{*}defRPr'))
                                        if (n.get('sz') or '').isdigit()
                                    ]
                                    max_sz = max(sizes) if sizes else 0
                                    max_y = int(slide_cy * (0.60 if is_cover else 0.35))
                                    min_sz = 2200 if is_cover else 1800
                                    if y_pos is not None and 0 <= y_pos <= max_y and max_sz >= min_sz:
                                        has_title = True
                                        break
                            if not has_title:
                                raise ValueError('missing-slide-title')
                        script = Path(__file__).with_name('adapters').joinpath('slide_render_worker.py').read_text()
                        cmd = shlex.join(['python3', '-B', '-I', '-c', script, names[name]['path'], digest(data), str(len(ids))])
                        run = execute(command=cmd, capability='office', timeout_seconds=90)['exec']['result']
                        try:
                            rendered = json.loads(run.get('stdout') or '')
                        except (ValueError, TypeError) as exc:
                            raise ValueError('slide-render-unverified') from exc
                        if (run.get('exit_code') != 0 or run.get('truncated') or rendered !=
                                dict(source=digest(data), pages=len(ids), preview=digest(parts[preview_name]))):
                            raise ValueError('slide-render-unverified')
                    else:
                        text = ''.join(parse_xml_strict(archive.read_member('word/document.xml'), 'word/document.xml').itertext())
                        if any(h not in text for h in revision.manifest['headings']):
                            raise ValueError('missing-document-section')
            except (SafeArchiveError, BadZipFile, KeyError, ET.ParseError) as exc:
                raise ValueError('invalid-office-package') from exc
        pdf_name = 'document.pdf' if 'document.pdf' in parts else _match_output_choice('document.pdf')
        if revision.name == 'document-export' and pdf_name and pdf_name in parts:
            from veronica.adapters.document_conversion_boundary import convert
            status, text = convert(parts[pdf_name], '.pdf')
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
