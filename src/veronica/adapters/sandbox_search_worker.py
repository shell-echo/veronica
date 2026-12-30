"""Standalone symlink-safe glob and grep worker executed inside the coding sandbox."""
import base64
import fcntl
import json
import os
import stat
import sys
from contextlib import ExitStack

DIRECTORY = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
MAX_WALK_ENTRIES = 10_000
MAX_DIR_ENTRIES = 4_096
MAX_WALK_DEPTH = 16
MAX_GREP_FILE_BYTES = 2 * 1024 * 1024
MAX_GREP_SCAN_BYTES = 16 * 1024 * 1024
MAX_REGEX_LEN = 256
MAX_NFA_STATES = 256
MAX_REPEAT_BOUND = 32
MAX_GROUP_DEPTH = 8
MAX_REGEX_STEP_BUDGET = 4_000_000
DEFAULT_SKIP_DIRS = frozenset((
    '.git', 'node_modules', '__pycache__', '.venv', 'venv',
    '.mypy_cache', '.pytest_cache', '.tox', '.cache',
))


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


class _BudgetExceeded(Exception):
    pass


def _make_pred(singles, ranges, shorthands, negated):
    def _m(ch):
        hit = ch in singles
        if not hit:
            for lo, hi in ranges:
                if lo <= ch <= hi:
                    hit = True
                    break
        if not hit:
            for sh in shorthands:
                if (sh == 'd' and ch.isdigit()) or (sh == 'D' and not ch.isdigit()):
                    hit = True; break
                if (sh == 'w' and (ch.isalnum() or ch == '_')) or (sh == 'W' and not (ch.isalnum() or ch == '_')):
                    hit = True; break
                if (sh == 's' and ch.isspace()) or (sh == 'S' and not ch.isspace()):
                    hit = True; break
        return (not hit) if negated else hit
    return _m


def _compile_linear_regex(pattern, case_sensitive):
    require(isinstance(pattern, str) and 1 <= len(pattern) <= MAX_REGEX_LEN, 'unsafe-regex')
    n = len(pattern)
    pos = [0]
    depth = [0]

    def fold(c):
        return c if case_sensitive else c.lower()

    def parse_alt():
        brs = [parse_seq()]
        while pos[0] < n and pattern[pos[0]] == '|':
            pos[0] += 1
            brs.append(parse_seq())
        return brs[0] if len(brs) == 1 else ('alt', tuple(brs))

    def parse_seq():
        items = []
        while pos[0] < n and pattern[pos[0]] not in (')', '|'):
            atom = parse_atom()
            if pos[0] < n and pattern[pos[0]] in ('*', '+', '?', '{'):
                require(atom[0] not in ('bol', 'eol', 'empty'), 'invalid-pattern')
                q = pattern[pos[0]]
                if q == '*':
                    lo, hi = 0, None; pos[0] += 1
                elif q == '+':
                    lo, hi = 1, None; pos[0] += 1
                elif q == '?':
                    lo, hi = 0, 1; pos[0] += 1
                else:
                    eb = pattern.find('}', pos[0] + 1)
                    require(eb > pos[0], 'invalid-pattern')
                    parts = pattern[pos[0] + 1:eb].split(',')
                    require(len(parts) in (1, 2) and all(p == '' or p.isdigit() for p in parts) and any(parts), 'invalid-pattern')
                    lo = int(parts[0]) if parts[0] else 0
                    hi = int(parts[1]) if (len(parts) == 2 and parts[1]) else (lo if len(parts) == 1 else None)
                    require(lo <= MAX_REPEAT_BOUND and (hi is None or (lo <= hi <= MAX_REPEAT_BOUND)), 'unsafe-regex')
                    pos[0] = eb + 1
                if pos[0] < n and pattern[pos[0]] == '?':
                    pos[0] += 1
                require(pos[0] >= n or pattern[pos[0]] not in ('*', '+', '?', '{'), 'invalid-pattern')
                atom = ('rep', atom, lo, hi)
            items.append(atom)
        if not items:
            return ('empty',)
        return items[0] if len(items) == 1 else ('seq', tuple(items))

    def read_cls_tok():
        ch = pattern[pos[0]]
        if ch == '\\':
            require(pos[0] + 1 < n, 'invalid-pattern')
            nx = pattern[pos[0] + 1]; pos[0] += 2
            if nx in ('d', 'D', 'w', 'W', 's', 'S'):
                return 'sh', nx
            return 'ch', {'n': '\n', 't': '\t', 'r': '\r'}.get(nx, nx)
        pos[0] += 1
        return 'ch', ch

    def parse_atom():
        ch = pattern[pos[0]]
        require(ch not in ('*', '+', '?', '{', ')'), 'invalid-pattern')
        if ch == '^':
            pos[0] += 1; return ('bol',)
        if ch == '$':
            pos[0] += 1; return ('eol',)
        if ch == '.':
            pos[0] += 1; return ('any',)
        if ch == '(':
            depth[0] += 1
            require(depth[0] <= MAX_GROUP_DEPTH, 'unsafe-regex')
            pos[0] += 1
            if pos[0] < n and pattern[pos[0]] == '?':
                require(pattern[pos[0] + 1:pos[0] + 2] == ':', 'unsafe-regex')
                pos[0] += 2
            inner = parse_alt()
            require(pos[0] < n and pattern[pos[0]] == ')', 'invalid-pattern')
            pos[0] += 1; depth[0] -= 1
            return inner
        if ch == '[':
            pos[0] += 1
            neg = False
            if pos[0] < n and pattern[pos[0]] == '^':
                neg = True; pos[0] += 1
            singles, ranges, shs = [], [], []
            first = True
            while pos[0] < n:
                if pattern[pos[0]] == ']' and not first:
                    pos[0] += 1
                    return ('pred', _make_pred(frozenset(singles), tuple(ranges), tuple(shs), neg))
                first = False
                tk, tv = read_cls_tok()
                if tk == 'sh':
                    shs.append(tv); continue
                if pos[0] + 1 < n and pattern[pos[0]] == '-' and pattern[pos[0] + 1] != ']':
                    pos[0] += 1
                    ek, ev = read_cls_tok()
                    require(ek == 'ch' and ord(tv) <= ord(ev), 'invalid-pattern')
                    if case_sensitive:
                        ranges.append((tv, ev))
                    elif (tv.isupper() and ev.isupper()) or (tv.islower() and ev.islower()):
                        ranges.append((tv.lower(), ev.lower()))
                    elif ord(ev) - ord(tv) <= 256:
                        for cp in range(ord(tv), ord(ev) + 1):
                            singles.append(chr(cp).lower())
                    else:
                        ranges.append((tv.lower(), ev.lower()))
                else:
                    singles.append(fold(tv))
            raise ValueError('invalid-pattern')
        if ch == '\\':
            require(pos[0] + 1 < n, 'invalid-pattern')
            nx = pattern[pos[0] + 1]; pos[0] += 2
            require(nx not in '123456789bBAZ', 'unsafe-regex')
            if nx in ('d', 'D', 'w', 'W', 's', 'S'):
                return ('pred', _make_pred(frozenset(), (), (nx,), False))
            return ('lit', fold({'n': '\n', 't': '\t', 'r': '\r'}.get(nx, nx)))
        pos[0] += 1
        return ('lit', fold(ch))

    ast = parse_alt()
    require(pos[0] == n, 'invalid-pattern')

    eps, bol_e, eol_e, matchers, targets = [], [], [], [], []

    def ns():
        require(len(eps) < MAX_NFA_STATES, 'unsafe-regex')
        sid = len(eps)
        eps.append([]); bol_e.append([]); eol_e.append([]); matchers.append(None); targets.append(-1)
        return sid

    def build(node):
        k = node[0]
        if k == 'empty':
            s = ns(); return s, s
        if k == 'bol':
            s, e = ns(), ns(); bol_e[s].append(e); return s, e
        if k == 'eol':
            s, e = ns(), ns(); eol_e[s].append(e); return s, e
        if k == 'any':
            s, e = ns(), ns(); matchers[s] = lambda c: c != '\n'; targets[s] = e; return s, e
        if k == 'lit':
            lit = node[1]
            s, e = ns(), ns(); matchers[s] = lambda c, x=lit: c == x; targets[s] = e; return s, e
        if k == 'pred':
            s, e = ns(), ns(); matchers[s] = node[1]; targets[s] = e; return s, e
        if k == 'seq':
            fs, ce = build(node[1][0])
            for sub in node[1][1:]:
                ss, se = build(sub); eps[ce].append(ss); ce = se
            return fs, ce
        if k == 'alt':
            s, e = ns(), ns()
            for br in node[1]:
                bs, be = build(br); eps[s].append(bs); eps[be].append(e)
            return s, e
        sub, lo, hi = node[1], node[2], node[3]
        cs = ns(); ce = cs
        for _ in range(lo):
            ss, se = build(sub); eps[ce].append(ss); ce = se
        if hi is None:
            ls, le = ns(), ns(); ss, se = build(sub)
            eps[ce].append(ls); eps[ls].extend((ss, le)); eps[se].extend((ss, le))
            return cs, le
        for _ in range(hi - lo):
            oe = ns(); ss, se = build(sub)
            eps[ce].extend((ss, oe)); eps[se].append(oe); ce = oe
        return cs, ce

    start, accept = build(ast)
    ns_cnt = len(eps)

    def clos(ab, ae):
        tbl = [0] * ns_cnt
        for st in range(ns_cnt):
            vis = 1 << st; stk = [st]
            while stk:
                u = stk.pop()
                nx = list(eps[u])
                if ab:
                    nx.extend(bol_e[u])
                if ae:
                    nx.extend(eol_e[u])
                for v in nx:
                    b = 1 << v
                    if not (vis & b):
                        vis |= b; stk.append(v)
            tbl[st] = vis
        return tbl

    ep = clos(False, False); eb = clos(True, False); ee = clos(False, True); ebe = clos(True, True)
    sp = ep[start]; sb = eb[start]; acc = 1 << accept
    tep = [ep[t] if t >= 0 else 0 for t in targets]
    cmask = 0
    for idx, fn in enumerate(matchers):
        if fn is not None:
            cmask |= 1 << idx

    def search_line(line, budget):
        txt = line if case_sensitive else line.lower()
        if not txt:
            if budget[0] <= 0:
                raise _BudgetExceeded()
            budget[0] -= 1
            return bool(ebe[start] & acc)
        cur = sb
        if cur & acc:
            return True
        for idx, ch in enumerate(txt):
            if budget[0] <= 0:
                raise _BudgetExceeded()
            budget[0] -= 1
            if idx > 0:
                cur |= sp
                if cur & acc:
                    return True
            nxt = 0
            act = cur & cmask
            while act:
                lsb = act & -act; st = lsb.bit_length() - 1; act ^= lsb
                if matchers[st](ch):
                    nxt |= tep[st]
            cur = nxt
            if cur & acc:
                return True
        cur |= sp
        out = 0
        m = cur
        while m:
            lsb = m & -m; out |= ee[lsb.bit_length() - 1]; m ^= lsb
        return bool(out & acc)

    return search_line


def _match_seg(seg, pat):
    si = pi = 0
    star_pi = -1
    star_si = 0
    sn, pn = len(seg), len(pat)
    while si < sn:
        if pi < pn and (pat[pi] == '?' or pat[pi] == seg[si]):
            si += 1; pi += 1
        elif pi < pn and pat[pi] == '*':
            star_pi = pi; star_si = si; pi += 1
        elif star_pi != -1:
            pi = star_pi + 1; star_si += 1; si = star_si
        else:
            return False
    while pi < pn and pat[pi] == '*':
        pi += 1
    return pi == pn


def _match_glob(rel_path, pattern):
    pat = pattern.strip().lstrip('/')
    if not pat or len(pat) > 256:
        return False
    s_segs = [s for s in rel_path.split('/') if s]
    if '/' not in pat:
        return bool(s_segs) and _match_seg(s_segs[-1], pat)
    p_segs = [p for p in pat.split('/') if p]
    if len(p_segs) > 64 or len(s_segs) > 64:
        return False
    collapsed = []
    for seg in p_segs:
        if seg == '**' and collapsed and collapsed[-1] == '**':
            continue
        collapsed.append(seg)
    p_segs = collapsed
    sn = len(s_segs)
    dp = [False] * (sn + 1)
    dp[0] = True
    for p_seg in p_segs:
        nxt = [False] * (sn + 1)
        if p_seg == '**':
            seen_true = False
            for j in range(sn + 1):
                if dp[j]:
                    seen_true = True
                nxt[j] = seen_true
        else:
            for j in range(1, sn + 1):
                if dp[j - 1] and _match_seg(s_segs[j - 1], p_seg):
                    nxt[j] = True
        dp = nxt
    return dp[sn]


def _walk_files(base_fd, base_virtual_path, *, skip_dirs, walk_state, max_walk=None):
    eff_max = MAX_WALK_ENTRIES if max_walk is None else max_walk

    def _recurse(cur_fd, rel_prefix, depth):
        if depth > MAX_WALK_DEPTH:
            walk_state['truncated'] = True
            return
        if walk_state['seen'] >= eff_max:
            walk_state['truncated'] = True
            return
        names = []
        try:
            with os.scandir(cur_fd) as it:
                for de in it:
                    if len(names) >= MAX_DIR_ENTRIES:
                        walk_state['truncated'] = True
                        break
                    names.append(de.name)
        except OSError:
            return
        names.sort()
        for entry in names:
            if walk_state['seen'] >= eff_max:
                walk_state['truncated'] = True
                return
            walk_state['seen'] += 1
            try:
                info = os.stat(entry, dir_fd=cur_fd, follow_symlinks=False)
            except OSError:
                continue
            rel = f'{rel_prefix}/{entry}' if rel_prefix else entry
            if stat.S_ISDIR(info.st_mode):
                if entry in skip_dirs:
                    continue
                try:
                    child_fd = os.open(entry, DIRECTORY, dir_fd=cur_fd)
                except OSError:
                    continue
                try:
                    yield from _recurse(child_fd, rel, depth + 1)
                finally:
                    os.close(child_fd)
            elif stat.S_ISREG(info.st_mode) and info.st_nlink == 1:
                yield f'{base_virtual_path}/{rel}', rel, entry, cur_fd, info

    yield from _recurse(base_fd, '', 0)


def _open_root_dir(stack, top_fd, virtual_path):
    require(virtual_path.startswith('/mnt/user-data/'), 'invalid-path')
    rel = virtual_path[len('/mnt/user-data/'):].rstrip('/')
    parts = [p for p in rel.split('/') if p]
    require(len(parts) >= 1 and not any(p in ('.', '..') for p in parts), 'invalid-path')
    require(parts[0] in ('workspace', 'outputs', 'uploads'), 'invalid-root')
    cur = top_fd
    for part in parts:
        fd = os.open(part, DIRECTORY, dir_fd=cur)
        stack.callback(os.close, fd)
        cur = fd
    return cur, '/mnt/user-data/' + '/'.join(parts)


def operate_search(req, root='/mnt/user-data'):
    op = req['operation']
    base_path = req.get('path') or '/mnt/user-data/workspace'
    with ExitStack() as stack:
        top = os.open(root, DIRECTORY)
        stack.callback(os.close, top)
        fcntl.flock(top, fcntl.LOCK_SH)
        try:
            base_fd, norm_base = _open_root_dir(stack, top, base_path)
        except FileNotFoundError:
            if op == 'glob':
                return dict(ok=True, root=base_path, pattern=req['pattern'], matches=[], total_matches=0, truncated=False)
            return dict(ok=True, root=base_path, query=req['query'], matches=[], total_matches=0, files_scanned=0, truncated=False)

        walk_state = {'seen': 0, 'truncated': False}
        if op == 'glob':
            pattern = req['pattern']
            max_results = min(max(1, int(req.get('max_results', 100))), 200)
            skip = set(DEFAULT_SKIP_DIRS)
            for seg in pattern.replace('\\', '/').split('/'):
                skip.discard(seg)
            matches = []
            truncated = False
            for vpath, rel, _entry, _pfd, info in _walk_files(base_fd, norm_base, skip_dirs=skip, walk_state=walk_state):
                if _match_glob(rel, pattern):
                    if len(matches) >= max_results:
                        truncated = True
                        break
                    matches.append(dict(path=vpath, size=info.st_size))
            return dict(ok=True, root=norm_base, pattern=pattern, matches=matches,
                        total_matches=len(matches), truncated=bool(truncated or walk_state['truncated']))

        require(op == 'grep', 'invalid-operation')
        query = req['query']
        use_regex = bool(req.get('regex', False))
        case_sensitive = bool(req.get('case_sensitive', True))
        file_glob = req.get('glob') or ''
        max_matches = min(max(1, int(req.get('max_matches', 50))), 100)
        rx_search = _compile_linear_regex(query, case_sensitive) if use_regex else None
        needle = query if case_sensitive else query.lower()

        matches = []
        truncated = False
        files_scanned = 0
        bytes_scanned = 0
        step_budget = [MAX_REGEX_STEP_BUDGET]
        for vpath, rel, entry, pfd, info in _walk_files(base_fd, norm_base, skip_dirs=DEFAULT_SKIP_DIRS, walk_state=walk_state):
            if file_glob and not _match_glob(rel, file_glob):
                continue
            if info.st_size > MAX_GREP_FILE_BYTES:
                bytes_scanned += min(info.st_size, 65536)
                if bytes_scanned > MAX_GREP_SCAN_BYTES:
                    truncated = True
                    break
                continue
            if bytes_scanned + info.st_size > MAX_GREP_SCAN_BYTES:
                truncated = True
                break
            try:
                ffd = os.open(entry, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=pfd)
                with os.fdopen(ffd, 'rb') as fh:
                    finfo = os.fstat(ffd)
                    if (
                        not stat.S_ISREG(finfo.st_mode)
                        or finfo.st_nlink != 1
                        or (finfo.st_dev, finfo.st_ino) != (info.st_dev, info.st_ino)
                    ):
                        continue
                    raw = fh.read(MAX_GREP_FILE_BYTES + 1)
            except OSError:
                continue
            bytes_scanned += len(raw)
            if bytes_scanned > MAX_GREP_SCAN_BYTES:
                truncated = True
                break
            if len(raw) > MAX_GREP_FILE_BYTES or b'\x00' in raw[:4096]:
                continue
            files_scanned += 1
            try:
                text = raw.decode('utf-8')
            except UnicodeDecodeError:
                continue
            for lineno, line in enumerate(text.splitlines(), 1):
                hit = False
                if rx_search is not None:
                    try:
                        hit = rx_search(line, step_budget)
                    except _BudgetExceeded:
                        truncated = True
                        break
                else:
                    hit = (needle in line) if case_sensitive else (needle in line.lower())
                if hit:
                    if len(matches) >= max_matches:
                        truncated = True
                        break
                    matches.append(dict(path=vpath, line=lineno, text=line[:240]))
            if truncated:
                break
        return dict(ok=True, root=norm_base, query=query, matches=matches,
                    total_matches=len(matches), files_scanned=files_scanned,
                    truncated=bool(truncated or walk_state['truncated']))


if __name__ == '__main__':
    try:
        print(json.dumps(operate_search(json.loads(base64.b64decode(sys.argv[1])))))
    except (OSError, UnicodeError, RecursionError):
        print(json.dumps(dict(ok=False, error='sandbox-file-inaccessible')))
    except ValueError as error:
        print(json.dumps(dict(ok=False, error='sandbox-file-' + str(error))))
