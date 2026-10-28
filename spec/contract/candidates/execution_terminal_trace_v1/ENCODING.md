# CT76 finite encoding and admission boundary

`trace.json` uses `veronica-ct76-terminal-predicate-trace-v1`. It inventories the
same81 exact source units as CT75 but assigns no inherited full-coverage labels.
Each unit contains a source span/text/Digest and reverse selected-predicate links.
Each of22 predicates has a unique id, bounded model claim, exact raw fragment and
offset/Digest within that unit, original schema pointer links, native consumer
source spans and one concrete method/case id. Source fragments preserve actual
bytes; whitespace folding only locates an exact unique fragment, not new meaning.

Schema pointers are explicitly shape-only. Native symbols bind exact original
AST spans; selected operation branches stop at their own body, excluding following
elif branches. New test methods bind exact source spans/Digests. Every native
method must contain exactly one literal completion-record call with matching id
and method name. Forward/reverse closure is checked against the finite explicit
selection; mutation cannot invent or move coverage. Runtime group records are
checked only after all selected tests succeed, and cannot substitute for assertions
or establish that a protected producer is true.

Before parsing, the file read is limited to1MiB with no symlink component. A lexical
depth guard precedes JSON allocation; duplicate keys, floats, non-finite constants,
unsafe/overlong integers, malformed JSON and invalid UTF-8 reject. Iterative
post-parse type/width/depth/node/key-and-string guards and strict typed comparison
reuse the exact CT75 utilities. No aggregate serialization is used as a size guard.
Executable input bytes and the entire accepted r27 package are independently
verified by the original admitted tool boundary. Source/path checks assume one
local writer; they are not an OS sandbox or independent binary attestation.

The launcher supports current/no-Git source roots and an explicit external admitted
tool root. It installs nothing and never changes a dependency lock. Source checks
run before and after; native children use reviewed `-I -S -B` launches with a cleared
environment. Temporary native import aliases/path changes are restored. Returned
graphs/snapshots are detached; no cached trace verdict grants an operation.
