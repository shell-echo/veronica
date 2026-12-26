"""Session-scoped immutable publication and current delivery checks."""
from contextlib import closing, contextmanager
import hashlib
from dataclasses import asdict
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sqlite3
import tempfile
import time
from uuid import uuid4

from veronica import skills
from veronica.artifact_authority import ArtifactAuthority, identity
from veronica.artifact_acceptance import AcceptanceRules, accept
from veronica.adapters.artifact_blob_boundary import ArtifactBlobs, output_path, snapshot
from veronica.adapters.artifact_scan_boundary import inspect_content, evaluate_predicates
from veronica.adapters.postgres_delivery_store import (
    capture_authority_bundle,
    compute_owner_hash,
    split_blob_chunks,
    verify_and_materialize_authority_bundle,
)
from veronica.trust_runtime import make_ref


def _digest(parts):
    return identity(json.dumps(parts, sort_keys=True, separators=(',', ':')))


def _subject(r):
    return _digest(([r['alias']] if 'alias' in r else []) + ([r['assets']] if 'assets' in r else []) + ([r['receipt']] if 'receipt' in r else []) + [r[k] for k in ('scope', 'artifact_id', 'revision_id', 'delivery_id', 'path', 'sha256',
                                    'byte_length', 'representation', 'media_type', 'closure_digest', 'expires',
                                    'request', 'accepted', 'filename', 'issued', 'source_version', 'predicates',
                                    'observation', 'previous', 'title', 'description', 'payload', 'turn_id', 'call_id', 'resources', 'criteria', 'task')])


class ArtifactDelivery:
    def __init__(
        self,
        root,
        owner,
        authorize,
        *,
        clock=time.time,
        scanner=inspect_content,
        ttl=3600,
        rules=AcceptanceRules(),
        pg_store=None,
    ):
        self.owner = owner
        self.root = Path(root) / 'delivery' / _digest([owner[0], owner[2]]) / _digest(owner)
        self.authorize = authorize
        self.clock = clock
        self.scanner = scanner
        self.ttl = ttl
        self.rules = rules
        self._pg_store = pg_store
        self.active_entries = set()
        # Each executor owns one request. Its steps precede the final message CAS.
        self.pending_revisions = set()
        self.task = None
        self.skill = None
        self.skill_check = None
        self.safety_refs = []

    def bind_task(self, task, rules):
        """Bind server-owned criteria once before the first invocation of a work order."""
        if self._pg_store is not None:
            if self.authorize() is not True:
                raise PermissionError('delivery-forbidden')
            saved_json, skill = self._pg_store.bind_task(self.owner, task, json.dumps(asdict(rules)))
            saved = json.loads(saved_json)
            self.rules = AcceptanceRules(tuple(saved['headings']), tuple(saved['columns']))
            self.task = task
            self.skill = skill
            return
        with self.transaction() as db:
            db.execute('CREATE TABLE IF NOT EXISTS criteria (task TEXT PRIMARY KEY, rules TEXT NOT NULL)')
            db.execute('INSERT OR IGNORE INTO criteria VALUES (?, ?)', (task, json.dumps(asdict(rules))))
            saved = json.loads(db.execute('SELECT rules FROM criteria WHERE task=?', (task,)).fetchone()[0])
            self.rules = AcceptanceRules(tuple(saved['headings']), tuple(saved['columns']))
            self.task = task
            db.execute('CREATE TABLE IF NOT EXISTS task_skills (task TEXT PRIMARY KEY, name TEXT, version TEXT, revision TEXT)')
            self.skill = db.execute('SELECT name, version, revision FROM task_skills WHERE task=?', (task,)).fetchone()

    def _bind_safety(self, db):
        db.execute('CREATE TABLE IF NOT EXISTS skill_proofs (task TEXT PRIMARY KEY, proofs TEXT)')
        proofs = json.dumps(self.safety_refs)
        db.execute('INSERT OR IGNORE INTO skill_proofs VALUES (?, ?)', (self.task, proofs))
        if db.execute('SELECT proofs FROM skill_proofs WHERE task=?', (self.task,)).fetchone()[0] != proofs:
            raise PermissionError('skill-decision-changed')

    def activate(self, name, version):
        if self.skill_check is None or not self.task:
            raise PermissionError('skill-access-unavailable')
        revision = self.skill_check(name, version)
        if self._pg_store is not None:
            if self.authorize() is not True:
                raise PermissionError('delivery-forbidden')
            self.skill = self._pg_store.activate_skill(
                self.owner,
                self.task,
                name,
                version,
                revision.revision,
                json.dumps(self.safety_refs),
            )
            return dict(ok=True, name=name, version=version, revision=revision.revision, guidance=revision.guide,
                        template=revision.template, required_outputs=revision.manifest['outputs'],
                        verification='Structural checks only. Rendering and visual quality require separate evidence.')
        with self.transaction() as db:
            db.execute('INSERT OR IGNORE INTO task_skills VALUES (?,?,?,?)', (self.task, name, version, revision.revision))
            self.skill = db.execute('SELECT name, version, revision FROM task_skills WHERE task=?', (self.task,)).fetchone()
            if self.skill != (name, version, revision.revision):
                raise PermissionError('task-skill-locked')
            self._bind_safety(db)
        return dict(ok=True, name=name, version=version, revision=revision.revision, guidance=revision.guide,
                    template=revision.template, required_outputs=revision.manifest['outputs'],
                    verification='Structural checks only. Rendering and visual quality require separate evidence.')

    @staticmethod
    def erase(root, tenant, session):
        directory = Path(root) / 'delivery' / _digest([tenant, session])
        if directory.exists():
            shutil.rmtree(directory)

    @contextmanager
    def transaction(self):
        if self.authorize() is not True:
            raise PermissionError('delivery-forbidden')
        self.root.mkdir(parents=True, mode=0o700, exist_ok=True)
        with closing(sqlite3.connect(self.root / 'catalog.sqlite', timeout=15)) as db, db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE IF NOT EXISTS deliveries (revision TEXT PRIMARY KEY, request TEXT UNIQUE, '
                       'document TEXT NOT NULL, entry TEXT)')
            yield db

    @staticmethod
    def public(row):
        return {k: v for k, v in row.items() if k not in ('subject', 'request', 'scope', 'scan', 'decision', 'payload', 'observation', 'predicates', 'source_version', 'resources', 'criteria', 'task')}

    def _validate(self, db, row, *, withdraw=None):
        if _subject(row) != row['subject']:
            raise PermissionError('delivery-subject-drift')
        now = int(self.clock())
        authority = ArtifactAuthority(self.root, self.owner, row, now)
        with authority.trust.frame_scope():
            recovered = authority.recover_withdrawals()
            scan = authority.current(require_eligible=row['status'] == 'available')
            if not withdraw and row['status'] == 'available' and now >= scan.valid_until:
                withdraw = 'expired'
            if withdraw and row['reason'] not in (withdraw, 'deleted'):
                authority.decide(scan, withdraw)
                row['status'] = 'revoked'
            if withdraw or recovered:
                db.execute('UPDATE deliveries SET document=? WHERE revision=?',
                           (json.dumps(row), row['revision_id']))
            if row['reason'] == 'deleted':
                blobs = ArtifactBlobs(self.root / 'blobs')
                for asset in row.get('assets', []):
                    blobs.delete(asset['asset_id'])
                blobs.delete(row['revision_id'])

    def _validate_pg(self, revision, *, withdraw=None):
        """Fail-closed r36 verification and crash-safe withdrawal/recovery over PostgreSQL."""
        pg = self._pg_store
        assert pg is not None
        owner_hash = compute_owner_hash(self.owner)

        if withdraw is not None:
            pg.mark_withdrawal_pending(self.owner, revision, withdraw)

        for _attempt in range(6):
            fetched = pg.fetch_revision_with_bundle(self.owner, revision)
            if fetched is None:
                raise KeyError('delivery-not-found')
            cat_rec, bundle = fetched
            row = json.loads(cat_rec.document)
            if row.get('revision_id') != revision:
                raise PermissionError('delivery-substitution')
            if _subject(row) != row.get('subject'):
                raise PermissionError('delivery-subject-drift')
            if bundle is None:
                raise PermissionError('delivery-authority-bundle-missing')
            decision_ref = row.get('decision')
            if not isinstance(decision_ref, dict) or not isinstance(decision_ref.get('digest'), str):
                raise PermissionError('delivery-authority-decision-missing')

            now = int(self.clock())
            with tempfile.TemporaryDirectory(prefix='veronica-pg-auth-') as tmp_dir:
                os.chmod(tmp_dir, 0o700)
                tmp_root = Path(tmp_dir)
                rev_dir = verify_and_materialize_authority_bundle(
                    bundle,
                    tmp_root,
                    expected_owner_hash=owner_hash,
                    expected_generation=cat_rec.generation,
                    expected_revision=revision,
                    expected_bundle_seq=cat_rec.authority_bundle_seq,
                    expected_subject_digest=row['subject'],
                    expected_decision_digest=decision_ref['digest'],
                )
                authority = ArtifactAuthority(tmp_root, self.owner, row, now, create=False)
                with authority.trust.frame_scope():
                    recovered = authority.recover_withdrawals()
                    scan = authority.current(require_eligible=row['status'] == 'available')
                    pending_reason = cat_rec.withdrawal_pending_reason
                    expected_pending = pending_reason
                    expected_intent_seq = cat_rec.withdrawal_intent_seq
                    effective_withdraw = pending_reason or withdraw
                    if withdraw == 'deleted' or pending_reason == 'deleted':
                        effective_withdraw = 'deleted'
                    if not effective_withdraw and row['status'] == 'available' and now >= scan.valid_until:
                        effective_withdraw = 'expired'
                        marked = pg.mark_withdrawal_pending(self.owner, revision, 'expired')
                        expected_pending = marked.withdrawal_pending_reason
                        expected_intent_seq = marked.withdrawal_intent_seq
                        if expected_pending == 'deleted':
                            # Concurrent `deleted` intent won; re-read immediately with `deleted` priority.
                            continue

                    mutated = bool(recovered) or (expected_pending is not None)
                    if effective_withdraw and row.get('reason') not in (effective_withdraw, 'deleted'):
                        authority.decide(scan, effective_withdraw)
                        row['status'] = 'revoked'
                        mutated = True

                    if not mutated:
                        return cat_rec, row

                    new_bundle = capture_authority_bundle(
                        rev_dir,
                        owner_hash=owner_hash,
                        generation=cat_rec.generation,
                        revision=revision,
                        bundle_seq=bundle.bundle_seq + 1,
                        subject_digest=row['subject'],
                        decision_digest=row['decision']['digest'],
                    )
                    purge_blob_ids = (
                        [row['revision_id'], *[a['asset_id'] for a in row.get('assets', [])]]
                        if row.get('reason') == 'deleted'
                        else []
                    )
                    committed = pg.commit_withdrawal_and_bundle(
                        owner=self.owner,
                        revision=revision,
                        expected_bundle_seq=bundle.bundle_seq,
                        expected_withdrawal_pending_reason=expected_pending,
                        expected_withdrawal_intent_seq=expected_intent_seq,
                        new_row=row,
                        new_bundle=new_bundle,
                        purge_blob_ids=purge_blob_ids,
                    )
                    if committed:
                        refreshed = pg.fetch_revision_with_bundle(self.owner, revision)
                        if refreshed is None:
                            raise KeyError('delivery-not-found')
                        return refreshed[0], row
        raise PermissionError('delivery-withdrawal-cas-exhausted')

    def _publish_pg(
        self,
        path,
        execute,
        *,
        key,
        expected_sha256=None,
        title='',
        description='',
        turn_id='',
        call_id='',
        execution_id='',
        previous_revision=None,
    ):
        pg = self._pg_store
        assert pg is not None
        captured_gen = pg.capture_active_generation(self.owner)
        # Perform sandbox snapshot, acceptance, content scanning, and chunking OUTSIDE PG locks.
        data, version = snapshot(path, execute)
        digest = hashlib.sha256(data).hexdigest()
        if expected_sha256 is not None and digest != expected_sha256:
            raise ValueError('source_changed')
        media, representation, resources, assets = accept(path, data, execute, self.rules)
        payload_parts = [path, digest, title, description, expected_sha256, resources, asdict(self.rules), turn_id, call_id]
        if previous_revision is not None:
            payload_parts.append(previous_revision)
        payload = _digest(payload_parts)
        request = _digest([self.owner, key])

        revision = 'rev_' + uuid4().hex
        now = int(self.clock())
        main_sha, main_chunks = split_blob_chunks(data)
        blob_entries = [(revision, len(data), main_sha, main_chunks)]
        manifest = []
        for relative, (mime, raw) in assets.items():
            asset_id = 'rev_' + uuid4().hex
            asset_sha, asset_chunks = split_blob_chunks(raw)
            blob_entries.append((asset_id, len(raw), asset_sha, asset_chunks))
            manifest.append(dict(
                asset_id=asset_id,
                relative=relative,
                media_type=mime,
                sha256=asset_sha,
                byte_length=len(raw),
            ))

        tenant, _, session = self.owner
        scope = make_ref('Artifact Governance Scope', identity(tenant + '/' + session)).digest
        subject = _digest([self.owner, revision, version, path, digest, representation, request])
        try:
            observation = self.scanner(data, representation, subject=subject, resources=resources)
        except (TimeoutError, OSError):
            observation = inspect_content(data, representation, subject=subject, timeout=0)
        finished = int(self.clock())
        predicates = evaluate_predicates(
            data,
            representation,
            observation,
            scope=scope,
            subject=subject,
            authorized=self.authorize() is True,
            now=finished,
            expires=now + self.ttl,
            resources=resources,
        )

        # Lock-free prepare -> SQLite authority backup in caller thread -> pure-SQL CAS commit with retry.
        for _attempt in range(6):
            ctx = pg.prepare_publish_context(
                owner=self.owner,
                expected_generation=captured_gen,
                request=request,
                payload=payload,
                path=path,
                turn_id=turn_id,
                task=self.task,
                expected_skill=self.skill,
                previous_revision=previous_revision,
                active_entries=self.active_entries,
                pending_revisions=self.pending_revisions,
            )
            if ctx.existing_row is not None:
                if self.authorize() is not True:
                    raise PermissionError('delivery-forbidden')
                _, validated = self._validate_pg(ctx.existing_row['revision_id'])
                if self.authorize() is not True:
                    raise PermissionError('delivery-forbidden')
                return self.public(validated)

            prev = ctx.prev_row
            if prev is not None and _subject(prev) != prev.get('subject'):
                raise PermissionError('delivery-head-drift')

            ordinal = ctx.expected_max_ordinal + 1
            row = dict(
                artifact_id=prev['artifact_id'] if prev else 'art_' + uuid4().hex,
                previous=prev['revision_id'] if prev else None,
                source_version=version,
                assets=manifest,
                resources=resources,
                criteria=asdict(self.rules),
                task=self.task,
                turn_id=turn_id,
                call_id=call_id,
                revision_id=revision,
                issued=now,
                predicates=predicates,
                observation=asdict(observation),
                delivery_id='del_' + uuid4().hex,
                path=path,
                filename=PurePosixPath(path).name,
                scope=scope,
                request=request,
                payload=payload,
                title=title,
                description=description,
                sha256=digest,
                byte_length=len(data),
                media_type=media,
                representation=representation,
                closure_digest=observation.closure,
                accepted=True,
                acceptance='passed',
                expires=now + self.ttl,
            )
            row['alias'] = f'a{ordinal}'
            if execution_id:
                row['receipt'] = dict(
                    alias=f'[r{ordinal}]',
                    execution_id=execution_id,
                    tool_call_id=call_id,
                    input_digest=payload,
                    output_digest=digest,
                    revision_id=revision,
                    exit_code=0,
                    operation='sandbox-file-read',
                    rule_version='delivery-structure-1',
                    skill_revision=self.skill[2] if self.skill else None,
                    safety_refs=self.safety_refs,
                )
            row['subject'] = _subject(row)

            # Build r36 authority stores and SQLite backup OUTSIDE any PG lock or asyncpg event loop.
            with tempfile.TemporaryDirectory(prefix='veronica-pg-pub-') as tmp_dir:
                os.chmod(tmp_dir, 0o700)
                tmp_root = Path(tmp_dir)
                authority = ArtifactAuthority(tmp_root, self.owner, row, finished, create=True)
                with authority.trust.frame_scope():
                    authority.record(observation)
                bundle = capture_authority_bundle(
                    tmp_root / revision,
                    owner_hash=ctx.owner_hash,
                    generation=ctx.generation,
                    revision=revision,
                    bundle_seq=1,
                    subject_digest=row['subject'],
                    decision_digest=row['decision']['digest'],
                )

            if self.authorize() is not True:
                raise PermissionError('delivery-forbidden')

            outcome, committed_row = pg.commit_prepared_publish(
                owner=self.owner,
                expected_generation=captured_gen,
                expected_max_ordinal=ctx.expected_max_ordinal,
                request=request,
                payload=payload,
                path=path,
                task=self.task,
                expected_skill=self.skill,
                previous_revision=previous_revision,
                row=row,
                ordinal=ordinal,
                bundle=bundle,
                blob_entries=blob_entries,
                created_at=now,
                authorize=self.authorize,
            )
            if outcome == 'created':
                assert committed_row is not None
                self.pending_revisions.add(committed_row['revision_id'])
                return self.public(committed_row)
            if outcome == 'existing':
                assert committed_row is not None
                if self.authorize() is not True:
                    raise PermissionError('delivery-forbidden')
                _, validated = self._validate_pg(committed_row['revision_id'])
                if self.authorize() is not True:
                    raise PermissionError('delivery-forbidden')
                return self.public(validated)
            # outcome == 'retry': another replica published concurrently; loop and re-prepare with new ordinal/head.
        raise PermissionError('delivery-publish-cas-exhausted')

    def publish(self, path, execute, *, key, expected_sha256=None, title='', description='', turn_id='', call_id='', execution_id='', previous_revision=None):
        path = output_path(path)
        if not isinstance(key, str) or not key:
            raise ValueError('invalid-idempotency-key')
        if self.authorize() is not True:
            raise PermissionError('delivery-forbidden')
        if self._pg_store is not None:
            return self._publish_pg(
                path,
                execute,
                key=key,
                expected_sha256=expected_sha256,
                title=title,
                description=description,
                turn_id=turn_id,
                call_id=call_id,
                execution_id=execution_id,
                previous_revision=previous_revision,
            )
        data, version = snapshot(path, execute)
        digest = hashlib.sha256(data).hexdigest()
        if expected_sha256 is not None and digest != expected_sha256:
            raise ValueError('source_changed')
        media, representation, resources, assets = accept(path, data, execute, self.rules)
        payload_parts = [path, digest, title, description, expected_sha256, resources, asdict(self.rules), turn_id, call_id]
        if previous_revision is not None:
            payload_parts.append(previous_revision)
        payload = _digest(payload_parts)
        request = _digest([self.owner, key])
        with self.transaction() as db:
            if self.task:
                current = db.execute('SELECT name, version, revision FROM task_skills WHERE task=?', (self.task,)).fetchone()
                if current != self.skill:
                    raise PermissionError('task-skill-changed')
            found = db.execute('SELECT document FROM deliveries WHERE request=?', (request,)).fetchone()
            if found:
                row = json.loads(found[0])
                if row['payload'] != payload:
                    raise ValueError('delivery-idempotency-conflict')
                self._validate(db, row)
                return self.public(row)
            revision = 'rev_' + uuid4().hex
            now = int(self.clock())
            blobs = ArtifactBlobs(self.root / 'blobs')
            manifest = []
            blobs.put(revision, data)
            try:
                for relative, (mime, raw) in assets.items():
                    asset_id = 'rev_' + uuid4().hex
                    blobs.put(asset_id, raw)
                    manifest.append(dict(asset_id=asset_id, relative=relative, media_type=mime,
                                         sha256=hashlib.sha256(raw).hexdigest(), byte_length=len(raw)))
                prev = None
                if previous_revision is not None:
                    prev_row = db.execute('SELECT document, entry FROM deliveries WHERE revision=?', (previous_revision,)).fetchone()
                    if not prev_row:
                        raise KeyError('delivery-not-found')
                    candidate = json.loads(prev_row[0])
                    if not (prev_row[1] in self.active_entries or (not turn_id and not candidate['turn_id'])
                            or candidate['revision_id'] in self.pending_revisions):
                        raise PermissionError('delivery-previous-not-active')
                    prev = candidate
                else:
                    candidates = db.execute('SELECT document, entry FROM deliveries WHERE json_extract(document, ?) = ? '
                                            'ORDER BY rowid DESC', ('$.path', path))
                    for doc, entry in candidates:
                        candidate = json.loads(doc)
                        if (entry in self.active_entries or (not turn_id and not candidate['turn_id'])
                                or candidate['revision_id'] in self.pending_revisions):
                            prev = candidate
                            break
                if prev and _subject(prev) != prev['subject']:
                    raise PermissionError('delivery-head-drift')
                tenant, _, session = self.owner
                scope = make_ref('Artifact Governance Scope', identity(tenant + '/' + session)).digest
                subject = _digest([self.owner, revision, version, path, digest, representation, request])
                try:
                    observation = self.scanner(data, representation, subject=subject, resources=resources)
                except (TimeoutError, OSError):
                    observation = inspect_content(data, representation, subject=subject, timeout=0)
                finished = int(self.clock())
                predicates = evaluate_predicates(data, representation, observation, scope=scope, subject=subject,
                    authorized=self.authorize() is True, now=finished, expires=now + self.ttl, resources=resources)
                row = dict(artifact_id=prev['artifact_id'] if prev else 'art_' + uuid4().hex,
                           previous=prev['revision_id'] if prev else None, source_version=version,
                           assets=manifest, resources=resources, criteria=asdict(self.rules), task=self.task, turn_id=turn_id, call_id=call_id,
                           revision_id=revision, issued=now, predicates=predicates, observation=asdict(observation),
                           delivery_id='del_' + uuid4().hex, path=path, filename=PurePosixPath(path).name,
                           scope=scope, request=request, payload=payload, title=title, description=description,
                           sha256=digest, byte_length=len(data), media_type=media, representation=representation,
                           closure_digest=observation.closure, accepted=True, acceptance='passed', expires=now + self.ttl)
                ordinal = db.execute('SELECT coalesce(max(rowid),0)+1 FROM deliveries').fetchone()[0]
                row['alias'] = f'a{ordinal}'
                if execution_id:
                    row['receipt'] = dict(alias=f'[r{ordinal}]', execution_id=execution_id, tool_call_id=call_id,
                        input_digest=payload, output_digest=digest, revision_id=revision, exit_code=0,
                        operation='sandbox-file-read', rule_version='delivery-structure-1',
                        skill_revision=self.skill[2] if self.skill else None, safety_refs=self.safety_refs)
                row['subject'] = _subject(row)
                authority = ArtifactAuthority(self.root, self.owner, row, finished, create=True)
                with authority.trust.frame_scope():
                    authority.record(observation)
                if self.authorize() is not True:
                    raise PermissionError('delivery-forbidden')
                db.execute('INSERT INTO deliveries VALUES (?, ?, ?, NULL)', (revision, request, json.dumps(row)))
            except BaseException:
                for asset in manifest:
                    blobs.delete(asset['asset_id'])
                blobs.delete(revision)
                raise
        self.pending_revisions.add(revision)
        return self.public(row)

    def resolve(self, revision, *, content=False, withdraw=None, entries=None, asset_id=None):
        if withdraw not in (None, 'revoked', 'quarantined', 'deleted'):
            raise ValueError('invalid-withdrawal')
        if self._pg_store is not None:
            if self.authorize() is not True:
                raise PermissionError('delivery-forbidden')
            fetched = self._pg_store.fetch_revision_with_bundle(self.owner, revision)
            if fetched is None:
                raise KeyError('delivery-not-found')
            cat_before, _ = fetched
            if entries is not None and (not cat_before.entry or cat_before.entry not in entries):
                raise KeyError('delivery-not-found')
            cat_after, row = self._validate_pg(revision, withdraw=withdraw)
            meta = dict(self.public(row), entry_id=cat_after.entry)
            if content and row['status'] == 'available' and cat_after.withdrawal_pending_reason is None:
                blob = revision
                if asset_id is not None:
                    asset = next((a for a in row.get('assets', []) if a['asset_id'] == asset_id), None)
                    if not asset:
                        raise FileNotFoundError('asset-not-found')
                    blob = asset_id
                    meta = dict(asset, filename=PurePosixPath(asset['relative']).name)
                data = self._pg_store.read_blob(
                    self.owner,
                    blob,
                    meta['byte_length'],
                    meta['sha256'],
                    revision_for_liveness=revision,
                )
                if self.authorize() is not True or int(self.clock()) >= row['expires']:
                    raise PermissionError('delivery-forbidden')
                return meta, data
            if content:
                raise PermissionError('delivery-ineligible')
            return meta
        with self.transaction() as db:
            found = db.execute('SELECT document, entry FROM deliveries WHERE revision=?', (revision,)).fetchone()
            if not found or (entries is not None and (not found[1] or found[1] not in entries)):
                raise KeyError('delivery-not-found')
            row = json.loads(found[0])
            if row['revision_id'] != revision:
                raise PermissionError('delivery-substitution')
            self._validate(db, row, withdraw=withdraw)
            meta = dict(self.public(row), entry_id=found[1])
            if content and row['status'] == 'available':
                blob = revision
                if asset_id is not None:
                    asset = next((a for a in row.get('assets', []) if a['asset_id'] == asset_id), None)
                    if not asset:
                        raise FileNotFoundError('asset-not-found')
                    blob = asset_id
                    meta = dict(asset, filename=PurePosixPath(asset['relative']).name)
                data = ArtifactBlobs(self.root / 'blobs').read(blob, meta['byte_length'], meta['sha256'])
                if self.authorize() is not True or int(self.clock()) >= row['expires']:
                    raise PermissionError('delivery-forbidden')
                return meta, data
        if content:
            raise PermissionError('delivery-ineligible')
        return meta

    def catalog(self, messages):
        """Only a committed tool result on this active path can bind a pending delivery."""
        entries = {(m.get('turn_id'), m.get('tool_call_id')): m['entry_id'] for m in messages
                   if m.get('role') == 'tool' and m.get('entry_id') and m.get('turn_id') and m.get('tool_call_id')}
        self.active_entries = set(entries.values())
        items = []
        if self._pg_store is not None:
            if not entries:
                return items
            if self.authorize() is not True:
                raise PermissionError('delivery-forbidden')
            for cat_rec in self._pg_store.fetch_catalog_rows(self.owner):
                row = json.loads(cat_rec.document)
                entry = entries.get((row['turn_id'], row['call_id']))
                if not entry or (cat_rec.entry and cat_rec.entry != entry):
                    continue
                if cat_rec.revision != row['revision_id']:
                    raise PermissionError('delivery-substitution')
                _, validated = self._validate_pg(cat_rec.revision)
                if not cat_rec.entry:
                    self._pg_store.bind_catalog_entry(self.owner, cat_rec.revision, entry)
                items.append(dict(self.public(validated), entry_id=entry))
            return items
        if not entries or not (self.root / 'catalog.sqlite').exists():
            return items
        with self.transaction() as db:
            for revision, doc, bound in db.execute('SELECT revision,document,entry FROM deliveries ORDER BY rowid').fetchall():
                row = json.loads(doc)
                entry = entries.get((row['turn_id'], row['call_id']))
                if not entry or (bound and bound != entry):
                    continue
                if revision != row['revision_id']:
                    raise PermissionError('delivery-substitution')
                self._validate(db, row)
                if not bound:
                    db.execute('UPDATE deliveries SET entry=? WHERE revision=? AND entry IS NULL', (entry, revision))
                items.append(dict(self.public(row), entry_id=entry))
        return items

    def lookup(self, handle, messages):
        rows = self.catalog(messages)
        rows.extend(self.resolve(rev) for rev in self.pending_revisions)
        matches = {r['revision_id'] for r in rows if handle and handle in (r.get('alias'), r['revision_id'])}
        if len(matches) != 1:
            raise PermissionError('delivery-reference-unavailable')
        return matches.pop()

    def present(self, files, execute, *, turn_id, call_id, limit, execution_id=''):
        if not turn_id or not call_id or not isinstance(files, list) or not 1 <= len(files) <= limit:
            raise ValueError('invalid-delivery-batch')
        if self.skill:
            if not self.skill_check:
                raise PermissionError('skill-access-unavailable')
            revision = self.skill_check(*self.skill[:2])
            if revision.revision != self.skill[2]:
                raise PermissionError('skill-revision-mismatch')
            if self._pg_store is not None:
                if self.authorize() is not True:
                    raise PermissionError('delivery-forbidden')
                self._pg_store.bind_safety(self.owner, self.task, json.dumps(self.safety_refs))
            else:
                with self.transaction() as db:
                    self._bind_safety(db)
            files = skills.validate_set(revision, files, execute)
            if revision.name in ('deep-research', 'data-analysis-viz'):
                headings = tuple(dict.fromkeys((*self.rules.headings, *revision.manifest['headings'])))
                self.rules = AcceptanceRules(headings, self.rules.columns)
        items = []
        for index, file in enumerate(files):
            path = file.get('path') if isinstance(file, dict) else None
            try:
                if (not isinstance(path, str) or set(file) - {'path', 'title', 'description', 'expected_sha256'}
                        or any(not isinstance(file.get(k, ''), str) or len(file.get(k, '')) > 512
                               for k in ('title', 'description'))):
                    raise ValueError('invalid-delivery-file')
                row = self.publish(**file, execute=execute, key=_digest([turn_id, call_id, index]),
                                   turn_id=turn_id, call_id=call_id, execution_id=execution_id)
                items.append({k: row[k] for k in ('artifact_id', 'revision_id', 'alias', 'delivery_id', 'filename',
                                                 'byte_length', 'sha256', 'status', 'acceptance', 'reason')})
                if 'receipt' in row:
                    items[-1]['receipt_alias'] = row['receipt']['alias']
            except (ValueError, OSError, RuntimeError, KeyError) as exc:
                status = 'source_changed' if str(exc) == 'source_changed' else 'rejected'
                items.append(dict(filename=PurePosixPath(str(path)).name[:200], status=status, acceptance='failed',
                                  reason=str(exc)[:100] if type(exc) is ValueError else 'file-unavailable',
                                  artifact_id=None, revision_id=None, byte_length=None))
        return dict(ok=all(i['status'] == 'available' for i in items), files=items)
