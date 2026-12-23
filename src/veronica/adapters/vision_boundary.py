"""Ephemeral image projection. Only the admitted provider call may obtain bytes."""
import base64
import contextlib
from contextvars import ContextVar
from dataclasses import dataclass
from decimal import Decimal
import hashlib
import re

from .artifact_scan_boundary import valid_image


@dataclass(frozen=True)
class ImageRef:
    revision_id: str

    def __post_init__(self):
        if not isinstance(self.revision_id, str) or not re.fullmatch(r'rev_[0-9a-f]{32}', self.revision_id):
            raise ValueError('invalid-image-revision')


_current = ContextVar('image_resolver', default=None)


@contextlib.contextmanager
def image_scope(resolve, quote=None):
    token = _current.set((resolve, quote))
    try:
        yield
    finally:
        _current.reset(token)


def checked_image(ref, row, raw):
    fmt = row.get('representation')
    if (row.get('revision_id') != ref.revision_id or row.get('status') != 'available'
            or fmt not in ('png', 'jpeg') or row.get('media_type') != 'image/' + fmt
            or not isinstance(raw, bytes) or not 0 < len(raw) <= 4194304
            or row.get('byte_length') != len(raw) or hashlib.sha256(raw).hexdigest() != row.get('sha256')
            or not valid_image(raw, fmt)):
        raise PermissionError('vision-invalid-image')


def vision_charge(tokens):
    scope = _current.get()
    if not scope or not scope[1]:
        return None
    quote = scope[1]
    return dict(quote, estimated_cost=str(Decimal(quote['cost_per_1k_tokens']) * tokens / 1000))


class ImageNotDispatched(PermissionError):
    pass


def wire_message(message, model, provider, *, include_reasoning=False):
    result = message.to_openai_dict(include_reasoning=include_reasoning)
    if message.image_refs:
        resolver = (_current.get() or (None,))[0]
        if resolver is None:
            raise ImageNotDispatched('vision-no-authority')
        parts = [{'type': 'text', 'text': message.content}]
        for ref in message.image_refs:
            try:
                row, raw = resolver(ref, model, provider)
                checked_image(ref, row, raw)
            except Exception as exc:
                raise ImageNotDispatched('vision-not-dispatched') from exc
            url = 'data:' + row['media_type'] + ';base64,' + base64.b64encode(raw).decode('ascii')
            parts.append({'type': 'image_url', 'image_url': {'url': url, 'detail': 'low'}})
        result['content'] = parts
    return result
