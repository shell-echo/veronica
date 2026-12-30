"""Zero-dependency linear-time Thompson NFA regular expression matcher.

Guarantees worst-case O(states * len(text)) matching with zero backtracking,
strictly bounded state count (<= 256), exact `^` / `$` line-anchor semantics,
and an explicit cumulative character-step budget for host-process safety.
"""
from __future__ import annotations

from typing import Callable, List, Optional, Sequence, Tuple

MAX_PATTERN_LEN = 256
MAX_NFA_STATES = 256
MAX_REPEAT_BOUND = 32
MAX_GROUP_DEPTH = 8


class RegexBudgetExceeded(Exception):
    """Raised when cumulative NFA search work exceeds the configured step budget."""


class LinearRegexError(ValueError):
    """Raised on invalid syntax or unsupported/non-regular constructs."""


def _make_char_pred(
    singles: frozenset[str],
    ranges: Tuple[Tuple[str, str], ...],
    shorthands: Tuple[str, ...],
    negated: bool,
) -> Callable[[str], bool]:
    def _match(ch: str) -> bool:
        hit = ch in singles
        if not hit:
            for lo, hi in ranges:
                if lo <= ch <= hi:
                    hit = True
                    break
        if not hit:
            for sh in shorthands:
                if sh == 'd' and ch.isdigit():
                    hit = True
                    break
                if sh == 'D' and not ch.isdigit():
                    hit = True
                    break
                if sh == 'w' and (ch.isalnum() or ch == '_'):
                    hit = True
                    break
                if sh == 'W' and not (ch.isalnum() or ch == '_'):
                    hit = True
                    break
                if sh == 's' and ch.isspace():
                    hit = True
                    break
                if sh == 'S' and not ch.isspace():
                    hit = True
                    break
        return (not hit) if negated else hit

    return _match


def _shorthand_pred(code: str) -> Callable[[str], bool]:
    if code == 'd':
        return lambda ch: ch.isdigit()
    if code == 'D':
        return lambda ch: not ch.isdigit()
    if code == 'w':
        return lambda ch: ch.isalnum() or ch == '_'
    if code == 'W':
        return lambda ch: not (ch.isalnum() or ch == '_')
    if code == 's':
        return lambda ch: ch.isspace()
    if code == 'S':
        return lambda ch: not ch.isspace()
    raise LinearRegexError('unsafe-regex')


class _Parser:
    def __init__(self, pattern: str, *, case_sensitive: bool, max_len: int) -> None:
        if not isinstance(pattern, str) or not pattern or len(pattern) > max_len:
            raise LinearRegexError('unsafe-regex')
        self.pat = pattern
        self.n = len(pattern)
        self.i = 0
        self.case_sensitive = case_sensitive
        self.depth = 0

    def _fold(self, ch: str) -> str:
        return ch if self.case_sensitive else ch.lower()

    def parse(self) -> tuple:
        node = self._parse_alt()
        if self.i != self.n:
            raise LinearRegexError('invalid-pattern')
        return node

    def _parse_alt(self) -> tuple:
        branches = [self._parse_seq()]
        while self.i < self.n and self.pat[self.i] == '|':
            self.i += 1
            branches.append(self._parse_seq())
        return branches[0] if len(branches) == 1 else ('alt', tuple(branches))

    def _parse_seq(self) -> tuple:
        items: List[tuple] = []
        while self.i < self.n and self.pat[self.i] not in (')', '|'):
            atom = self._parse_atom()
            atom = self._parse_quantifiers(atom)
            items.append(atom)
        if not items:
            return ('empty',)
        return items[0] if len(items) == 1 else ('seq', tuple(items))

    def _parse_quantifiers(self, atom: tuple) -> tuple:
        if self.i >= self.n:
            return atom
        ch = self.pat[self.i]
        if ch not in ('*', '+', '?', '{'):
            return atom
        if atom[0] in ('bol', 'eol', 'empty'):
            raise LinearRegexError('invalid-pattern')
        if ch == '*':
            lo, hi = 0, None
            self.i += 1
        elif ch == '+':
            lo, hi = 1, None
            self.i += 1
        elif ch == '?':
            lo, hi = 0, 1
            self.i += 1
        else:
            end_b = self.pat.find('}', self.i + 1)
            if end_b < 0:
                raise LinearRegexError('invalid-pattern')
            body = self.pat[self.i + 1:end_b]
            parts = body.split(',')
            if len(parts) not in (1, 2) or not all(p == '' or p.isdigit() for p in parts) or not any(parts):
                raise LinearRegexError('invalid-pattern')
            lo = int(parts[0]) if parts[0] else 0
            hi = int(parts[1]) if (len(parts) == 2 and parts[1]) else (lo if len(parts) == 1 else None)
            if lo > MAX_REPEAT_BOUND or (hi is not None and (hi > MAX_REPEAT_BOUND or hi < lo)):
                raise LinearRegexError('unsafe-regex')
            self.i = end_b + 1
        # Accept lazy quantifier suffix (`*?`, `+?`, `??`, `{m,n}?`); reject stacked quantifiers
        if self.i < self.n and self.pat[self.i] == '?':
            self.i += 1
        if self.i < self.n and self.pat[self.i] in ('*', '+', '?', '{'):
            raise LinearRegexError('invalid-pattern')
        return ('rep', atom, lo, hi)

    def _parse_atom(self) -> tuple:
        ch = self.pat[self.i]
        if ch in ('*', '+', '?', '{', ')'):
            raise LinearRegexError('invalid-pattern')
        if ch == '^':
            self.i += 1
            return ('bol',)
        if ch == '$':
            self.i += 1
            return ('eol',)
        if ch == '.':
            self.i += 1
            return ('any',)
        if ch == '(':
            self.depth += 1
            if self.depth > MAX_GROUP_DEPTH:
                raise LinearRegexError('unsafe-regex')
            self.i += 1
            if self.i < self.n and self.pat[self.i] == '?':
                if self.pat[self.i + 1:self.i + 2] == ':':
                    self.i += 2
                else:
                    raise LinearRegexError('unsafe-regex')
            inner = self._parse_alt()
            if self.i >= self.n or self.pat[self.i] != ')':
                raise LinearRegexError('invalid-pattern')
            self.i += 1
            self.depth -= 1
            return inner
        if ch == '[':
            return self._parse_class()
        if ch == '\\':
            return self._parse_escape()
        self.i += 1
        return ('lit', self._fold(ch))

    def _parse_escape(self) -> tuple:
        if self.i + 1 >= self.n:
            raise LinearRegexError('invalid-pattern')
        nxt = self.pat[self.i + 1]
        self.i += 2
        if nxt in '123456789':
            raise LinearRegexError('unsafe-regex')
        if nxt in ('d', 'D', 'w', 'W', 's', 'S'):
            return ('pred', _shorthand_pred(nxt))
        if nxt in ('b', 'B', 'A', 'Z'):
            raise LinearRegexError('unsafe-regex')
        esc_map = {'n': '\n', 't': '\t', 'r': '\r', 'f': '\f', 'v': '\v'}
        return ('lit', self._fold(esc_map.get(nxt, nxt)))

    def _parse_class(self) -> tuple:
        self.i += 1  # consume '['
        negated = False
        if self.i < self.n and self.pat[self.i] == '^':
            negated = True
            self.i += 1
        singles: List[str] = []
        ranges: List[Tuple[str, str]] = []
        shorthands: List[str] = []
        first = True
        while self.i < self.n:
            ch = self.pat[self.i]
            if ch == ']' and not first:
                self.i += 1
                return ('pred', _make_char_pred(frozenset(singles), tuple(ranges), tuple(shorthands), negated))
            first = False
            tok_kind, tok_val = self._read_class_token()
            if tok_kind == 'sh':
                shorthands.append(tok_val)
                continue
            if self.i + 1 < self.n and self.pat[self.i] == '-' and self.pat[self.i + 1] != ']':
                self.i += 1  # consume '-'
                end_kind, end_val = self._read_class_token()
                if end_kind != 'ch':
                    raise LinearRegexError('invalid-pattern')
                lo_c, hi_c = tok_val, end_val
                if ord(lo_c) > ord(hi_c):
                    raise LinearRegexError('invalid-pattern')
                if self.case_sensitive:
                    ranges.append((lo_c, hi_c))
                else:
                    # Fold range endpoints carefully (e.g. A-Z -> a-z, A-z covers both)
                    if lo_c.isupper() and hi_c.isupper():
                        ranges.append((lo_c.lower(), hi_c.lower()))
                    elif lo_c.islower() and hi_c.islower():
                        ranges.append((lo_c, hi_c))
                    else:
                        if ord(hi_c) - ord(lo_c) <= 256:
                            for cp in range(ord(lo_c), ord(hi_c) + 1):
                                singles.append(chr(cp).lower())
                        else:
                            ranges.append((lo_c.lower(), hi_c.lower()))
            else:
                singles.append(self._fold(tok_val))
        raise LinearRegexError('invalid-pattern')

    def _read_class_token(self) -> Tuple[str, str]:
        ch = self.pat[self.i]
        if ch == '\\':
            if self.i + 1 >= self.n:
                raise LinearRegexError('invalid-pattern')
            nxt = self.pat[self.i + 1]
            self.i += 2
            if nxt in ('d', 'D', 'w', 'W', 's', 'S'):
                return ('sh', nxt)
            esc_map = {'n': '\n', 't': '\t', 'r': '\r', 'f': '\f', 'v': '\v'}
            return ('ch', esc_map.get(nxt, nxt))
        self.i += 1
        return ('ch', ch)


class LinearRegex:
    """Compiled bitmask Thompson NFA regex with strict linear time and step budget."""

    def __init__(self, pattern: str, *, case_sensitive: bool = True, max_len: int = MAX_PATTERN_LEN) -> None:
        self.pattern = pattern
        self.case_sensitive = case_sensitive
        ast = _Parser(pattern, case_sensitive=case_sensitive, max_len=max_len).parse()

        eps: List[List[int]] = []
        bol_edges: List[List[int]] = []
        eol_edges: List[List[int]] = []
        matchers: List[Optional[Callable[[str], bool]]] = []
        targets: List[int] = []

        def new_state() -> int:
            if len(eps) >= MAX_NFA_STATES:
                raise LinearRegexError('unsafe-regex')
            sid = len(eps)
            eps.append([])
            bol_edges.append([])
            eol_edges.append([])
            matchers.append(None)
            targets.append(-1)
            return sid

        def build(node: tuple) -> Tuple[int, int]:
            kind = node[0]
            if kind == 'empty':
                s = new_state()
                return s, s
            if kind == 'bol':
                s, e = new_state(), new_state()
                bol_edges[s].append(e)
                return s, e
            if kind == 'eol':
                s, e = new_state(), new_state()
                eol_edges[s].append(e)
                return s, e
            if kind == 'any':
                s, e = new_state(), new_state()
                matchers[s] = lambda ch: ch != '\n'
                targets[s] = e
                return s, e
            if kind == 'lit':
                lit = node[1]
                s, e = new_state(), new_state()
                matchers[s] = lambda ch, expected=lit: ch == expected
                targets[s] = e
                return s, e
            if kind == 'pred':
                fn = node[1]
                s, e = new_state(), new_state()
                matchers[s] = fn
                targets[s] = e
                return s, e
            if kind == 'seq':
                first_s, cur_e = build(node[1][0])
                for sub in node[1][1:]:
                    sub_s, sub_e = build(sub)
                    eps[cur_e].append(sub_s)
                    cur_e = sub_e
                return first_s, cur_e
            if kind == 'alt':
                s, e = new_state(), new_state()
                for br in node[1]:
                    bs, be = build(br)
                    eps[s].append(bs)
                    eps[be].append(e)
                return s, e
            if kind == 'rep':
                sub, lo, hi = node[1], node[2], node[3]
                cur_s = new_state()
                cur_e = cur_s
                for _ in range(lo):
                    ss, se = build(sub)
                    eps[cur_e].append(ss)
                    cur_e = se
                if hi is None:
                    loop_s = new_state()
                    loop_e = new_state()
                    ss, se = build(sub)
                    eps[cur_e].append(loop_s)
                    eps[loop_s].append(ss)
                    eps[loop_s].append(loop_e)
                    eps[se].append(ss)
                    eps[se].append(loop_e)
                    return cur_s, loop_e
                for _ in range(hi - lo):
                    opt_e = new_state()
                    ss, se = build(sub)
                    eps[cur_e].append(ss)
                    eps[cur_e].append(opt_e)
                    eps[se].append(opt_e)
                    cur_e = opt_e
                return cur_s, cur_e
            raise LinearRegexError('invalid-pattern')

        start, accept = build(ast)
        num_states = len(eps)

        def compute_closure(allow_bol: bool, allow_eol: bool) -> List[int]:
            table: List[int] = [0] * num_states
            for st in range(num_states):
                visited = 1 << st
                stack = [st]
                while stack:
                    u = stack.pop()
                    nxt_list = list(eps[u])
                    if allow_bol:
                        nxt_list.extend(bol_edges[u])
                    if allow_eol:
                        nxt_list.extend(eol_edges[u])
                    for v in nxt_list:
                        bit = 1 << v
                        if not (visited & bit):
                            visited |= bit
                            stack.append(v)
                table[st] = visited
            return table

        self._eps_plain = compute_closure(False, False)
        self._eps_bol = compute_closure(True, False)
        self._eps_eol = compute_closure(False, True)
        self._eps_both = compute_closure(True, True)
        self._start = start
        self._start_plain = self._eps_plain[start]
        self._start_bol = self._eps_bol[start]
        self._accept_bit = 1 << accept
        self._matchers = matchers
        self._target_eps_plain = [self._eps_plain[t] if t >= 0 else 0 for t in targets]
        cmask = 0
        for idx, fn in enumerate(matchers):
            if fn is not None:
                cmask |= 1 << idx
        self._consuming_mask = cmask

    @staticmethod
    def _close(mask: int, table: Sequence[int]) -> int:
        out = 0
        m = mask
        while m:
            lsb = m & -m
            out |= table[lsb.bit_length() - 1]
            m ^= lsb
        return out

    def search(self, line: str, *, budget: Optional[List[int]] = None) -> bool:
        """Return True iff the regex matches anywhere inside `line` with exact `^`/`$` semantics."""
        text = line if self.case_sensitive else line.lower()
        n = len(text)
        if n == 0:
            if budget is not None:
                if budget[0] <= 0:
                    raise RegexBudgetExceeded()
                budget[0] -= 1
            return bool(self._eps_both[self._start] & self._accept_bit)

        cur = self._start_bol
        accept_bit = self._accept_bit
        if cur & accept_bit:
            return True

        start_plain = self._start_plain
        consuming_mask = self._consuming_mask
        matchers = self._matchers
        target_eps = self._target_eps_plain

        for idx, ch in enumerate(text):
            if budget is not None:
                if budget[0] <= 0:
                    raise RegexBudgetExceeded()
                budget[0] -= 1
            if idx > 0:
                cur |= start_plain
                if cur & accept_bit:
                    return True
            nxt = 0
            active = cur & consuming_mask
            while active:
                lsb = active & -active
                st = lsb.bit_length() - 1
                active ^= lsb
                fn = matchers[st]
                if fn is not None and fn(ch):
                    nxt |= target_eps[st]
            cur = nxt
            if cur & accept_bit:
                return True

        cur |= start_plain
        cur = self._close(cur, self._eps_eol)
        return bool(cur & accept_bit)
