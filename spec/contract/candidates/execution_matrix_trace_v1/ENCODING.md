# CT75 private trace encoding

`veronica-ct75-execution-matrix-trace-v1` records exact file/line spans and SHA-256,
source-unit text, schema pointers, source-bound native symbols/test methods and
fixture trace/step references. It does not issue a domain identity or Decision.
Closed expected links are reconstructed from exact pinned sources and compared
with strict built-in types; bool/int equivalence cannot manufacture coverage.
All declared operations close in both directions against the original schema.

The complete trace is <=1MiB. Reads reject symlink components and byte drift.
Before JSON parsing, lexical container depth is <=64 and integers are bounded
before int conversion; duplicate keys, invalid UTF-8/JSON and noninteger numbers
reject. Object validation is iterative, <=100000 nodes/depth64 and <=1MiB total
key/value characters. It never serializes a caller-supplied aggregate to check
its size; exact typed comparison does not allocate an expanded encoding.

Every row has only `matrix-routing-and-common-application-only` evidence; schema
links are `shape-only`. The selected source inventory retains headings, table
headers and narrative units as inventory, not atomic obligations proven. Whole-row
predicate completeness and full Contract are false. Source presence, matching
names, line coverage or a passed native test never creates current owner facts.

The scoped loader binds exactly one original native module and fixture namespace,
then restores import aliases/path. Results and source graphs are detached.
The Machine retains original A/B/C, expected-current, idempotency and false-grant
behavior. Original sources and services are not rewritten or upgraded.
