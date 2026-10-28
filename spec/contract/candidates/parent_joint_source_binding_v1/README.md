# Finite joint Context and Workspace source binding

This unissued candidate implements the [CT96 plan](../../../../plans/CT96_PARENT_JOINT_SOURCE_BINDING.md).
It composes one actual issued CT94 Context/History, one CT07 Workspace fork/read
and one original CT83/CT58/CT06 parent continuation. It does not instantiate the
two single-source parent wrappers or attach evidence to an old continuation.

Both native source decisions precede a single original parent application. A new
private source_cuts proof binds both complete witnesses and exact input locks to
the same request, predecessor, original result witness/cut and successor inputs.
Current BP03 authorization and original A/B/C/CAS remain independent. Historical
resolution reconstructs the full original inputs and ordered journal; it grants
no current observation, execution, source use, dispatch or client permission.

See [ENCODING](ENCODING.md), [runtime](validate_joint_binding.py) and
[tests](tests/test_joint_binding.py). Run the verified launcher with host Python
`-I -S -B`, mode `tests` or `smoke` and existing `--tool-root` when needed. It
checks exact native pins, admitted tool versions and accepted r27 before/after;
no install, network operation or original source modification is required.

Opaque physical-attempt assignment and effects/Lease/Provider/checkpoint/plan/step
sources remain unknown. Original CT08/61 bundle namespaces and full Run/client
observation are not supplied. This serial protected in-memory composition is
neither formal Contract issuance nor a platform Gate/Application/production claim.
