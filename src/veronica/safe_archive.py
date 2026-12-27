"""Unified zero-dependency safe ZIP archive and encoding-aware XML validation module.

All archive and XML parsing entry points across Veronica share this module to enforce:
  1. Single-handle pre-parse EOCD / ZIP64 / Central Directory bounds & alignment validation
     BEFORE instantiating `zipfile.ZipFile` (eliminating TOCTOU and prepended polyglots).
  2. Local File Header consistency and non-overlapping entry span verification (defeating
     overlapping-entry ZIP bombs and spoofed directory metadata).
  3. Bounded chunked decompression with per-member and cumulative archive byte budgets,
     actual-byte compression ratio verification, spoofed `file_size` detection, and CRC32 check.
  4. Encoding-aware strict XML validation (UTF-8 / UTF-16 / UTF-32 / BOM / XML decl aware)
     blocking `<!DOCTYPE`, `<!ENTITY`, NUL bytes, and unsupported encodings case-insensitively.
"""

from __future__ import annotations

from dataclasses import dataclass
import io
from pathlib import Path, PurePosixPath
import re
import struct
from typing import BinaryIO, Dict, Iterator, List, Optional, Tuple, Union
import xml.etree.ElementTree as ET
import zipfile
import zlib


_LFH_SIG = b'PK\x03\x04'
_CD_FILE_HEADER_SIG = b'PK\x01\x02'
_EOCD_SIG = b'PK\x05\x06'
_ZIP64_EOCD_SIG = b'PK\x06\x06'
_ZIP64_LOCATOR_SIG = b'PK\x06\x07'
_MAX_EOCD_SEARCH = 65535 + 22

_XML_DECL_ENCODING_RE = re.compile(
    rb'^\s*<\?xml\b[^>]*\bencoding\s*=\s*["\']([A-Za-z0-9._\-]+)["\']',
    re.IGNORECASE,
)
_XML_DANGEROUS_TEXT_RE = re.compile(r'<!\s*(?:DOCTYPE|ENTITY)\b', re.IGNORECASE)
_XML_DECL_STRIP_RE = re.compile(r'^\s*<\?xml\b[^?]*\?>', re.IGNORECASE)

_ALLOWED_XML_ENCODINGS = {
    'utf-8': 'utf-8',
    'utf8': 'utf-8',
    'us-ascii': 'ascii',
    'ascii': 'ascii',
    'iso-8859-1': 'latin-1',
    'iso8859-1': 'latin-1',
    'latin-1': 'latin-1',
    'latin1': 'latin-1',
    'utf-16': 'utf-16',
    'utf16': 'utf-16',
    'utf-16le': 'utf-16-le',
    'utf-16-le': 'utf-16-le',
    'utf-16be': 'utf-16-be',
    'utf-16-be': 'utf-16-be',
    'utf-32': 'utf-32',
    'utf32': 'utf-32',
    'utf-32le': 'utf-32-le',
    'utf-32-le': 'utf-32-le',
    'utf-32be': 'utf-32-be',
    'utf-32-be': 'utf-32-be',
}


class SafeArchiveError(ValueError):
    """Structured fail-closed error for unsafe or malformed ZIP archives."""

    def __init__(self, code: str, detail: str = '', *, status_code: int = 400) -> None:
        self.code = code
        self.detail = detail
        self.status_code = int(status_code)
        super().__init__(f'{code}:{detail}' if detail else code)


class SafeXmlError(SafeArchiveError):
    """Structured fail-closed error for unsafe or malformed XML payloads."""


@dataclass(frozen=True)
class ArchiveLimits:
    max_archive_bytes: int = 256 * 1024 * 1024
    max_central_dir_bytes: int = 8 * 1024 * 1024
    max_members: int = 2048
    max_total_uncompressed_bytes: int = 48 * 1024 * 1024
    max_member_uncompressed_bytes: int = 16 * 1024 * 1024
    max_compression_ratio: float = 100.0
    min_ratio_check_bytes: int = 256 * 1024
    reject_encrypted: bool = True
    reject_symlinks: bool = True
    reject_duplicates: bool = True
    chunk_size: int = 65536


DEFAULT_ARCHIVE_LIMITS = ArchiveLimits()


def _parse_zip64_extra(
    extra: bytes,
    uncomp_size: int,
    comp_size: int,
    local_header_offset: int,
) -> Tuple[int, int, int]:
    """Decode ZIP64 extended information extra field (header ID 0x0001)."""
    pos = 0
    end = len(extra)
    while pos + 4 <= end:
        hdr_id, data_size = struct.unpack_from('<HH', extra, pos)
        pos += 4
        if pos + data_size > end:
            raise SafeArchiveError('archive-malformed-extra-field')
        if hdr_id == 0x0001:
            sub = extra[pos : pos + data_size]
            sp = 0
            if uncomp_size == 0xFFFFFFFF:
                if sp + 8 > len(sub):
                    raise SafeArchiveError('archive-malformed-zip64-extra')
                uncomp_size = struct.unpack_from('<Q', sub, sp)[0]
                sp += 8
            if comp_size == 0xFFFFFFFF:
                if sp + 8 > len(sub):
                    raise SafeArchiveError('archive-malformed-zip64-extra')
                comp_size = struct.unpack_from('<Q', sub, sp)[0]
                sp += 8
            if local_header_offset == 0xFFFFFFFF:
                if sp + 8 > len(sub):
                    raise SafeArchiveError('archive-malformed-zip64-extra')
                local_header_offset = struct.unpack_from('<Q', sub, sp)[0]
                sp += 8
            return uncomp_size, comp_size, local_header_offset
        pos += data_size
    if uncomp_size == 0xFFFFFFFF or comp_size == 0xFFFFFFFF or local_header_offset == 0xFFFFFFFF:
        raise SafeArchiveError('archive-missing-zip64-extra')
    return uncomp_size, comp_size, local_header_offset


def _read_exact_at(fp: BinaryIO, offset: int, size: int) -> bytes:
    fp.seek(offset, io.SEEK_SET)
    buf = fp.read(size)
    if len(buf) != size:
        raise SafeArchiveError('archive-truncated-read', f'offset={offset},want={size},got={len(buf)}')
    return buf


def validate_zip_stream_pre_parse(
    fp: BinaryIO,
    limits: ArchiveLimits = DEFAULT_ARCHIVE_LIMITS,
) -> Tuple[int, int, int]:
    """Validate ZIP/ZIP64 EOCD, Central Directory, Local Headers & non-overlapping spans on `fp`."""
    fp.seek(0, io.SEEK_END)
    n = int(fp.tell())
    if n == 0 or n > limits.max_archive_bytes:
        raise SafeArchiveError('archive-size-exceeded', str(n))
    if n < 22:
        raise SafeArchiveError('archive-invalid-zip-magic')

    head4 = _read_exact_at(fp, 0, 4)
    if head4 not in (_LFH_SIG, _EOCD_SIG):
        raise SafeArchiveError('archive-invalid-zip-magic')

    tail_len = min(n, _MAX_EOCD_SEARCH)
    tail_start = n - tail_len
    tail = _read_exact_at(fp, tail_start, tail_len)

    eocd_pos = -1
    cursor = len(tail) - 22
    while cursor >= 0:
        pos = tail.rfind(_EOCD_SIG, 0, cursor + 4)
        if pos < 0:
            break
        comment_len = struct.unpack_from('<H', tail, pos + 20)[0]
        if pos + 22 + comment_len == len(tail):
            eocd_pos = tail_start + pos
            break
        cursor = pos - 1

    if eocd_pos < 0:
        raise SafeArchiveError('archive-missing-or-malformed-eocd')

    eocd_rec = _read_exact_at(fp, eocd_pos, 22)
    disk_no, cd_disk, entries_disk, entries_total, cd_size, cd_offset, _ = struct.unpack_from(
        '<HHHHIIH', eocd_rec, 4
    )
    if disk_no != 0 and disk_no != 0xFFFF:
        raise SafeArchiveError('archive-multidisk-unsupported')
    if cd_disk != 0 and cd_disk != 0xFFFF:
        raise SafeArchiveError('archive-multidisk-unsupported')

    needs_zip64 = (
        entries_disk == 0xFFFF
        or entries_total == 0xFFFF
        or cd_size == 0xFFFFFFFF
        or cd_offset == 0xFFFFFFFF
        or disk_no == 0xFFFF
        or cd_disk == 0xFFFF
    )
    has_zip64_locator = False
    z64_loc = b''
    if eocd_pos >= 20:
        z64_loc = _read_exact_at(fp, eocd_pos - 20, 20)
        has_zip64_locator = z64_loc[:4] == _ZIP64_LOCATOR_SIG

    ecd_location = eocd_pos
    if has_zip64_locator:
        z64_disk, z64_eocd_offset, z64_total_disks = struct.unpack_from('<IQI', z64_loc, 4)
        if z64_disk != 0 or z64_total_disks > 1:
            raise SafeArchiveError('archive-multidisk-zip64-unsupported')
        if z64_eocd_offset + 56 > eocd_pos - 20:
            raise SafeArchiveError('archive-malformed-zip64-eocd-offset')
        z64_hdr = _read_exact_at(fp, z64_eocd_offset, 56)
        if z64_hdr[:4] != _ZIP64_EOCD_SIG:
            raise SafeArchiveError('archive-malformed-zip64-eocd-signature')
        z64_rec_size = struct.unpack_from('<Q', z64_hdr, 4)[0]
        if z64_rec_size < 44 or z64_eocd_offset + 12 + z64_rec_size != eocd_pos - 20:
            raise SafeArchiveError('archive-malformed-zip64-eocd-size')
        entries_disk, entries_total, cd_size, cd_offset = struct.unpack_from('<QQQQ', z64_hdr, 24)
        ecd_location = int(z64_eocd_offset)
    elif needs_zip64:
        raise SafeArchiveError('archive-zip64-locator-missing')

    if entries_total > limits.max_members or entries_disk > limits.max_members:
        raise SafeArchiveError('archive-member-limit-exceeded', f'{entries_total}>{limits.max_members}')
    if cd_size > limits.max_central_dir_bytes:
        raise SafeArchiveError('archive-cd-size-limit-exceeded', f'{cd_size}>{limits.max_central_dir_bytes}')
    if cd_offset > ecd_location or cd_offset + cd_size > ecd_location:
        raise SafeArchiveError('archive-cd-out-of-bounds')

    # Reject prepended/concatenated polyglots (`concat != 0`)
    concat = int(ecd_location) - int(cd_size) - int(cd_offset)
    if concat != 0:
        raise SafeArchiveError('archive-prepended-or-misaligned-cd', f'concat={concat}')

    cd_bytes = _read_exact_at(fp, int(cd_offset), int(cd_size))
    pos = 0
    cd_end = len(cd_bytes)
    actual_entries = 0
    spans: List[Tuple[int, int]] = []

    while pos < cd_end:
        if actual_entries >= limits.max_members:
            raise SafeArchiveError('archive-member-limit-exceeded', f'>{limits.max_members}')
        if pos + 46 > cd_end:
            raise SafeArchiveError('archive-cd-truncated-header')
        if cd_bytes[pos : pos + 4] != _CD_FILE_HEADER_SIG:
            raise SafeArchiveError('archive-cd-invalid-signature')

        (
            _ver_made,
            _ver_needed,
            flag_bits,
            _comp_method,
            _mod_time,
            _mod_date,
            _crc,
            comp_size,
            uncomp_size,
            fname_len,
            extra_len,
            comment_len,
            _disk_start,
            _int_attr,
            _ext_attr,
            lfh_offset,
        ) = struct.unpack_from('<HHHHHHIIIHHHHHII', cd_bytes, pos + 4)

        next_pos = pos + 46 + fname_len + extra_len + comment_len
        if next_pos > cd_end:
            raise SafeArchiveError('archive-cd-entry-out-of-bounds')

        cd_fname = cd_bytes[pos + 46 : pos + 46 + fname_len]
        extra = cd_bytes[pos + 46 + fname_len : pos + 46 + fname_len + extra_len]
        if comp_size == 0xFFFFFFFF or uncomp_size == 0xFFFFFFFF or lfh_offset == 0xFFFFFFFF:
            uncomp_size, comp_size, lfh_offset = _parse_zip64_extra(
                extra, uncomp_size, comp_size, lfh_offset
            )

        if lfh_offset + 30 > int(cd_offset):
            raise SafeArchiveError('archive-local-header-out-of-bounds')
        lfh = _read_exact_at(fp, lfh_offset, 30)
        if lfh[:4] != _LFH_SIG:
            raise SafeArchiveError('archive-local-header-invalid-signature')
        lf_flag_bits, _lf_method, _lf_t, _lf_d, _lf_crc, lf_comp, lf_uncomp, lf_fname_len, lf_extra_len = (
            struct.unpack_from('<HHHHIIIHH', lfh, 6)
        )
        if lf_fname_len != fname_len:
            raise SafeArchiveError('archive-local-header-name-mismatch')
        if lf_fname_len > 0:
            lf_fname = _read_exact_at(fp, lfh_offset + 30, lf_fname_len)
            if lf_fname != cd_fname:
                raise SafeArchiveError('archive-local-header-name-mismatch')
        if (lf_flag_bits & 0x01) != (flag_bits & 0x01):
            raise SafeArchiveError('archive-local-header-flag-mismatch')
        if not (lf_flag_bits & 0x08) and not (flag_bits & 0x08):
            if lf_comp != 0xFFFFFFFF and lf_comp != comp_size:
                raise SafeArchiveError('archive-local-header-size-mismatch')
            if lf_uncomp != 0xFFFFFFFF and lf_uncomp != uncomp_size:
                raise SafeArchiveError('archive-local-header-size-mismatch')

        data_start = lfh_offset + 30 + lf_fname_len + lf_extra_len
        data_end = data_start + comp_size
        if data_end > int(cd_offset):
            raise SafeArchiveError('archive-entry-data-out-of-bounds')
        spans.append((lfh_offset, data_end))

        actual_entries += 1
        pos = next_pos

    if actual_entries != int(entries_total) or actual_entries != int(entries_disk):
        raise SafeArchiveError(
            'archive-cd-entry-count-mismatch',
            f'actual={actual_entries},eocd={entries_total}',
        )

    # Reject overlapping entries (defeats overlapping-entry ZIP bombs)
    spans.sort(key=lambda item: (item[0], item[1]))
    prev_end = -1
    for start_off, end_off in spans:
        if start_off < prev_end:
            raise SafeArchiveError('archive-overlapping-entries-forbidden')
        prev_end = end_off

    fp.seek(0, io.SEEK_SET)
    return int(entries_total), int(cd_size), int(cd_offset)


def validate_zip_bytes_pre_parse(
    data: bytes,
    limits: ArchiveLimits = DEFAULT_ARCHIVE_LIMITS,
) -> Tuple[int, int, int]:
    """Convenience wrapper validating raw ZIP bytes before calling `zipfile.ZipFile`."""
    return validate_zip_stream_pre_parse(io.BytesIO(data), limits=limits)


class SafeZipArchive:
    """Bounded, single-handle ZIP reader enforcing pre-parse, member safety, and decompression caps."""

    def __init__(
        self,
        source: Union[bytes, bytearray, memoryview, Path, str, BinaryIO],
        *,
        limits: ArchiveLimits = DEFAULT_ARCHIVE_LIMITS,
    ) -> None:
        self._source = source
        self.limits = limits
        self._fp: Optional[BinaryIO] = None
        self._owns_fp = False
        self._zf: Optional[zipfile.ZipFile] = None
        self._infos: List[zipfile.ZipInfo] = []
        self._info_by_name: Dict[str, zipfile.ZipInfo] = {}
        self._total_read_bytes = 0

    def __enter__(self) -> 'SafeZipArchive':
        if isinstance(self._source, (bytes, bytearray, memoryview)):
            self._fp = io.BytesIO(bytes(self._source))
            self._owns_fp = True
        elif isinstance(self._source, (Path, str)):
            self._fp = open(self._source, 'rb')
            self._owns_fp = True
        else:
            self._fp = self._source
            self._owns_fp = False

        try:
            validate_zip_stream_pre_parse(self._fp, limits=self.limits)
            self._zf = zipfile.ZipFile(self._fp, 'r')
            infos = self._zf.infolist()
            if len(infos) > self.limits.max_members:
                raise SafeArchiveError('archive-member-limit-exceeded', f'{len(infos)}>{self.limits.max_members}')

            seen_raw = set()
            seen_norm = set()
            for info in infos:
                name = info.filename
                if not name or '\x00' in name or '\\' in name or name.startswith('/'):
                    raise SafeArchiveError('archive-unsafe-path', name)
                parts = PurePosixPath(name).parts
                if '..' in parts:
                    raise SafeArchiveError('archive-unsafe-path', name)
                if self.limits.reject_encrypted and (info.flag_bits & 0x1):
                    raise SafeArchiveError('archive-encrypted-rejected', name, status_code=403)
                if self.limits.reject_symlinks and ((info.external_attr >> 28) == 10):
                    raise SafeArchiveError('archive-symlink-rejected', name, status_code=403)
                norm = PurePosixPath(name).as_posix()
                if self.limits.reject_duplicates and (name in seen_raw or norm in seen_norm):
                    raise SafeArchiveError('archive-duplicate-member', name)
                seen_raw.add(name)
                seen_norm.add(norm)
                self._info_by_name[name] = info
            self._infos = infos
            return self
        except BaseException:
            self.close()
            raise

    def close(self) -> None:
        if self._zf is not None:
            try:
                self._zf.close()
            except Exception:
                pass
            self._zf = None
        if self._owns_fp and self._fp is not None:
            try:
                self._fp.close()
            except Exception:
                pass
        self._fp = None

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def infolist(self) -> List[zipfile.ZipInfo]:
        return list(self._infos)

    def namelist(self) -> List[str]:
        return [info.filename for info in self._infos]

    def has_member(self, name: str) -> bool:
        return name in self._info_by_name

    def getinfo(self, name: str) -> zipfile.ZipInfo:
        if name not in self._info_by_name:
            raise KeyError(name)
        return self._info_by_name[name]

    def iter_member_chunks(
        self,
        member: Union[str, zipfile.ZipInfo],
        *,
        max_member_bytes: Optional[int] = None,
    ) -> Iterator[bytes]:
        """Yield bounded chunks from `member`, verifying actual decompressed bytes, ratio, file_size & CRC32.

        For `ZIP_STORED` and `ZIP_DEFLATED`, decompresses directly from the single open handle via
        `zlib.decompressobj(-MAX_WBITS)` with `max_length=chunk_size` so a spoofed `file_size` + fake
        prefix CRC cannot trick `zipfile.ZipExtFile` into stopping early on an oversized DEFLATE stream.
        """
        if self._zf is None or self._fp is None:
            raise SafeArchiveError('archive-closed')
        info = self.getinfo(member) if isinstance(member, str) else member
        member_cap = (
            min(max_member_bytes, self.limits.max_member_uncompressed_bytes)
            if max_member_bytes is not None
            else self.limits.max_member_uncompressed_bytes
        )
        chunk_size = max(4096, int(self.limits.chunk_size))
        member_read = 0
        crc_acc = 0

        def _account_chunk(chunk: bytes) -> bytes:
            nonlocal member_read, crc_acc
            member_read += len(chunk)
            self._total_read_bytes += len(chunk)
            if member_read > member_cap:
                raise SafeArchiveError('archive-member-uncompressed-limit-exceeded', info.filename)
            if self._total_read_bytes > self.limits.max_total_uncompressed_bytes:
                raise SafeArchiveError('archive-uncompressed-limit-exceeded', info.filename)
            if info.compress_size > 0:
                if (
                    member_read >= self.limits.min_ratio_check_bytes
                    and (member_read / float(info.compress_size)) > self.limits.max_compression_ratio
                ):
                    raise SafeArchiveError('archive-compression-ratio-bomb', info.filename)
            elif member_read > 0:
                raise SafeArchiveError('archive-compression-ratio-bomb', info.filename)
            crc_acc = zlib.crc32(chunk, crc_acc)
            return chunk

        try:
            if info.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                lfh_offset = int(info.header_offset)
                lfh = _read_exact_at(self._fp, lfh_offset, 30)
                if lfh[:4] != _LFH_SIG:
                    raise SafeArchiveError('archive-local-header-invalid-signature', info.filename)
                lf_fname_len, lf_extra_len = struct.unpack_from('<HH', lfh, 26)
                cur_offset = lfh_offset + 30 + lf_fname_len + lf_extra_len
                remaining = int(info.compress_size)

                if info.compress_type == zipfile.ZIP_STORED:
                    if remaining != int(info.file_size):
                        raise SafeArchiveError(
                            'archive-spoofed-file-size',
                            f'{info.filename}:actual={remaining},declared={info.file_size}',
                        )
                    while remaining > 0:
                        to_read = min(chunk_size, remaining)
                        chunk = _read_exact_at(self._fp, cur_offset, to_read)
                        cur_offset += len(chunk)
                        remaining -= len(chunk)
                        yield _account_chunk(chunk)
                else:
                    decomp = zlib.decompressobj(-zlib.MAX_WBITS)
                    while remaining > 0:
                        to_read = min(chunk_size, remaining)
                        comp_chunk = _read_exact_at(self._fp, cur_offset, to_read)
                        cur_offset += len(comp_chunk)
                        remaining -= len(comp_chunk)
                        pending = comp_chunk
                        while pending:
                            out = decomp.decompress(pending, chunk_size)
                            pending = decomp.unconsumed_tail
                            if out:
                                yield _account_chunk(out)
                            if decomp.eof:
                                break
                        if decomp.eof:
                            break
                    while True:
                        tail = decomp.flush(chunk_size)
                        if not tail:
                            break
                        yield _account_chunk(tail)
                    if int(info.compress_size) > 0 and not decomp.eof:
                        raise SafeArchiveError('archive-corrupt-member', f'{info.filename}: truncated deflate stream')
            else:
                with self._zf.open(info, 'r') as stream:
                    while True:
                        chunk = stream.read(chunk_size)
                        if not chunk:
                            break
                        yield _account_chunk(chunk)
        except SafeArchiveError:
            raise
        except (zipfile.BadZipFile, zlib.error, RuntimeError, EOFError, OSError) as exc:
            raise SafeArchiveError('archive-corrupt-member', f'{info.filename}: {exc}') from exc

        if member_read != int(info.file_size):
            raise SafeArchiveError(
                'archive-spoofed-file-size',
                f'{info.filename}:actual={member_read},declared={info.file_size}',
            )
        if (crc_acc & 0xFFFFFFFF) != (int(info.CRC) & 0xFFFFFFFF):
            raise SafeArchiveError('archive-crc-mismatch', info.filename)

    def read_member(
        self,
        member: Union[str, zipfile.ZipInfo],
        *,
        max_member_bytes: Optional[int] = None,
    ) -> bytes:
        """Read a single member via bounded chunked decompression."""
        buf = bytearray()
        for chunk in self.iter_member_chunks(member, max_member_bytes=max_member_bytes):
            buf.extend(chunk)
        return bytes(buf)


def decode_xml_bytes_strict(
    raw: bytes,
    part_name: str = '',
    *,
    max_bytes: int = 16 * 1024 * 1024,
) -> str:
    """Decode XML bytes with BOM/UTF-16/UTF-32/declaration awareness and reject DOCTYPE/ENTITY/NUL."""
    if not isinstance(raw, (bytes, bytearray, memoryview)):
        raise SafeXmlError('xml-invalid-input', part_name)
    data = bytes(raw)
    if len(data) > max_bytes:
        raise SafeXmlError('xml-size-limit-exceeded', part_name)

    encoding: Optional[str] = None
    if data.startswith((b'\xff\xfe\x00\x00', b'\x00\x00\xfe\xff')):
        encoding = 'utf-32'
    elif data.startswith((b'\xff\xfe', b'\xfe\xff')):
        encoding = 'utf-16'
    elif data.startswith(b'\xef\xbb\xbf'):
        encoding = 'utf-8-sig'
    elif len(data) >= 4 and data[:4] == b'<\x00\x00\x00':
        encoding = 'utf-32-le'
    elif len(data) >= 4 and data[:4] == b'\x00\x00\x00<':
        encoding = 'utf-32-be'
    elif len(data) >= 4 and (data[:4] == b'<\x00?\x00' or data[:2] == b'<\x00'):
        encoding = 'utf-16-le'
    elif len(data) >= 4 and (data[:4] == b'\x00<\x00?' or data[:2] == b'\x00<'):
        encoding = 'utf-16-be'
    else:
        m = _XML_DECL_ENCODING_RE.match(data[:256])
        if m is not None:
            decl = m.group(1).decode('ascii', errors='ignore').strip().lower()
            encoding = _ALLOWED_XML_ENCODINGS.get(decl)
            if encoding is None:
                raise SafeXmlError('xml-unsupported-encoding', f'{part_name}:{decl}')
        else:
            encoding = 'utf-8'

    try:
        text = data.decode(encoding)
    except (UnicodeDecodeError, LookupError) as exc:
        raise SafeXmlError('xml-decode-failed', f'{part_name}: {exc}') from exc

    if '\x00' in text:
        raise SafeXmlError('xml-nul-byte-forbidden', part_name)
    if _XML_DANGEROUS_TEXT_RE.search(text) is not None:
        raise SafeXmlError('xml-doctype-or-entity-forbidden', part_name, status_code=403)
    return text


def has_dangerous_xml(raw: bytes, *, max_bytes: int = 16 * 1024 * 1024) -> bool:
    """Return True if XML bytes contain DOCTYPE/ENTITY, NUL, or cannot be safely decoded."""
    try:
        decode_xml_bytes_strict(raw, max_bytes=max_bytes)
        return False
    except SafeXmlError:
        return True


def parse_xml_strict(
    raw: bytes,
    part_name: str = '',
    *,
    max_bytes: int = 16 * 1024 * 1024,
) -> ET.Element:
    """Decode and parse XML strictly without DTD/ENTITY/XXE or encoding-bypass exposure."""
    text = decode_xml_bytes_strict(raw, part_name, max_bytes=max_bytes)
    # Strip any encoding="utf-16" declaration from the decoded str before handing UTF-8 to expat
    sanitized = _XML_DECL_STRIP_RE.sub('', text, count=1) if text.lstrip().startswith('<?xml') else text
    try:
        return ET.fromstring(sanitized.encode('utf-8'))
    except ET.ParseError as exc:
        raise SafeXmlError('xml-parse-error', f'{part_name}: {exc}') from exc
