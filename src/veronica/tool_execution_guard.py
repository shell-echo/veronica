"""Deterministic ToolExecutionGuard (Doom-Loop Breaker) & context budget helpers.

Zero external dependencies; shared symmetrically by both synchronous (`execute_tool_loop`)
and streaming (`stream_session_turn`) tool loops inside `GovernedAgentLlmRunner`.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
import hashlib
import json
import re
from typing import Any, Deque, Dict, List, Optional, Tuple
from urllib.parse import urlparse


DEFAULT_TOOL_RESULT_MAX_CHARS = 16384
DEFAULT_HISTORY_MAX_CHARS = 64_000
DEFAULT_HISTORY_TARGET_CHARS = 44_000
DEFAULT_GUARD_WINDOW = 16

_BROWSER_ERROR_TITLE_RE = re.compile(
    r'(?i)^\s*(?:'
    r'(?:http\s+)?(?:401|403|404|429|500|502|503|504)\b'
    r'|forbidden\b'
    r'|access\s+denied\b'
    r'|unauthorized\b'
    r'|bad\s+gateway\b'
    r'|service\s+unavailable\b'
    r'|too\s+many\s+requests\b'
    r'|request\s+blocked\b'
    r'|error\s+40[134]\b'
    r'|拒绝访问|访问受限|禁止访问|服务异常|系统繁忙'
    r')'
)
_BROWSER_ERROR_BODY_RE = re.compile(
    r'(?i)(?:'
    r'\b(?:403\s+forbidden|401\s+unauthorized|429\s+too\s+many\s+requests|502\s+bad\s+gateway|503\s+service\s+unavailable|504\s+gateway\s+timeout)\b'
    r'|\b(?:access\s+denied|request\s+blocked|permission\s+denied|forbidden\s+access)\b'
    r'|拒绝访问|访问受限|禁止访问|您的访问(?:过于频繁|异常)|服务异常'
    r')'
)


_BROWSER_ERROR_STATUS_PATTERNS: Tuple[Tuple[re.Pattern, str], ...] = (
    (re.compile(r'(?i)\b(?:http\s+)?403\b|\bforbidden\b|拒绝访问|禁止访问'), 'http-403-forbidden'),
    (re.compile(r'(?i)\b(?:http\s+)?401\b|\bunauthorized\b'), 'http-401-unauthorized'),
    (re.compile(r'(?i)\b(?:http\s+)?429\b|\btoo\s+many\s+requests\b|访问过于频繁'), 'http-429-rate-limited'),
    (re.compile(r'(?i)\b(?:http\s+)?(?:500|502|503|504)\b|\bbad\s+gateway\b|\bservice\s+unavailable\b|\bgateway\s+timeout\b|服务异常|系统繁忙'), 'http-5xx-error'),
    (re.compile(r'(?i)\b(?:http\s+)?404\b'), 'http-404-not-found'),
    (re.compile(r'(?i)\b(?:access\s+denied|request\s+blocked|permission\s+denied)\b|访问受限'), 'access-blocked'),
)

# Linear O(n) shell lexer & case-sensitive argv classifier for mutating root/system-package
# commands (zero catastrophic backtracking; never blocks read-only queries like `dpkg -l`,
# `rpm -qi`, `pacman -Ss`, `apt-get -s`, `sudo-helper`, comments, or quoted heredoc bodies).
_MAX_SHELL_INSPECT_CHARS = 65_536
_ENV_ASSIGN_TOKEN_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*=')
_SHELL_WRAPPER_CMDS = frozenset(('env', 'command', 'exec', 'nohup', 'nice', 'time', 'builtin'))

_APT_MUTATING_SUBCMDS = frozenset((
    'update', 'upgrade', 'dist-upgrade', 'full-upgrade',
    'install', 'reinstall', 'remove', 'purge', 'autoremove', 'build-dep',
))
_APT_SIMULATE_FLAGS = frozenset(('-s', '--simulate', '--just-print', '--dry-run', '--recon', '--no-act', '-h', '--help', '-v', '--version'))
_APT_VALUE_FLAGS = frozenset(('-o', '-c', '-t', '--option', '--config-file', '--target-release', '--default-release'))

_APK_MUTATING_SUBCMDS = frozenset(('add', 'del', 'update', 'upgrade', 'fix'))
_APK_SIMULATE_FLAGS = frozenset(('-s', '--simulate', '-h', '--help', '-V', '--version'))

_YUM_MUTATING_SUBCMDS = frozenset(('install', 'reinstall', 'update', 'upgrade', 'remove', 'erase', 'groupinstall', 'localinstall', 'downgrade'))
_ZYPPER_MUTATING_SUBCMDS = frozenset(('in', 'install', 'rm', 'remove', 'up', 'update', 'dup', 'dist-upgrade'))
_BREW_MUTATING_SUBCMDS = frozenset(('install', 'reinstall', 'upgrade', 'uninstall', 'remove'))
_SVC_MUTATING_SUBCMDS = frozenset(('start', 'stop', 'restart', 'reload', 'enable', 'disable'))

_NONROOT_PKG_STDERR_RE = re.compile(
    r'(?i)(?:'
    r'are you root\?'
    r'|could not open lock file\s+/var/lib/(?:dpkg|apt)'
    r'|unable to lock the administration directory'
    r'|must be root'
    r'|sudo:\s*(?:command not found|not found|effective uid is not 0|a password is required)'
    r'|permission denied.*\b(?:/var/lib/dpkg|/var/cache/apt|/etc/apt|/usr/local|/usr/bin|/lib/apk|/var/cache/apk)\b'
    r'|read-only file system'
    r'|operation not permitted.*\b(?:/var/lib/dpkg|/var/cache/apt|/etc/apt|/usr/|/lib/apk|/sys/|/proc/)\b'
    r')'
)

_OFFLINE_PKG_STDERR_RE = re.compile(
    r'(?i)(?:'
    r'temporary failure in name resolution'
    r'|failed to establish a new connection'
    r'|newconnectionerror'
    r'|proxyerror'
    r'|network is unreachable'
    r'|connection refused'
    r'|enotfound\s+registry\.npmjs\.org'
    r'|eai_again'
    r')'
)


def _extract_command_substitutions(text: str) -> Tuple[str, ...]:
    """Extract inner bodies of top-level `$(...)` outside single quotes in linear time."""
    out = []
    i = 0
    n = len(text)
    in_single = False
    in_double = False
    escaped = False
    while i < n:
        ch = text[i]
        if escaped:
            escaped = False
            i += 1
            continue
        if ch == '\\' and not in_single:
            escaped = True
            i += 1
            continue
        if ch == "'" and not in_double:
            in_single = not in_single
            i += 1
            continue
        if ch == '"' and not in_single:
            in_double = not in_double
            i += 1
            continue
        if not in_single and ch == '$' and i + 1 < n and text[i + 1] == '(':
            start = i + 2
            depth = 1
            j = start
            sub_s = False
            sub_d = False
            sub_esc = False
            while j < n and depth > 0:
                c = text[j]
                if sub_esc:
                    sub_esc = False
                elif c == '\\' and not sub_s:
                    sub_esc = True
                elif c == "'" and not sub_d:
                    sub_s = not sub_s
                elif c == '"' and not sub_s:
                    sub_d = not sub_d
                elif not sub_s and not sub_d:
                    if c == '(':
                        depth += 1
                    elif c == ')':
                        depth -= 1
                j += 1
            if depth == 0:
                out.append(text[start:j - 1])
                i = j
                continue
        i += 1
    return tuple(out)


def _tokenize_shell_commands(command: str) -> Tuple[Tuple[str, ...], ...]:
    """Tokenize a shell script into argv tuples in strict O(n) time.

    - Splits ONLY on real POSIX newlines (`\\n`, never Unicode U+2028) and shell operators
      (`;`, `&&`, `||`, `|`, `&`).
    - Properly skips comments (`# ...` at token start outside quotes).
    - Tracks queued heredocs (`<<EOF`, `<<- 'EOF'`) AFTER quote awareness so quoted `<<EOF`
      is ignored, quoted heredoc bodies are skipped, and unquoted heredoc bodies still have
      `$(...)` command substitutions inspected.
    """
    if not isinstance(command, str) or not command.strip():
        return ()
    text = command[:_MAX_SHELL_INSPECT_CHARS].replace('\r\n', '\n')
    n = len(text)
    i = 0

    commands: List[Tuple[str, ...]] = []
    cur_tokens: List[str] = []
    cur_buf: List[str] = []
    token_started = False
    in_single = False
    in_double = False
    pending_heredocs: List[Tuple[str, bool, bool]] = []  # (delim, strip_tabs, quoted)
    expecting_heredoc_delim = False
    heredoc_strip_tabs = False
    heredoc_quoted = False
    sub_bodies: List[str] = []

    def _flush_token() -> None:
        nonlocal token_started, expecting_heredoc_delim, heredoc_strip_tabs, heredoc_quoted
        if not token_started:
            return
        tok = ''.join(cur_buf)
        cur_buf.clear()
        token_started = False
        if expecting_heredoc_delim:
            if tok:
                pending_heredocs.append((tok, heredoc_strip_tabs, heredoc_quoted))
            expecting_heredoc_delim = False
            heredoc_strip_tabs = False
            heredoc_quoted = False
        else:
            cur_tokens.append(tok)

    def _flush_cmd() -> None:
        _flush_token()
        if cur_tokens:
            commands.append(tuple(cur_tokens))
            cur_tokens.clear()

    def _consume_heredocs(pos: int) -> int:
        nonlocal pending_heredocs
        if not pending_heredocs:
            return pos
        queue = list(pending_heredocs)
        pending_heredocs = []
        for delim, strip_tabs, quoted in queue:
            body_lines: List[str] = []
            while pos < n:
                nl = text.find('\n', pos)
                if nl == -1:
                    line = text[pos:]
                    pos = n
                else:
                    line = text[pos:nl]
                    pos = nl + 1
                cmp_line = line.lstrip('\t') if strip_tabs else line
                if cmp_line == delim:
                    break
                if not quoted:
                    body_lines.append(line)
            if not quoted and body_lines:
                sub_bodies.extend(_extract_command_substitutions('\n'.join(body_lines)))
        return pos

    while i < n:
        ch = text[i]
        if in_single:
            if ch == "'":
                in_single = False
            else:
                cur_buf.append(ch)
            i += 1
            continue
        if in_double:
            if ch == '\\' and i + 1 < n and text[i + 1] in ('"', '\\', '$', '`', '\n'):
                if text[i + 1] != '\n':
                    cur_buf.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_double = False
                i += 1
                continue
            if ch == '$' and i + 1 < n and text[i + 1] == '(':
                # Record $(...) inside double quotes too
                subs = _extract_command_substitutions(text[i:])
                if subs:
                    sub_bodies.append(subs[0])
            cur_buf.append(ch)
            i += 1
            continue

        # Outside quotes
        if ch == '\\' and i + 1 < n:
            if text[i + 1] == '\n':
                i += 2
                continue
            token_started = True
            if expecting_heredoc_delim:
                heredoc_quoted = True
            cur_buf.append(text[i + 1])
            i += 2
            continue
        if ch == "'":
            in_single = True
            token_started = True
            if expecting_heredoc_delim:
                heredoc_quoted = True
            i += 1
            continue
        if ch == '"':
            in_double = True
            token_started = True
            if expecting_heredoc_delim:
                heredoc_quoted = True
            i += 1
            continue
        if ch == '#' and not token_started:
            nl = text.find('\n', i)
            if nl == -1:
                break
            i = nl
            continue
        if ch == '$' and i + 1 < n and text[i + 1] == '(':
            # Extract command substitution body and advance past matching ')'
            start = i + 2
            depth = 1
            j = start
            s_q = False
            d_q = False
            esc = False
            while j < n and depth > 0:
                c = text[j]
                if esc:
                    esc = False
                elif c == '\\' and not s_q:
                    esc = True
                elif c == "'" and not d_q:
                    s_q = not s_q
                elif c == '"' and not s_q:
                    d_q = not d_q
                elif not s_q and not d_q:
                    if c == '(':
                        depth += 1
                    elif c == ')':
                        depth -= 1
                j += 1
            if depth == 0:
                sub_bodies.append(text[start:j - 1])
                token_started = True
                cur_buf.append(text[i:j])
                i = j
                continue
        if ch == '<' and i + 1 < n and text[i + 1] == '<':
            _flush_token()
            if i + 2 < n and text[i + 2] == '<':
                # Here-string `<<<` (not a heredoc)
                i += 3
                continue
            strip_tabs = (i + 2 < n and text[i + 2] == '-')
            i += 3 if strip_tabs else 2
            expecting_heredoc_delim = True
            heredoc_strip_tabs = strip_tabs
            heredoc_quoted = False
            continue
        if ch == '\n':
            _flush_cmd()
            i = _consume_heredocs(i + 1)
            continue
        if ch in (';', '|', '&'):
            _flush_cmd()
            if ch in ('|', '&') and i + 1 < n and text[i + 1] == ch:
                i += 2
            else:
                i += 1
            continue
        if ch in ('(', ')'):
            _flush_cmd()
            i += 1
            continue
        if ch in (' ', '\t'):
            _flush_token()
            i += 1
            continue
        token_started = True
        cur_buf.append(ch)
        i += 1

    _flush_cmd()

    # Recursively inspect any $(...) bodies (depth-bounded by remaining budget)
    for sub in sub_bodies[:16]:
        if sub.strip():
            commands.extend(_tokenize_shell_commands(sub))
    return tuple(commands)


def _strip_command_wrappers(argv: Tuple[str, ...]) -> Tuple[str, ...]:
    """Unwrap leading VAR=val assignments, `!`, `env`, `command`, `exec`, `nohup`, `nice`, `timeout`."""
    idx = 0
    n = len(argv)
    while idx < n:
        tok = argv[idx]
        if tok == '!' or _ENV_ASSIGN_TOKEN_RE.match(tok):
            idx += 1
            continue
        base = tok.rsplit('/', 1)[-1]
        if base in _SHELL_WRAPPER_CMDS:
            idx += 1
            # Skip short/long options to wrapper (e.g. `env -i -u FOO`, `command -p`, `nice -n 5`)
            while idx < n and argv[idx].startswith('-') and argv[idx] != '--':
                flag = argv[idx]
                idx += 1
                if base == 'env' and flag in ('-u', '--unset', '-C', '--chdir') and idx < n:
                    idx += 1
                elif base == 'nice' and flag in ('-n', '--adjustment') and idx < n:
                    idx += 1
            if idx < n and argv[idx] == '--':
                idx += 1
            continue
        if base == 'timeout':
            idx += 1
            while idx < n and argv[idx].startswith('-'):
                flag = argv[idx]
                idx += 1
                if flag in ('-k', '-s', '--kill-after', '--signal') and idx < n:
                    idx += 1
            if idx < n:
                idx += 1  # duration argument
            continue
        break
    return argv[idx:]


def _classify_argv_constraint(argv: Tuple[str, ...]) -> Optional[Tuple[str, str]]:
    """Classify a single parsed argv tuple for mutating root/system-package operations (case-sensitive)."""
    core = _strip_command_wrappers(argv)
    if not core:
        return None
    cmd = core[0].rsplit('/', 1)[-1]
    args = core[1:]

    if cmd in ('sudo', 'doas'):
        return ('nonroot-system-package', 'sudo')

    if cmd == 'su':
        if not args or args[0] in ('-', 'root', '-c', '-l', '--login', '--command'):
            return ('nonroot-system-package', 'su')
        return None

    if cmd in ('apt', 'apt-get'):
        if any(a in _APT_SIMULATE_FLAGS for a in args):
            return None
        i = 0
        while i < len(args):
            a = args[i]
            if a in _APT_VALUE_FLAGS:
                i += 2
                continue
            if a.startswith('-'):
                i += 1
                continue
            if a in _APT_MUTATING_SUBCMDS:
                return ('nonroot-system-package', 'apt')
            return None
        return None

    if cmd == 'dpkg':
        for a in args:
            if a in ('-l', '--list', '-L', '--listfiles', '-s', '--status', '-S', '--search', '-I', '--info', '-c', '--contents', '-h', '--help', '--version', '--print-architecture'):
                return None
            if a in ('-i', '--install', '--unpack', '--configure', '-r', '--remove', '-P', '--purge'):
                return ('nonroot-system-package', 'dpkg')
            if a.startswith('-') and not a.startswith('--') and any(ch in a[1:] for ch in ('i', 'r', 'P')):
                return ('nonroot-system-package', 'dpkg')
        return None

    if cmd == 'apk':
        if any(a in _APK_SIMULATE_FLAGS for a in args):
            return None
        for a in args:
            if a.startswith('-'):
                continue
            if a in _APK_MUTATING_SUBCMDS:
                return ('nonroot-system-package', 'apk')
            return None
        return None

    if cmd in ('yum', 'dnf'):
        if any(a in ('-h', '--help', '--version') for a in args):
            return None
        i = 0
        while i < len(args):
            a = args[i]
            if a in ('-c', '--config', '--setopt', '--enablerepo', '--disablerepo', '--releasever', '--installroot'):
                i += 2
                continue
            if a.startswith('-'):
                i += 1
                continue
            if a in _YUM_MUTATING_SUBCMDS:
                return ('nonroot-system-package', 'yum/dnf')
            return None
        return None

    if cmd == 'rpm':
        # Query (-q/--query) and verify (-V/--verify) are strictly read-only, even when combined like `-qi`!
        for a in args:
            if a in ('-q', '--query', '-V', '--verify', '-h', '--help', '--version'):
                return None
            if a.startswith('-') and not a.startswith('--') and ('q' in a[1:] or 'V' in a[1:]):
                return None
        for a in args:
            if a in ('--install', '--upgrade', '--freshen', '--erase'):
                return ('nonroot-system-package', 'rpm')
            if a.startswith('-') and not a.startswith('--') and any(ch in a[1:] for ch in ('i', 'U', 'F', 'e')):
                return ('nonroot-system-package', 'rpm')
        return None

    if cmd == 'pacman':
        # Search/info/list/query modes (`-Ss`, `-Si`, `-Sl`, `-Sg`, `-Q*`) are read-only!
        for a in args:
            if a in ('--search', '--info', '--list', '--groups', '--query', '-h', '--help', '-V', '--version'):
                return None
            if a.startswith('-') and not a.startswith('--'):
                flags = a[1:]
                if 'Q' in flags:
                    return None
                if 'S' in flags and any(ro in flags for ro in ('s', 'i', 'l', 'g', 'p')):
                    return None
        for a in args:
            if a in ('--sync', '--upgrade', '--remove'):
                return ('nonroot-system-package', 'pacman')
            if a.startswith('-') and not a.startswith('--') and any(ch in a[1:] for ch in ('S', 'U', 'R')):
                return ('nonroot-system-package', 'pacman')
        return None

    if cmd == 'zypper':
        if any(a in ('--dry-run', '-D', '-h', '--help', '--version') for a in args):
            return None
        for a in args:
            if a.startswith('-'):
                continue
            if a in _ZYPPER_MUTATING_SUBCMDS:
                return ('nonroot-system-package', 'zypper')
            return None
        return None

    if cmd == 'brew':
        for a in args:
            if a.startswith('-'):
                continue
            if a in _BREW_MUTATING_SUBCMDS:
                return ('nonroot-system-package', 'brew')
            return None
        return None

    if cmd == 'systemctl':
        for a in args:
            if a.startswith('-'):
                continue
            if a in _SVC_MUTATING_SUBCMDS:
                return ('nonroot-system-package', 'service-mgmt')
            return None
        return None

    if cmd == 'service':
        pos = [a for a in args if not a.startswith('-')]
        if len(pos) >= 2 and pos[1] in _SVC_MUTATING_SUBCMDS:
            return ('nonroot-system-package', 'service-mgmt')
        return None

    if cmd in ('mount', 'umount'):
        if args and not all(a in ('-h', '--help', '-V', '--version', '-l', '--show-labels') for a in args):
            return ('nonroot-system-package', 'mount')
        return None

    return None


def detect_disallowed_sandbox_command(command: str) -> Optional[Tuple[str, str]]:
    """Return `(constraint_class, matched_tool)` if a shell command tries root/system-package mutation."""
    for argv in _tokenize_shell_commands(command):
        hit = _classify_argv_constraint(argv)
        if hit is not None:
            return hit
    return None


def detect_sandbox_env_constraint_from_result(
    tool_name: str,
    args_obj: Dict[str, Any],
    tool_res: Dict[str, Any],
) -> Optional[Tuple[str, str]]:
    """Classify non-root / read-only / offline package install constraints from a failed sandbox tool result."""
    if tool_name not in ('sandbox_exec', 'sandbox_python'):
        return None
    err_str = str(tool_res.get('error') or '').strip()
    if err_str == 'sandbox-nonroot-system-package-disallowed':
        blocked = str(tool_res.get('blocked_command') or 'system-package-manager').strip()
        return ('nonroot-system-package', blocked)
    pre_constraint = str(tool_res.get('constraint') or '').strip()
    if pre_constraint in ('nonroot-system-package', 'nonroot-readonly-fs', 'offline-package-install'):
        return (pre_constraint, str(tool_res.get('blocked_command') or pre_constraint))
    if tool_res.get('ok') is True and tool_res.get('exit_code') in (None, 0):
        return None
    # Inspect ONLY structured error + stderr (never arbitrary stdout prose)
    stderr = str(tool_res.get('stderr') or '')
    combined = f'{err_str}\n{stderr[:1600]}'
    if _NONROOT_PKG_STDERR_RE.search(combined):
        return ('nonroot-readonly-fs', 'permission-or-readonly-fs')
    cmd = str(args_obj.get('command') or '') if tool_name == 'sandbox_exec' else ''
    if re.search(r'\b(?:pip|pip3|uv\s+pip|npm|pnpm|yarn|npx)\s+(?:install|add)\b', cmd):
        if _OFFLINE_PKG_STDERR_RE.search(combined):
            return ('offline-package-install', 'package-registry-unreachable')
    return None


def build_sandbox_constraint_guidance(constraint_class: str, detail: str = '') -> str:
    """Return concise, actionable pivot guidance for read-only / non-root / offline sandbox constraints."""
    if constraint_class in ('nonroot-system-package', 'nonroot-readonly-fs'):
        tool_note = f' (`{detail}`)' if detail else ''
        return (
            f'[System] Sandbox runs as a non-root user with a read-only system root; '
            f'system package installation / root privilege commands{tool_note} cannot succeed. '
            'Do NOT retry apt/apt-get/apk/yum/dnf/dpkg/sudo or write to system paths. '
            'Pivot immediately to writable user paths (/mnt/user-data/workspace, /mnt/user-data/outputs, /tmp) '
            'and available runtime alternatives: '
            '(1) use already-installed binaries & Python libraries (check with `python3 -c "import ..."` or `which ...`); '
            '(2) if egress proxy is enabled and a pure-Python/Node package is required, install into user space '
            '(`pip install --user` or `python3 -m venv /mnt/user-data/.venv` / `npm --prefix /mnt/user-data/.npm`); '
            '(3) for web screenshots or HTML-to-image/PDF visual checks, use `sandbox_browser_open` + '
            '`sandbox_browser_action(kind="screenshot", full_page=true)` instead of installing browser/PDF system packages; '
            '(4) generate deliverables with pure Python/HTML/SVG/Markdown/CSV/Office libraries and publish via `present_files`.'
        )
    return (
        '[System] Package registry installation failed in this sandbox environment (offline or restricted egress). '
        'Do NOT retry `pip install` / `npm install` repeatedly. '
        'Pivot immediately to pre-installed Python standard library / sandbox libraries or pure HTML/SVG/JSON/CSV generation '
        'under /mnt/user-data/workspace and /mnt/user-data/outputs.'
    )


def _normalize_host(url: str) -> str:
    try:
        host = (urlparse(url).hostname or '').strip().lower()
    except Exception:
        host = ''
    if host.startswith('www.'):
        host = host[4:]
    return host


def _classify_error_category(sample: str) -> str:
    for pattern, code in _BROWSER_ERROR_STATUS_PATTERNS:
        if pattern.search(sample):
            return code
    return 'access-blocked'


def _detect_browser_error_page(title: str, text: str) -> Optional[str]:
    """Detect terse HTTP/WAF error pages and return ONLY a fixed canonical category code."""
    clean_title = title.strip()
    clean_text = text.strip()
    if len(clean_text) > 900:
        return None
    if clean_title and _BROWSER_ERROR_TITLE_RE.search(clean_title):
        return _classify_error_category(clean_title)
    if clean_text:
        m = _BROWSER_ERROR_BODY_RE.search(clean_text)
        if m:
            return _classify_error_category(m.group(0))
    return None

_VOLATILE_TOKEN_RE = re.compile(
    r'(?i)(?:'
    r'\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?:Z|[+-]\d{2}:?\d{2})?\b'
    r'|\b\d{1,2}:\d{2}(?::\d{2})?\b'
    r'|^(?:date|etag|x-request-id|x-trace-id|x-amzn-requestid|cf-ray)\s*:[^\r\n]*$'
    r'|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b'
    r'|\b[0-9a-f]{16,}\b'
    r'|\b\d+(?:\.\d+)?%?\b'
    r')',
    re.MULTILINE,
)


def _normalize_volatile_text(text: str) -> str:
    """Strip timestamps, request IDs, and ticking numbers so live clocks cannot reset stagnation."""
    cleaned = _VOLATILE_TOKEN_RE.sub('#', text)
    return re.sub(r'\s+', ' ', cleaned).strip()


def _canonical_sha256(obj: Any) -> str:
    raw = json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=False, default=str).encode('utf-8')
    return hashlib.sha256(raw).hexdigest()[:24]


def project_tool_result_for_model(res_json: str, *, max_chars: int = DEFAULT_TOOL_RESULT_MAX_CHARS) -> str:
    """Bound a single serialized tool result before feeding it back to the LLM context."""
    if not isinstance(res_json, str) or len(res_json) <= max_chars or max_chars < 256:
        return res_json
    head_len = int(max_chars * 0.72)
    tail_len = max_chars - head_len - 96
    if tail_len < 64:
        tail_len = 64
    omitted = len(res_json) - head_len - tail_len
    return (
        res_json[:head_len]
        + f' ...[truncated {omitted} chars]... '
        + res_json[-tail_len:]
    )


def _classify_tool_outcome(tool_res: Dict[str, Any]) -> Tuple[bool, str, Optional[int], str]:
    """Return `(is_failure, error_code, exit_code, stable_result_fingerprint)`."""
    ok_flag = tool_res.get('ok')
    err_obj = tool_res.get('error')
    exit_code: Optional[int] = None

    raw_exit = tool_res.get('exit_code')
    if raw_exit is None and isinstance(tool_res.get('result'), dict):
        raw_exit = tool_res['result'].get('exit_code')
    if isinstance(raw_exit, int) and not isinstance(raw_exit, bool):
        exit_code = raw_exit

    error_code = ''
    if isinstance(err_obj, dict):
        name = str(err_obj.get('name') or err_obj.get('code') or '').strip()
        val = str(err_obj.get('value') or err_obj.get('message') or '').strip()[:160]
        error_code = f'{name}:{val}' if name and val else (name or val or 'tool-error')
    elif isinstance(err_obj, str) and err_obj.strip():
        error_code = err_obj.strip()[:160]

    is_failure = (ok_flag is False) or bool(error_code) or (exit_code is not None and exit_code != 0)
    stable_payload: Dict[str, Any] = {
        'failed': is_failure,
        'error_code': error_code,
        'exit_code': exit_code,
    }
    if is_failure:
        stderr_raw = str(tool_res.get('stderr') or '')
        if not stderr_raw and isinstance(tool_res.get('result'), dict):
            stderr_raw = str(tool_res['result'].get('stderr') or '')
        stable_payload['stderr_head'] = stderr_raw.strip()[:200]
    else:
        stdout_raw = str(tool_res.get('stdout') or '')
        if not stdout_raw and isinstance(tool_res.get('result'), dict):
            stdout_raw = str(tool_res['result'].get('stdout') or '')
        stable_payload['stdout_head'] = stdout_raw.strip()[:200]
    return is_failure, error_code, exit_code, _canonical_sha256(stable_payload)


@dataclass(frozen=True)
class GuardObservation:
    tool_name: str
    call_fp: str
    result_fp: str
    is_failure: bool
    error_code: str
    norm_failure_fp: str = ''


@dataclass(frozen=True)
class GuardDecision:
    action: str  # 'allow' | 'warning' | 'blocked'
    reason: str = ''
    attempts: int = 0
    guidance: str = ''


class ToolExecutionGuard:
    """Detects repeated equivalent failures, A->B oscillations, and no-progress streaks."""

    def __init__(
        self,
        *,
        initial_plan=None,
        window_size: int = DEFAULT_GUARD_WINDOW,
        warn_repeat_threshold: int = 2,
        block_repeat_threshold: int = 3,
        oscillation_cycles: int = 3,
        no_progress_window: int = 10,
        no_progress_threshold: int = 8,
    ) -> None:
        self.handoff_required = False
        self._progress = set()
        self._pages = {}
        self._browser_url_counts: Dict[str, int] = {}
        self._browser_host_block_counts: Dict[str, int] = {}
        self._browser_total_blocks = 0
        self._env_constraint_counts: Dict[str, int] = {}
        self._compute_evidence_count = 0
        self._last_defect_counts: Dict[str, int] = {}
        self._pending = {(step.get('id'), step.get('title'), step.get('expected_deliverable'))
                         for step in (initial_plan or {}).get('steps', [])
                         if step.get('status') in ('pending', 'in_progress', 'blocked')}
        self._polls = 0
        self._stagnant = 0
        self._wrote_file = False
        self._micro_append_path = ''
        self._micro_append_streak = 0
        self._exec_sprawl_streak = 0
        self._failed_verify_counts: Dict[str, int] = {}
        self._history: Deque[GuardObservation] = deque(maxlen=max(4, window_size))
        self._warn_repeat = max(2, warn_repeat_threshold)
        self._block_repeat = max(self._warn_repeat + 1, block_repeat_threshold)
        self._oscillation_cycles = max(2, oscillation_cycles)
        self._no_progress_window = max(4, no_progress_window)
        self._no_progress_threshold = max(3, no_progress_threshold)

    @staticmethod
    def fingerprint_call(tool_name: str, args_obj: Dict[str, Any], *, workspace_generation: int = 0) -> str:
        # Preserve shell command whitespace/quotes faithfully; normalize only JSON key order.
        return _canonical_sha256({
            'tool': tool_name,
            'args': args_obj,
            'workspace_generation': workspace_generation,
        })

    def before_dispatch(
        self,
        tool_name: str,
        args_obj: Dict[str, Any],
        *,
        workspace_generation: int = 0,
    ) -> GuardDecision:
        """Fail closed before executing a tool call that already failed identically N-1 times."""
        call_fp = self.fingerprint_call(tool_name, args_obj, workspace_generation=workspace_generation)
        consecutive_failures = 0
        expected_result_fp: Optional[str] = None
        for obs in reversed(self._history):
            if obs.call_fp == call_fp and obs.is_failure:
                if expected_result_fp is None:
                    expected_result_fp = obs.result_fp
                elif obs.result_fp != expected_result_fp:
                    break
                consecutive_failures += 1
            else:
                break
        if consecutive_failures >= self._block_repeat - 1:
            return GuardDecision(
                action='blocked',
                reason='repeated-equivalent-failure',
                attempts=consecutive_failures + 1,
                guidance=(
                    f'Blocked repeated failing call to `{tool_name}` ({consecutive_failures} identical failures). '
                    'Inspect the root error or change approach instead of repeating the same call.'
                ),
            )
        if tool_name == 'sandbox_exec':
            cmd = str(args_obj.get('command') or '')
            disallowed = detect_disallowed_sandbox_command(cmd)
            if disallowed is not None:
                c_class, matched_tool = disallowed
                prior = self._env_constraint_counts.get(c_class, 0) + self._env_constraint_counts.get('nonroot-readonly-fs', 0)
                if prior >= 2:
                    return GuardDecision(
                        action='blocked',
                        reason='sandbox-env-constraint-loop',
                        attempts=prior + 1,
                        guidance=build_sandbox_constraint_guidance(c_class, matched_tool),
                    )
        return GuardDecision(action='allow')

    def _observe_progress(self, name, args, result):
        # Stable evidence only. A new call id, timestamp, URL receipt or plan revision
        # with no change in the underlying work must not reset the window.
        evidence = set()
        if name == 'present_files':
            for item in result.get('files') or []:
                if item.get('acceptance') == 'passed' and item.get('sha256'):
                    evidence.add(('accepted', item['sha256']))
        elif result.get('ok') is True:
            if name in ('sandbox_write_file', 'sandbox_str_replace') and result.get('sha256'):
                evidence.add(('written', result.get('path'), result['sha256']))
            elif name in ('web_fetch', 'web_search'):
                for item in result.get('sources') or []:
                    if item.get('source_id') and item.get('url'):
                        evidence.add(('source', item['url'].partition('#')[0]))
            elif name in ('sandbox_read_file', 'sandbox_read_tool_result'):
                key = (name, result.get('path'), result.get('sha256') or args.get('result_ref'))
                if result.get('mode') == 'lines':
                    start_ln, end_ln = result.get('start_line'), result.get('end_line')
                    if key[-1] and type(start_ln) is int and type(end_ln) is int and 1 <= start_ln <= end_ln:
                        lkey = ('lines', *key)
                        spans = self._pages.setdefault(lkey, [])
                        if not any(left <= start_ln and end_ln <= right for left, right in spans):
                            evidence.add(('line_page', lkey, start_ln, end_ln))
                            spans.append((start_ln, end_ln))
                            merged = []
                            for left, right in sorted(spans):
                                if merged and merged[-1][1] + 1 >= left:
                                    merged[-1] = (merged[-1][0], max(right, merged[-1][1]))
                                else:
                                    merged.append((left, right))
                            self._pages[lkey] = merged
                elif result.get('mode') == 'search' and key[-1]:
                    res_matches = result.get('matches') if isinstance(result.get('matches'), list) else []
                    if res_matches:
                        evidence.add(('result_search', key[-1], _canonical_sha256(res_matches)))
                    else:
                        evidence.add(('result_search_empty', key[-1]))
                else:
                    start, end = args.get('offset', 0), result.get('next_offset')
                    if key[-1] and type(start) is int and type(end) is int and 0 <= start < end:
                        spans = self._pages.setdefault(key, [])
                        if not any(left <= start and end <= right for left, right in spans):
                            evidence.add(('page', key, start, end))
                            spans.append((start, end))
                            merged = []
                            for left, right in sorted(spans):
                                if merged and merged[-1][1] >= left:
                                    merged[-1] = (merged[-1][0], max(right, merged[-1][1]))
                                else:
                                    merged.append((left, right))
                            self._pages[key] = merged
            elif name == 'sandbox_list_files':
                evidence.add(('listing', _canonical_sha256(result.get('entries', []))))
            elif name == 'sandbox_glob':
                g_matches = result.get('matches') if isinstance(result.get('matches'), list) else []
                if g_matches:
                    evidence.add(('glob', result.get('root'), _canonical_sha256(g_matches)))
                else:
                    evidence.add(('glob_empty', result.get('root')))
            elif name == 'sandbox_grep':
                g_matches = result.get('matches') if isinstance(result.get('matches'), list) else []
                if g_matches:
                    evidence.add(('grep', result.get('root'), _canonical_sha256(g_matches)))
                else:
                    evidence.add(('grep_empty', result.get('root')))
            elif name == 'sandbox_verify_artifact':
                v_path = str(result.get('path') or args.get('path') or '')
                v_sha = str(result.get('sha256') or '')
                v_status = str(result.get('verification_status') or '').strip().lower()
                if result.get('validation_passed') is True and v_status in ('passed', '') and v_path and v_sha:
                    evidence.add(('verified_artifact', v_path, v_sha))
                raw_defects = result.get('defects')
                if isinstance(raw_defects, list) and v_path:
                    d_key = f'verify:{v_path}'
                    prev_cnt = self._last_defect_counts.get(d_key)
                    cur_cnt = len(raw_defects)
                    self._last_defect_counts[d_key] = cur_cnt
                    if prev_cnt is None or cur_cnt < prev_cnt:
                        evidence.add(('verify_defects', v_path, v_sha, cur_cnt))
            elif name == 'update_plan':
                pending = set()
                for step in result.get('plan', {}).get('steps', []):
                    key = (step.get('id'), step.get('title'), step.get('expected_deliverable'))
                    if step.get('status') == 'done' and key in self._pending:
                        evidence.add(('done', key[1:]))
                    if step.get('status') in ('pending', 'in_progress', 'blocked'):
                        pending.add(key)
                self._pending = pending
            elif name == 'sandbox_view_image' and result.get('visual_passed') is True:
                evidence.add(('visual', result['revision_id']))
            elif name in ('sandbox_browser_open', 'sandbox_browser_snapshot', 'sandbox_browser_action'):
                sc = result.get('screenshot')
                if isinstance(sc, dict) and sc.get('path') and sc.get('sha256'):
                    evidence.add(('screenshot', str(sc['path']), str(sc['sha256'])))
                url = str(result.get('url') or '').partition('#')[0].strip()
                title = str(result.get('title') or '').strip()[:120]
                text = str(
                    result.get('extracted_text')
                    or result.get('visible_text')
                    or result.get('text_excerpt')
                    or ''
                ).strip()
                if (url or text) and not _detect_browser_error_page(title, text):
                    norm_text = _normalize_volatile_text(text[:2500])
                    page_fp = _canonical_sha256({
                        'url': url,
                        'title': _normalize_volatile_text(title),
                        'text': norm_text,
                    })
                    ev_key = ('browser', url, page_fp)
                    if ev_key not in self._progress and self._browser_url_counts.get(url, 0) < 3:
                        self._browser_url_counts[url] = self._browser_url_counts.get(url, 0) + 1
                        evidence.add(ev_key)
            elif name in ('sandbox_exec', 'sandbox_python'):
                out_parts = []
                for key in ('stdout', 'result'):
                    val = result.get(key)
                    if isinstance(val, str) and val.strip():
                        out_parts.append(val.strip())
                combined_out = '\n'.join(out_parts)
                norm_out = _normalize_volatile_text(combined_out[:2500])
                if norm_out:
                    out_fp = _canonical_sha256({'tool': name, 'out': norm_out})
                    ev_key = ('compute', name, out_fp)
                    if ev_key not in self._progress and self._compute_evidence_count < 48:
                        self._compute_evidence_count += 1
                        evidence.add(ev_key)
                # Failure-to-success recovery counts once per distinct normalized prior failure signature
                # (stripped of timestamps/volatile tokens) so ticking failure loops cannot spoof progress.
                if (
                    len(self._history) >= 2
                    and self._history[-2].is_failure
                    and not self._history[-1].is_failure
                ):
                    rec_fp = self._history[-2].norm_failure_fp or self._history[-2].result_fp
                    rec_key = ('recovery', name, rec_fp)
                    if rec_key not in self._progress:
                        evidence.add(rec_key)
                # Structured verification / defect reduction progress keyed by normalized target/output
                # (never raw call_fp) so volatile ticks cannot spoof stagnation resets.
                if result.get('validation_passed') is True:
                    val_target = _normalize_volatile_text(
                        str(result.get('path') or result.get('artifact_id') or args.get('path') or norm_out or '')[:512]
                    )
                    val_fp = _canonical_sha256({'tool': name, 'target': val_target, 'out': norm_out})
                    evidence.add(('validation_passed', name, val_fp))
                raw_defects = result.get('defects')
                if isinstance(raw_defects, list):
                    prev_cnt = self._last_defect_counts.get(name)
                    cur_cnt = len(raw_defects)
                    self._last_defect_counts[name] = cur_cnt
                    if prev_cnt is not None and cur_cnt < prev_cnt:
                        evidence.add(('defects_reduced', name, cur_cnt))
            elif name == 'sandbox_ensure_capability':
                cap = str(result.get('capability') or args.get('capability') or '').strip()
                if cap:
                    evidence.add(('capability', cap))
        if evidence - self._progress:
            self._stagnant = 0
            self._progress.update(evidence)
            self._polls = 0
            # Genuine verified progress resets consecutive environment-constraint streaks
            self._env_constraint_counts.clear()
        elif name == 'sandbox_list_files' and result.get('ok') is True and self._polls < 12:
            self._polls += 1
        else:
            self._stagnant += 1

    @property
    def has_progress(self) -> bool:
        """True once at least one verified evidence item has been recorded in this turn."""
        return bool(self._progress)

    def step_limit(self, ceiling):
        # Preserve the caller's hard limit. Evidence earns additional review steps.
        return min(ceiling, 12 + 3 * len(self._progress))

    def after_result(
        self,
        tool_name: str,
        args_obj: Dict[str, Any],
        tool_res: Dict[str, Any],
        *,
        workspace_generation: int = 0,
    ) -> GuardDecision:
        """Record tool result and return `'allow'`, `'warning'`, or `'blocked'`."""
        browser_gate = (tool_name in ('sandbox_browser_open', 'sandbox_browser_action', 'sandbox_browser_snapshot')
                        and tool_res.get('human_takeover_required') is True
                        and tool_res.get('error') in ('CAPTCHA_REQUIRED', 'AUTH_REQUIRED'))
        source_gate = (tool_name in ('sandbox_exec', 'sandbox_python')
                       and tool_res.get('error') == 'SOURCE_VERIFICATION_REQUIRED')
        if browser_gate or source_gate:
            self.handoff_required = True
            return GuardDecision('warning', 'human-verification-required', 1,
                                 'Stop automation. Explain the verification barrier and any missing evidence. '
                                 'Ask for manual verification if a live page exists, otherwise request data '
                                 'or permission to change source. Never invent unavailable results.')
        if (
            tool_name in ('sandbox_browser_open', 'sandbox_browser_action', 'sandbox_browser_snapshot')
            and tool_res.get('error') == 'sandbox-full-capability-unavailable'
        ):
            call_fp = self.fingerprint_call(tool_name, args_obj, workspace_generation=workspace_generation)
            is_failure, error_code, _exit_code, result_fp = _classify_tool_outcome(tool_res)
            self._history.append(
                GuardObservation(
                    tool_name=tool_name,
                    call_fp=call_fp,
                    result_fp=result_fp,
                    is_failure=is_failure,
                    error_code=error_code,
                )
            )
            self._stagnant += 1
            prior_unavail = sum(
                1 for obs in self._history if obs.error_code == 'sandbox-full-capability-unavailable'
            )
            if prior_unavail >= 2:
                return GuardDecision(
                    'blocked',
                    'capability-unavailable',
                    prior_unavail,
                    'Managed browser capability (`full`) is not enabled in this sandbox environment. '
                    'Do not retry browser tools; explain this environment limitation clearly.',
                )
            return GuardDecision(
                'warning',
                'capability-unavailable',
                1,
                '[System] Managed browser capability (`full`) is not enabled in this sandbox. '
                'Do NOT retry `sandbox_browser_*` tools; pivot to an available alternative or explain the limitation.',
            )
        call_fp = self.fingerprint_call(tool_name, args_obj, workspace_generation=workspace_generation)
        is_failure, error_code, exit_code, result_fp = _classify_tool_outcome(tool_res)
        norm_fail_fp = ''
        if is_failure:
            raw_stderr = str(tool_res.get('stderr') or '')
            if not raw_stderr and isinstance(tool_res.get('result'), dict):
                raw_stderr = str(tool_res['result'].get('stderr') or '')
            norm_fail_fp = _canonical_sha256({
                'tool': tool_name,
                'exit_code': exit_code,
                'error_code': _normalize_volatile_text(error_code),
                'stderr': _normalize_volatile_text(raw_stderr[:250]),
            })
        self._history.append(
            GuardObservation(
                tool_name=tool_name,
                call_fp=call_fp,
                result_fp=result_fp,
                is_failure=is_failure,
                error_code=error_code,
                norm_failure_fp=norm_fail_fp,
            )
        )

        self._observe_progress(tool_name, args_obj, tool_res)

        env_warning_candidate: Optional[GuardDecision] = None
        env_constraint = detect_sandbox_env_constraint_from_result(tool_name, args_obj, tool_res)
        if env_constraint is not None:
            c_class, c_detail = env_constraint
            self._env_constraint_counts[c_class] = self._env_constraint_counts.get(c_class, 0) + 1
            if c_class in ('nonroot-system-package', 'nonroot-readonly-fs'):
                total_hits = (
                    self._env_constraint_counts.get('nonroot-system-package', 0)
                    + self._env_constraint_counts.get('nonroot-readonly-fs', 0)
                )
            else:
                total_hits = self._env_constraint_counts[c_class]
            guidance = build_sandbox_constraint_guidance(c_class, c_detail)
            if total_hits >= 3:
                return GuardDecision(
                    action='blocked',
                    reason='sandbox-env-constraint-loop',
                    attempts=total_hits,
                    guidance=guidance,
                )
            env_warning_candidate = GuardDecision(
                action='warning',
                reason='sandbox-env-constraint',
                attempts=total_hits,
                guidance=guidance,
            )

        if tool_name in ('sandbox_browser_open', 'sandbox_browser_action', 'sandbox_browser_snapshot') and tool_res.get('ok') is True:
            b_url = str(tool_res.get('url') or args_obj.get('url') or '').strip()
            b_title = str(tool_res.get('title') or '').strip()[:120]
            b_text = str(
                tool_res.get('extracted_text')
                or tool_res.get('visible_text')
                or tool_res.get('text_excerpt')
                or ''
            ).strip()
            host = _normalize_host(b_url) or 'target-site'
            err_code = _detect_browser_error_page(b_title, b_text)
            if err_code:
                self._browser_host_block_counts[host] = self._browser_host_block_counts.get(host, 0) + 1
                self._browser_total_blocks += 1
                host_hits = self._browser_host_block_counts[host]
                if host_hits >= 3 or self._browser_total_blocks >= 4:
                    self.handoff_required = True
                    return GuardDecision(
                        action='warning',
                        reason='source-access-blocked',
                        attempts=host_hits,
                        guidance=(
                            f'[System] Target host `{host}` repeatedly returned access-blocked/error pages '
                            f'(`{err_code}`, {host_hits} consecutive hits). Stop calling browser tools immediately. '
                            'Explain the access restriction honestly to the user, summarize any verified facts '
                            'already collected, and ask whether they want to switch to another data source or '
                            'take over the browser manually. Never fabricate missing data.'
                        ),
                    )
                if host_hits == 2:
                    return GuardDecision(
                        action='warning',
                        reason='source-access-blocked',
                        attempts=host_hits,
                        guidance=(
                            f'[System] Host `{host}` returned `{err_code}` {host_hits} times in a row. '
                            f'Do NOT keep opening more URLs on `{host}` — switch to a different page/source '
                            'if authorized, or stop and explain the access restriction to the user.'
                        ),
                    )
            elif b_url or b_text:
                # Reset consecutive host failure streak upon any successful non-error page load.
                self._browser_host_block_counts.pop(host, None)
        # 1. Consecutive equivalent failure check (same call_fp + same result_fp)
        if is_failure:
            eq_fail_streak = 0
            for obs in reversed(self._history):
                if obs.is_failure and obs.call_fp == call_fp and obs.result_fp == result_fp:
                    eq_fail_streak += 1
                else:
                    break
            if eq_fail_streak >= self._block_repeat:
                return GuardDecision(
                    action='blocked',
                    reason='repeated-equivalent-failure',
                    attempts=eq_fail_streak,
                    guidance=(
                        f'Stopped after {eq_fail_streak} identical failures on `{tool_name}` '
                        f'({error_code or "non-zero exit"}). Change strategy or ask the user for guidance.'
                    ),
                )
            if eq_fail_streak == self._warn_repeat:
                return GuardDecision(
                    action='warning',
                    reason='repeated-equivalent-failure',
                    attempts=eq_fail_streak,
                    guidance=(
                        f'[System] Notice: `{tool_name}` just failed identically {eq_fail_streak} times '
                        f'({error_code or "non-zero exit"}). Do NOT repeat the exact same call — inspect the root '
                        'cause, revise your plan via `update_plan` (with `revision_reason`) if needed, and switch to an alternative approach.'
                    ),
                )

            # 1b. Same tool + same error_code repeated 3+ times even with slight arg tweaks
            err_streak = 0
            if error_code:
                for obs in reversed(self._history):
                    if obs.is_failure and obs.tool_name == tool_name and obs.error_code == error_code:
                        err_streak += 1
                    else:
                        break
                if err_streak >= self._block_repeat + 1:
                    return GuardDecision(
                        action='blocked',
                        reason='repeated-same-error',
                        attempts=err_streak,
                        guidance=(
                            f'Stopped after {err_streak} consecutive `{tool_name}` failures with the same error '
                            f'({error_code}).'
                        ),
                    )
                if err_streak == self._warn_repeat + 1:
                    return GuardDecision(
                        action='warning',
                        reason='repeated-same-error',
                        attempts=err_streak,
                        guidance=(
                            f'[System] Notice: `{tool_name}` failed {err_streak} times with `{error_code}`. '
                            'Re-evaluate your plan via `update_plan` (with `revision_reason`) and pivot to a different strategy before retrying.'
                        ),
                    )

        # 2. A -> B oscillation detection (2-step cycle repeated `oscillation_cycles` times with no progress)
        need = self._oscillation_cycles * 2
        if len(self._history) >= need:
            tail = list(self._history)[-need:]
            a, b = tail[0], tail[1]
            if a.call_fp != b.call_fp and all(obs.is_failure for obs in tail):
                if all(tail[i].call_fp == (a.call_fp if i % 2 == 0 else b.call_fp) for i in range(need)):
                    return GuardDecision(
                        action='blocked',
                        reason='oscillating-failure-loop',
                        attempts=self._oscillation_cycles,
                        guidance=(
                            f'Stopped oscillating failure loop between `{a.tool_name}` and `{b.tool_name}` '
                            f'({self._oscillation_cycles} cycles with no progress).'
                        ),
                    )

        # 3. No-progress failure density check (8 of last 10 failed)
        if len(self._history) >= self._no_progress_window:
            recent = list(self._history)[-self._no_progress_window:]
            fail_count = sum(1 for obs in recent if obs.is_failure)
            if fail_count >= self._no_progress_threshold:
                return GuardDecision(
                    action='blocked',
                    reason='no-progress-streak',
                    attempts=fail_count,
                    guidance=(
                        f'Stopped after {fail_count}/{self._no_progress_window} recent tool calls failed without '
                        'verified progress.'
                    ),
                )

        if self._stagnant >= self._no_progress_window:
            return GuardDecision('blocked', 'no-effective-progress', self._stagnant,
                                 'Stopped after repeated calls without new delivery evidence.')
        if env_warning_candidate is not None:
            return env_warning_candidate
        if self._stagnant == self._no_progress_window - 2:
            return GuardDecision(
                'warning',
                'no-effective-progress',
                self._stagnant,
                '[System] Approaching tool progress limit (2 steps left before wrap-up). '
                'If you have files ready, move/save final deliverables to /mnt/user-data/outputs, '
                'call present_files, and update update_plan now — or change approach immediately.',
            )
        # 4. Passive KV-cache-safe token-efficiency nudges against micro-stepping sprawl
        if not is_failure and tool_name in ('sandbox_write_file', 'sandbox_str_replace'):
            self._wrote_file = True
        if not is_failure and tool_name == 'sandbox_verify_artifact':
            v_path = str(tool_res.get('path') or args_obj.get('path') or '')
            if v_path:
                if tool_res.get('validation_passed') is True:
                    self._failed_verify_counts.pop(v_path, None)
                elif tool_res.get('validation_passed') is False:
                    vc = self._failed_verify_counts.get(v_path, 0) + 1
                    self._failed_verify_counts[v_path] = vc
                    if vc >= 3 and vc % 2 == 1:
                        self._exec_sprawl_streak = 0
                        return GuardDecision(
                            'warning',
                            'verify-churn',
                            vc,
                            f'[System] Token-efficiency notice: `sandbox_verify_artifact` has failed {vc} times on '
                            f'`{v_path}`. Stop fixing one defect per turn — batch ALL remaining blocking fixes in ONE '
                            'script edit, re-run, and re-verify once.',
                        )
        if (
            not is_failure
            and tool_name == 'sandbox_write_file'
            and bool(args_obj.get('append'))
            and isinstance(args_obj.get('content'), str)
            and len(args_obj['content']) < 4096
        ):
            w_path = str(args_obj.get('path') or '')
            if w_path and w_path == self._micro_append_path:
                self._micro_append_streak += 1
            else:
                self._micro_append_path = w_path
                self._micro_append_streak = 1
            self._exec_sprawl_streak = 0
            if self._micro_append_streak == 3:
                return GuardDecision(
                    'warning',
                    'micro-append-sprawl',
                    self._micro_append_streak,
                    '[System] Token-efficiency notice: you appended 3 small chunks in a row. '
                    'Write the remaining file content in ONE `sandbox_write_file` call (up to 256 KiB supported) '
                    'instead of splitting across many turns.',
                )
        else:
            self._micro_append_path = ''
            self._micro_append_streak = 0
            if not is_failure and self._wrote_file and tool_name in ('sandbox_exec', 'sandbox_python'):
                self._exec_sprawl_streak += 1
                if self._exec_sprawl_streak == 4:
                    return GuardDecision(
                        'warning',
                        'exec-sprawl',
                        self._exec_sprawl_streak,
                        '[System] Token-efficiency notice: 4 consecutive shell/python steps after authoring files. '
                        'Chain remaining commands with `&&` in ONE call, then run `sandbox_verify_artifact` and '
                        'batch `present_files` + `update_plan` to finish concisely.',
                    )
            else:
                self._exec_sprawl_streak = 0
        return GuardDecision(action='allow')
