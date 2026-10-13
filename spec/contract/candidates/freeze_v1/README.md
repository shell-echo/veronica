# CT53 Kernel subject and freeze candidate

Finite F11.1 implementation under accepted r27 member12 and ADR-BP05-003-R1.
The [plan](../../../../plans/CT53_KERNEL_SUBJECT_AND_FREEZE.md) owns scope and
current verification status. This is an unissued candidate, not a real freeze.

`validate_freeze.Model` owns one protected BP05 Kernel Freeze Authority stream
for an exact scope/purpose. Its Kernel content is the immutable, lifecycle-neutral
CT49 subject. `gate_projection` consumes an actual CT52 `GateAdapter` for
KernelFreezeGate; CT51 resolves the physical subject package and all eight exact
predecessors, while CT52 verifies each live evidence closure. The model rechecks
the actual adapter at issue, replacement, inspection and consumption. A detached
passed result, historical receipt, repository check or arbitrary adapter cannot
create a positive freeze decision.

The separate decision binds the exact Kernel, ordered predecessor results through
the full KernelFreezeGate result, policy/support/authority assessment, actor,
scope/purpose, reason, payload Digest, expected head, previous decision and expiry.
An authorized complete current positive proposal yields `frozen`; a conclusive
negative yields `rejected`; unknown or incomplete inputs dominate and yield
`unresolved`. Authorization denial changes no decision or proposal source cut.
The policy projection is an original protected assessment of the exact policy,
authority, support/upgrade/retirement and explicit conditions. This candidate
does not implement those source-owner services or mint their authority.

r27 explicitly selects zero public targets. CT49 and this model reject nonempty
target proposals. All eight prerequisites, including ExtensionFreezeGate, remain
mandatory and every decision/publication/consumption contains exactly zero public
activation bindings. Positive nonempty public activation requires new BP02-owned
accepted inputs and a subsequent Contract revision; there is no latent permissive
branch for it here. A Gate pass alone never issues KernelFreezeDecision.

Changes stage a decision, current disposition and untransported publication intent
together. Revocation or observed positive-decision invalidation retains immutable
history and emits a narrowing/reconciliation intent. Known invalidation is sticky;
historical replay does not restore it. A previously frozen exact baseline cannot
be frozen again in the same stream. Re-freeze needs a new baseline and decision
chain. BP04 owns actual transport and BP02 owns governed application; neither is
implemented by the serial oracle.

Protected source cuts attest exact current issuer-owned identities, with per-slot
serial/revision high-water checks and no reference rebinding. Policy/source/key
and BP03 authorization services, complete current snapshots and cross-process
uniqueness remain protected premises. Failed live proof reads fail closed before
mutation; their negative knowledge is not persisted automatically. A later call
must still supply genuinely current source services, never resurrect old cuts.
The owner can record unavailability by inspecting with `gate: null`, which
invalidates a formerly positive decision. This is not physical cancellation,
cleanup, distributed durability, live operational authorization or production
approval. All inherited maturity/permission flags remain false.

Use the admitted Darwin arm64 environment; no dependency installation is required:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/freeze_v1/run.py tests
/usr/bin/python3 -I -S -B spec/contract/candidates/freeze_v1/run.py fixtures
```

Both modes execute the same named assertion scenarios. `tests/kernel_chain.py`
builds actual local CT49 packages and nine CT51/CT52 Gate/evidence frames using
byte-pinned upstream fixture helpers, synthetic keys and protected source adapters.
Its tick is deliberately fixed: future ticks require new upstream owner cuts,
not retimestamped historical proofs. No production service or feasibility
invocation runs. F11.2/F11.3, full Contract and Application remain separate work.
