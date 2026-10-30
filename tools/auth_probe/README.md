# Exact artifacts for bounded authentication-tool diagnostics

[Catalog](artifacts.lock.json) pins Keycloak 26.8.1, Temurin 21.0.13+9 HotSpot
macOS aarch64 JDK and the matching Keycloak third-party report. This is repository
tooling metadata, not an Application lock, platform source-trust record or Gate.
Both exact binary archives and the notice report now pass byte-count/SHA-256
checks. Static archive/legal checks and extraction byte/permission checks pass;
independent execution preflight and both actual version diagnostics pass. Java
reports Temurin 21.0.13+9-LTS and Keycloak reports 26.8.1; both exit 0 with unchanged
payload/modes and empty owned process groups. Independent result-review state is
recorded in the [review](../../plans/contract_foundation/CT188_REVIEW.md).
Selection, license/security limits and actual results belong to the
[admission](../../plans/contract_foundation/AUTH_PROBE_TOOLCHAIN_ADMISSION.md) and
[CT188 plan](../../plans/CT188_AUTH_PROBE_TOOLCHAIN.md).

Only the fixed release URLs, exact byte counts and SHA-256 values are acquisition
inputs. Never resolve latest, install globally, use an existing shared Java/cache,
or run a downloaded installer. Keep complete LICENSE/NOTICE/legal files. The main
Keycloak license does not replace bundled component licenses. Binary archives,
third-party report and expanded runtime remain ignored under the plan's owned
scratch directory; Git carries no binaries or credentials.

Publisher HTTPS/digests and local hash comparison do not claim independently
verified PGP signatures or reproducible builds. Detached signatures are listed
but not verified with a newly introduced crypto tool. The admission is bounded
to the exact diagnostic, not server startup, remote inputs or secret-bearing use.

After actual archive/license checks and independent execution preflight only,
the plan permits one `java -version` and one `/bin/sh kc.sh --version`, with isolated
paths/environment, timeout/output/memory bounds and process/byte checks. There
is no start/start-dev command, realm/client creation, token/introspection call,
provider setup or public listener in this slice. Do not reuse version success
as service admission, source authentication, governance authorization, current
policy or lawful A/B disclosure. Existing Contract tools and all domain locks
remain separate and unchanged.

No SDK is selected. RFC 6749/7662 are references for a future independently
planned Adapter, not protocols exercised by this catalog. Changing any artifact,
platform or lifecycle scope requires another reviewed selection/plan. Recovery
and exit act only on the plan's owned resources after its processes end.
