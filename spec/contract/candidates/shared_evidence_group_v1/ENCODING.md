# CT73 private group-context encoding

Original native record encodings and size limits remain. The explicit ct73 profiles
select companion exact types and runtime file hashes, including group.py; original
CT71 input bytes are pinned. The bounded group descriptor commits two sorted typed
subjects, two unique native Gate config digests, exact dependency rows, exact frame
subject/config/result/definition/manifest/bundle identities and common context.
This descriptor is private proof data, not a new BP02/BP05 domain record or receipt.

The admission proof retains all native facts plus the group descriptor and complete
original owner journal digest sequences. Its digest/length binding uses the existing
32 MiB/200000-node/depth96 aggregate envelope; native segment limits and reserved
closure space are unchanged. The set requires identical descriptors whose subject
closure equals the actual two Module proofs. Group membership/current owners cannot
be substituted by a caller-selected subset, cloned policy or historical receipt.

Only companion admission capacity accounting uses `bounds.budget_state`: null,
bool, integer and string retain native JSON types; each list/tuple/dictionary is
tagged, string dictionary keys remain exact and other keys are encoded with their
types. Every repeated proof, owner field and log entry remains represented. This
changes the private capacity representation compared with scalar-wrapped `state`.
Private integrity replays the complete owner and uses original CT45 `f.same` for
type-strict full-state equality after complete type/resource validation; race
comparison retains a deep copy of the complete original view. Detached native
subtrees use the closure ceiling; the containing owner enforces its applicable
ordinary/closed mode. No field or repeated entry is omitted. Legacy `state()` is
diagnostic only; native fact/proof digest and length codecs remain unchanged.
The projected count is never smaller than the complete logical view's count.
Ordinary 180000 nodes/30 MiB and reserved closure 200000 nodes/32 MiB stay fixed;
unsupported values, cycles and excessive depth are rejected. The raw view, old
integrity form and new capacity form are measured in the actual successor test.
