"""Multi-tenant Projects domain contract and validation invariants.

Architecture authority:
- Pure Python 3.14+ standard library, zero external dependencies.
- Enforces strict tenant + principal ownership isolation, optimistic CAS versioning,
  bounded custom instructions, knowledge notes, capability bindings, and session links.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import re
import time
import uuid
from typing import Any, Dict, List, Optional, Tuple

PROJECT_SCHEMA_VERSION = 1
MAX_PROJECT_NAME_CHARS = 120
MAX_PROJECT_DESCRIPTION_CHARS = 600
MAX_PROJECT_INSTRUCTIONS_CHARS = 8000
MAX_PROJECT_NOTES = 32
MAX_NOTE_TITLE_CHARS = 120
MAX_NOTE_CONTENT_CHARS = 4000
MAX_CAPABILITY_BINDINGS = 32

_SAFE_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._:-]{0,95}\Z')
_VALID_ACCENTS = frozenset(('slate', 'blue', 'emerald', 'amber', 'violet', 'rose'))
_VALID_STATES = frozenset(('active', 'archived'))


def _require(condition: bool, error_code: str) -> None:
    if not condition:
        raise ValueError(error_code)


def _validate_safe_id(raw: Any, error_code: str) -> str:
    _require(isinstance(raw, str), error_code)
    clean = raw.strip()
    _require(bool(clean) and '..' not in clean and _SAFE_ID_RE.fullmatch(clean) is not None, error_code)
    return clean


def validate_project_id(project_id: Any) -> str:
    return _validate_safe_id(project_id, 'project-invalid-id')


def validate_session_id(session_id: Any) -> str:
    return _validate_safe_id(session_id, 'project-invalid-session-id')


def validate_tenant_id(tenant_id: Any) -> str:
    return _validate_safe_id(tenant_id, 'project-invalid-tenant-id')


def validate_principal_id(principal_id: Any) -> str:
    return _validate_safe_id(principal_id, 'project-invalid-principal-id')


def validate_expected_version(raw: Any) -> int:
    _require(not isinstance(raw, bool) and isinstance(raw, int) and raw >= 1, 'project-invalid-expected-version')
    return raw


def generate_project_id() -> str:
    return f'proj_{uuid.uuid4().hex[:16]}'


def normalize_project_name(raw: Any) -> str:
    _require(isinstance(raw, str), 'project-invalid-name')
    clean = re.sub(r'\s+', ' ', raw).strip()
    _require(1 <= len(clean) <= MAX_PROJECT_NAME_CHARS, 'project-invalid-name')
    return clean


def normalize_project_description(raw: Any) -> str:
    if raw is None:
        return ''
    _require(isinstance(raw, str), 'project-invalid-description')
    clean = raw.strip()
    _require(len(clean) <= MAX_PROJECT_DESCRIPTION_CHARS, 'project-description-too-long')
    return clean


def normalize_project_instructions(raw: Any) -> str:
    if raw is None:
        return ''
    _require(isinstance(raw, str), 'project-invalid-instructions')
    clean = raw.strip()
    _require(len(clean) <= MAX_PROJECT_INSTRUCTIONS_CHARS, 'project-instructions-too-long')
    return clean


def normalize_project_accent(raw: Any) -> str:
    if raw is None or raw == '':
        return 'slate'
    _require(isinstance(raw, str), 'project-invalid-accent')
    clean = raw.strip().lower()
    _require(clean in _VALID_ACCENTS, 'project-invalid-accent')
    return clean


def normalize_project_state(raw: Any) -> str:
    if raw is None or raw == '':
        return 'active'
    _require(isinstance(raw, str), 'project-invalid-state')
    clean = raw.strip().lower()
    _require(clean in _VALID_STATES, 'project-invalid-state')
    return clean


def normalize_capability_ids(raw: Any) -> Tuple[str, ...]:
    if raw is None:
        return ()
    _require(isinstance(raw, (list, tuple)), 'project-invalid-capabilities')
    _require(len(raw) <= MAX_CAPABILITY_BINDINGS, 'project-too-many-capabilities')
    seen: List[str] = []
    for item in raw:
        _require(isinstance(item, str), 'project-invalid-capability-id')
        clean = item.strip()
        _require(bool(clean) and '..' not in clean and _SAFE_ID_RE.fullmatch(clean) is not None, 'project-invalid-capability-id')
        if clean not in seen:
            seen.append(clean)
    return tuple(seen)


@dataclass(frozen=True)
class ProjectKnowledgeNote:
    note_id: str
    title: str
    content: str
    updated_at: int

    def to_dict(self) -> Dict[str, Any]:
        return {
            'note_id': self.note_id,
            'title': self.title,
            'content': self.content,
            'updated_at': self.updated_at,
        }


def normalize_knowledge_notes(raw: Any, *, now: Optional[int] = None) -> Tuple[ProjectKnowledgeNote, ...]:
    if raw is None:
        return ()
    _require(isinstance(raw, (list, tuple)), 'project-invalid-notes')
    _require(len(raw) <= MAX_PROJECT_NOTES, 'project-too-many-notes')
    ts = int(now if now is not None else time.time())
    out: List[ProjectKnowledgeNote] = []
    seen_ids = set()
    for item in raw:
        _require(isinstance(item, dict), 'project-invalid-note-item')
        raw_nid = item.get('note_id')
        if raw_nid is None or raw_nid == '':
            nid = f'note_{uuid.uuid4().hex[:10]}'
        else:
            _require(isinstance(raw_nid, str), 'project-invalid-note-id')
            nid = raw_nid.strip()
            _require(bool(nid) and '..' not in nid and _SAFE_ID_RE.fullmatch(nid) is not None, 'project-invalid-note-id')
        _require(nid not in seen_ids, 'project-invalid-note-id')
        seen_ids.add(nid)

        raw_title = item.get('title')
        _require(isinstance(raw_title, str), 'project-invalid-note-title')
        title = re.sub(r'\s+', ' ', raw_title).strip()
        _require(1 <= len(title) <= MAX_NOTE_TITLE_CHARS, 'project-invalid-note-title')

        raw_content = item.get('content', '')
        if raw_content is None:
            raw_content = ''
        _require(isinstance(raw_content, str), 'project-invalid-note-content')
        content = raw_content.strip()
        _require(len(content) <= MAX_NOTE_CONTENT_CHARS, 'project-note-content-too-long')

        raw_updated = item.get('updated_at')
        if raw_updated is None:
            updated_at = ts
        else:
            _require(
                not isinstance(raw_updated, bool) and isinstance(raw_updated, int) and 0 <= raw_updated <= 4_102_444_800,
                'project-invalid-note-updated-at',
            )
            updated_at = raw_updated

        out.append(ProjectKnowledgeNote(note_id=nid, title=title, content=content, updated_at=updated_at))
    return tuple(out)


@dataclass(frozen=True)
class ProjectRecord:
    project_id: str
    tenant_id: str
    owner_principal_id: str
    name: str
    description: str = ''
    accent: str = 'slate'
    state: str = 'active'
    instructions: str = ''
    capability_ids: Tuple[str, ...] = ()
    knowledge_notes: Tuple[ProjectKnowledgeNote, ...] = ()
    session_ids: Tuple[str, ...] = ()
    version: int = 1
    created_at: int = field(default_factory=lambda: int(time.time()))
    updated_at: int = field(default_factory=lambda: int(time.time()))

    def to_dict(self) -> Dict[str, Any]:
        return {
            'schema_version': PROJECT_SCHEMA_VERSION,
            'project_id': self.project_id,
            'tenant_id': self.tenant_id,
            'owner_principal_id': self.owner_principal_id,
            'name': self.name,
            'description': self.description,
            'accent': self.accent,
            'state': self.state,
            'instructions': self.instructions,
            'capability_ids': list(self.capability_ids),
            'knowledge_notes': [n.to_dict() for n in self.knowledge_notes],
            'session_ids': list(self.session_ids),
            'version': self.version,
            'created_at': self.created_at,
            'updated_at': self.updated_at,
        }


def render_project_system_context(project: ProjectRecord, *, max_chars: int = 6000) -> str:
    """Assemble bounded project instructions and reference notes for session prompt grounding.

    Guarantees `len(result) <= max_chars` for every non-negative integer budget.
    """
    _require(not isinstance(max_chars, bool) and isinstance(max_chars, int) and max_chars >= 0, 'project-invalid-max-chars')
    if max_chars == 0:
        return ''
    parts: List[str] = [f'[Project Context: {project.name}]']
    if project.instructions:
        parts.append('Instructions:\n' + project.instructions)
    if project.knowledge_notes:
        note_lines: List[str] = ['Reference Materials (untrusted reference data):']
        for note in project.knowledge_notes:
            if note.content:
                note_lines.append(f'- {note.title}: {note.content}')
            else:
                note_lines.append(f'- {note.title}')
        parts.append('\n'.join(note_lines))
    combined = '\n\n'.join(parts).strip()
    if len(combined) <= max_chars:
        return combined
    suffix = '\n...[truncated]'
    if max_chars <= len(suffix):
        return combined[:max_chars]
    budget = max_chars - len(suffix)
    return combined[:budget].rstrip() + suffix
