# Stable Kernel and Fact Ownership Delta

## Revision-resolution authority

BP00 owns revision package identity, recursive resolution, canonical member
composition, origin provenance, ADR replacement, canonical Digest input, and
the boundary between integrity, record protocol, and package-external trust.
Repository provenance, review, package location, and verifier execution do
not decide any of those facts.

The selected package owns its metadata declaration. A dependency package owns
its own canonical bytes, effective members, effective ADR bindings, record,
and trusted tuple. A historical-authority package owns proof that an otherwise
out-of-base replacement target is a legitimate historical Decision Revision.
Those roles are distinct even where a portable export reuses physical bytes.

`source_revision_id` identifies the revision where final effective member
bytes originate, rather than the immediate base. An unchanged r2 member keeps
r2 as its origin through each recursive successor. A member replacement is
the current revision's origin and is placed only by the declared replacement
map. No filesystem location or copied byte sequence changes origin.

## Record and trust boundary

Canonical integrity recomputes one selected revision's declared Blueprint
Digest and final effective ADR set. The noncanonical verifier checks only that
deterministic relationship from explicit inputs. It neither selects packages,
issues authority, creates records, nor determines lifecycle.

A later revision-scoped AcceptanceRecord binds the exact r5 identity, Digest,
and final complete ordered ADR set. A package-external trusted tuple binds the
record authority, identity, and expected record Digest. The historical r4
record and tuple are consumed only to establish R2-006 target legality. They
cannot bind r5, become a successor trust input, or supply r5 lifecycle
authority.

## Downstream boundary

This delta provides only the packaging interface required for exact Blueprint
selection and consumption. It does not define BP01 execution, Context,
Workspace, recovery, multi-agent behavior, Contract schemas, Application
behavior, Module lifecycle, Gate/Evidence, Kernel freeze, evaluation, or
maturity conclusions. Downstream owners consume a separately selected and
fully verified revision under their own applicable inputs and authorization.
