# CT04 review and validation

## Current state

Security and semantic exact-candidate reviews found one Major each, two distinct
findings in total. Both corrections are implemented; exact-candidate re-review is
pending, so the slice is not accepted. Commit identity stays in task context.

## Review corrections

- CT04-SEC-R1-M1: all five Digest fields now enforce exactly 71 characters in addition
  to the lowercase hexadecimal pattern. Ref/message/receipt/Recording/Event suffix,
  short and noncanonical-token tests plus end-to-end poisoned Snapshot all reject.
- CT04-SEM-R1-M1: cross-context Audit binds obligation_transaction to the action
  transaction. Its later append, when present, requires a distinct transaction;
  the local branch requires a null obligation transaction. Split obligation and
  cross append in the action transaction reject. The plan was clarified before
  correction; source meaning, dependencies and write scope are unchanged.

## Validation

- Complete member-01 projection preserves 41 table rows, all columns and order,
  and all six writer exclusions. Strict selected accepted r26 and helper/tool pins
  are checked before supported runs; no protected upstream/tool file is changed.
- Current and no-Git isolated runs pass 56 fixtures and 34 tests. Coverage includes every
  source row/column, object-key-order independence, detached registries, each exact
  reference field, owner separation, transaction split, message/payload/result
  conflicts, expected Audit obligations, Recording/Event cuts/metadata/gaps, all
  known-but-wrong source keys, strict schemas/JSON and non-grant outputs.
- CT01 78/32, CT02 57/33 and CT03 55/28 regressions pass in both current and no-Git
  locations, using the separately admitted tool tree/cache. No Git database or
  historical source package is consumed. Owned export/test scratch is removed.
- Exact 13-path scope, UTF-8/LF/final LF, whitespace, local links, Python syntax and
  git diff --check pass. Consumed architecture, prior candidates and tool files
  are unchanged. Independent exact-candidate re-reviews remain before closeout.

## Deviation

No-Git tests initially lacked scratch-parent initialization; corrected and rerun
successfully without changing scope or inputs. Review then tightened Digest syntax
and encoded missing cross-context Audit atomic members. Concrete grouping covers three source
contexts; other refined domain writers/protocols remain source-preserved obligations
with owning runtime/domain dispositions in the candidate README.

## Remaining risk

Static synthetic labels do not prove real source authority, currentness, producer
trust, transaction durability, physical completeness or cleanup. Full domain schemas,
current decisions, runtime fault convergence, retention/deletion and event replay
remain with F01-F08; Gate/Contract issuance and Application are not established.
Trusted host/source and exclusive filesystem ownership remain preconditions. No
installation, network, feasibility invocation, push or external publication occurs.
