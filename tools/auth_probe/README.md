# Exact artifacts for bounded authentication-tool diagnostics

## Disposable service-account authentication

[CT198](../../plans/CT198_SERVICE_ACCOUNT_AUTHENTICATION.md) independently plans one
private native UUID configuration with a disposable imported realm/client. The
[experiment](../../plans/contract_foundation/SERVICE_ACCOUNT_AUTHENTICATION.md)
covers client credentials, protected introspection and invalid/expired tokens.
Run service_account_probe.py only after exact independent execution preflight,
with the original cache and a new direct child of its CT198 owned scratch root.
No administrator credentials, management API, SDK or platform identity is used.
The lifecycle supervisor's optional ready callback has a separate 30-second
budget and checks listener ownership around each bounded request. Existing
lifecycle-only calls retain their original behavior. Offline tests use synthetic
payloads and never start Keycloak.

The original single invocation failed at an overly strict token-endpoint error
mapping and remains failed. The separately planned
[recovery](../../plans/CT198_SERVICE_ACCOUNT_RECOVERY.md) uses the original version's
token `unauthorized_client` and introspection `invalid_client` mappings. Its one
invocation passed all seven scenarios, including independently preselected
subject/audience binding and natural token expiry, with normal TERM and verified
resource/integrity cleanup. Current and clean-source tests pass; both independent
actual-result reviews found no findings. Secret scanning is an in-memory runtime
assertion, not a post-hoc repeat using retained credentials. Both native allowances
are consumed. Do not rerun these roots or infer lawful platform identity,
governance/currentness, TLS, revocation/rotation or C3 completion.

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

## Local provider lifecycle

`provider_lifecycle.py` is a separate repository-only probe governed by the
[CT189 plan](../../plans/CT189_PROVIDER_LIFECYCLE.md) and
[lifecycle admission](../../plans/contract_foundation/PROVIDER_LIFECYCLE.md).
The artifact catalog provides exact bytes only; the old version diagnostic does
not authorize server use. Independently review the current bounded service scope
before executing the probe.

The probe takes `--cache` (all three exact catalog artifacts) and `--work-root`
(a new directory within the CT192 owned checks directory). It expands a fresh private instance,
starts one loopback `start-dev` with an in-memory DB and local cache, reads a fixed
public discovery path, then stops and verifies its process group and port. It
neither logs in nor provisions operator credentials, requests tokens or performs
introspection. Vendor-created master/clients/in-memory keys are test internals,
not Veronica identities, permissions or governed sources.

Host ps/lsof and curl enforce the observable ownership and bounded request
checks. These are finite observations, not OS network or multiuser isolation.
Readiness alone is insufficient: cleanup, original inputs and JDK integrity must
also pass. Logs/instance data stay in the owned ignored directory for inspection;
never output credentials or treat this probe as production/service admission.
The standalone unittest file exercises controller/OS cases without Keycloak.

## Prelaunch expectation and listener provenance

[CT190](../../plans/CT190_LISTENER_PROVENANCE.md) adds `expected.json` inside the
private instance directory before the port check or Popen. Exclusive creation
with mode 0600, flush/fsync and successful close are required before launch;
invalid ports, record conflicts (including symlinks) or write failures do not
launch anything. Port competition also leaves the prelaunch intention. This is
a diagnostic record, not a launched-process assertion, authentication or a
power-loss atomicity guarantee; a partial file after failed writing stays put
and prevents reuse of that instance.

The record contains the preselected port, fixed loopback origin/discovery and
expected issuer/token URLs, the unchanged single-listener allowlist, and SHA-256
of the exact argv tuple passed to Popen (JSON array, ensure_ascii=true, compact
separators, UTF-8). It does not copy argv or environment text. The same expectation
appears in returned results, including rejection and unknown cleanup markers.
The digest is not secret protection or authority; do not pass credentials.

The [static provenance](../../plans/contract_foundation/PROVIDER_LISTENER_PROVENANCE.md)
separates bundled references and versioned source conditions from runtime cause.
Old native attempts lack independently saved preselected ports and stay unchanged.
CT189 remains blocked; CT190 does not run Keycloak/JVM/JAR or authorize a restart.

## Same-attempt listener observations

[CT191](../../plans/CT191_LISTENER_OBSERVATION.md) retains lsof process/file sets as
`{pid, pgid, fd, address}` rows for both owned listeners and the selected port's
visible owners. Malformed/missing associations, warnings, unexpected exits or
exit/output conflicts fail; a failed observation is never rewritten as an empty
set. Repeated PID process sets are rejected. No listener rows are deduplicated or
exempted from the original strict rule. Empty ps membership explicitly records
`listeners_skipped=empty-members`; the derived empty rows have no lsof query window.

Each result sample carries its startup/readiness phase, ps members and owned rows
before validation. Global port rows and the members used to validate them are
also saved before rejection, including empty or disallowed owned rows. Relative
monotonic query windows distinguish
observation order; absent fields mean not obtained. Discovery success still needs
the recorded post-read listener and port-owner checks. Current group membership
and unique exact address are checked each time; PID/FD continuity is not promised.

See the [recovery preflight](../../plans/contract_foundation/PROVIDER_RECOVERY_PREFLIGHT.md)
for field/time meanings and JFR/attach/DTrace limits. These samples do not prove a
Java bind/listen creation stack or authorize another native run. The controller
tests exercise the changed observation paths without JVM/JAR/Keycloak.

## One bounded correlation diagnostic

[CT192](../../plans/CT192_BOUNDED_CORRELATION_DIAGNOSTIC.md) independently authorizes
one new private instance after exact preflight review. The owned root now belongs
only to CT192; old slice roots are rejected. This is a same-attempt association
diagnostic using the unchanged command, limits, listener rules and cleanup.
It does not reauthorize old attempts or promise a Java creation stack. Do not
restart to fill missing evidence after the single invocation, regardless of outcome.

The [diagnostic record](../../plans/contract_foundation/PROVIDER_CORRELATION_DIAGNOSTIC.md)
will distinguish actual association evidence from readiness and normal shutdown;
safe rejection can complete the narrow diagnostic only if its observations and
resource/integrity checks are complete. Partial observations or unknown cleanup
remain blocked. No credentials, real data, token request or target tracing is added.

The single CT192 invocation is now consumed. It recorded preselected P=55206 and
owned 127.0.0.1:55240 with no visible selected-port owner, then rejected before GET.
Cleanup needed KILL; the group/ports and original bytes were verified afterward.
Only the finite association diagnostic is accepted. Provider readiness and normal
shutdown remain unproven; do not launch again under the consumed CT192 scope.

## Isolated Narayana process-id fixture

[CT193](../../plans/CT193_NARAYANA_PROCESS_ID.md) independently bounds javac/java
use for [ProcessIdFixture](ProcessIdFixture.java), with exactly two original
[locked JARs](narayana.lock.json). The [mechanism record](../../plans/contract_foundation/NARAYANA_PROCESS_ID.md)
separates native component behavior from the still-unknown CT192 listener cause.
Run `narayana_probe.py` only after its exact execution preflight is independently
reviewed, with all three original cached artifacts and a new CT193 private root.
It compiles without annotation processors, then runs default/uuid once each;
default failure stops the sequence. It never launches Keycloak, makes HTTP calls,
or admits a production process-id policy. UUID folding increases collision risk.

The new offline unittest file mocks all launches. Existing lifecycle helpers are
reused unchanged. Component success cannot authorize another provider invocation
under the consumed CT192 scope or establish identities, governance or currentness.

The reviewed CT193 component invocation is consumed: compilation succeeded;
default selected the original SocketProcessId, with id 52538 matching its sole
owned loopback listener in both samples. UUID selected the original built-in
implementation and had no TCP listener in both samples. Both stopped with TERM
and exit 143, without KILL; groups, the default port and original bytes were
verified. An earlier archive-preparation failure started no javac/JVM and remains
preserved separately. Do not rerun or widen this consumed scope. These results
establish the isolated component mechanism; Keycloak configuration propagation,
the old FD's creator and provider readiness remain unproven.

## Original startup property bridge

[CT194](../../plans/CT194_STARTUP_PROPERTY_BRIDGE.md) pins the original kc.sh in
[startup.lock.json](startup.lock.json) and records the original packed Quarkus
[initialization path](../../plans/contract_foundation/STARTUP_PROPERTY_BRIDGE.md).
The first-party argv_java.sh records NUL-separated arguments and returns 0/10;
it never loads a JVM. The new unittest file observes the original shell's option
position/order, quoting and status-10 relaunch using only this fixed private stub.
All process ownership and cleanup use the existing managed helpers.

Ordinary discovery runs only the offline guards; the three shell cases require
the reviewed CT194 invocation marker and a new private root. Do not execute them
before exact independent preflight. Neither recorded argv nor packed task order
proves actual JVM property consumption, successful reflective factory replacement
or first bean initialization. The real provider remains blocked.

The CT194 single suite is now consumed: all five tests passed without skips,
with three original shell cases and four fake-Java calls. Captured arguments
confirm option order/position, quoting and status-10 parameter preservation;
all three shells exited 0 and their groups were verified empty. Original inputs
and prior observations remain unchanged. Do not rerun this consumed scope.
Actual JVM values, reflective installation and first bean reads still need an
independently planned observation.

Offline Narayana tests own an isolated temporary RUNS root; ordinary startup
guards use first-party bytes and directories. They require neither the ignored
distribution cache nor a previous native run. Only explicitly opted-in shell
observations load the original ZIP. Fresh-source validation is recorded in the
[offline repair](../../plans/PR11_OFFLINE_TEST_REPAIR.md).

## Original runtime property installation

[CT195](../../plans/CT195_RUNTIME_PROPERTIES.md) adds a separate original-Recorder
[component observation](../../plans/contract_foundation/RUNTIME_PROPERTIES_OBSERVATION.md).
The six original JARs are pinned in runtime_properties.lock.json; the Jakarta API
is a conservative verifier provision, without claiming a proven minimum closure.
RuntimePropertiesFixture calls the actual setDefaultProperties method and reads
the original delegate/bean/Utility caches. Cold and late cases have independent
JVMs; neither starts Keycloak or creates transactions. UUID remains a probe,
with its existing collision limitation.

The first five-JAR attempt compiled but failed class loading before ready, with
ConfigurationProblem absent; late was not started. Its private root is retained.
The revised six-JAR lock explicitly adds the unique original development-mode-spi
owner. Only one newly reviewed recovery invocation in a new root is permitted;
missing types never trigger automatic classpath expansion or native retries.
That recovery passed compilation and both cases: cold used UUID on the first
bean read; late replaced the factory with Socket configuration while retaining
the original UUID bean/handle objects. Each case had two empty TCP samples,
TERM/143 without KILL, empty owned groups and unchanged original inputs/JDK.
Both independent actual-result reviews found no findings. The failed first
attempt remains a failure; these results do not establish an application's
initialization order. This slice permits no further native invocations.

Run runtime_properties_probe.py only after exact independent execution preflight,
with the original three-artifact cache and a new CT195 private root. Compilation
is processor-free; each case runs once, and cold failure stops the sequence.
The dedicated offline tests need no original cache or prior native directory.
Controlled component results cannot establish the real application's first read,
successful provider lifecycle or source authentication/governance.

## Application first PID consumption

[CT196](../../plans/CT196_FIRST_USE_OBSERVATION.md) uses the original Narayana
Process SPI with FirstUseProcess, a temporary subclass of the original UUID
implementation. It records at most 32 frames and 16 KiB on its first getpid call;
the original superclass supplies the value. This is the first use of the selected
diagnostic implementation, not the earliest bean read or an uninstrumented trace.

first_use_probe.py first compiles and checks FirstUseFixture with the original
Recorder/consumer. Only a passing component with verified cleanup admits one
private original kc.sh start-dev invocation. A single-class diagnostic JAR goes
in the private providers directory; the original launcher handles rebuilding.
The original strict listener/GET supervisor is reused without modifications.
The record PID must match the same-run readiness listener. Missing classes,
ambiguous records or listeners fail; there is no automatic retry.

The 13 offline tests use mocks and no original cache. Native compilation,
component and application execution require exact independent preflight first.
No login, token acquisition or domain identity/governance follows from this probe.

The admitted single invocation has completed: compilation and the component
passed, followed by one original Keycloak instance. Its unique first-use record
belongs to the same readiness listener JVM; the bounded trace includes recovery
service initialization through Uid and Utility.getpid, with truncation explicit.
Strict IPv4 listener/discovery, TERM/143 without KILL, owned group/port cleanup and
original input/JDK integrity checks passed. Both independent actual-result reviews
found no findings. This slice has no remaining native invocation allowance.

## Native UUID configuration without repository diagnostic classes

[CT197](../../plans/CT197_NATIVE_UUID_CONFIGURATION.md) uses native_uuid_probe.py
to configure the original UuidProcessId in a fresh original distribution. It adds
no Java class/JAR, agent or diagnostic directory property. Full prelaunch contents
must match the original ZIP; providers and diagnostic namespace boundaries are
checked again after verified cleanup. No runtime bean-value or first-read claim
follows from the configured property or successful discovery alone.

provider_lifecycle.native_launch now supplies the common original argv/environment
for the default CLI, first-use diagnostic and this probe. Existing launch shapes
and supervisor/GET/cleanup behavior are preserved. New and affected offline tests
pass in current and clean source trees; the 45 controller tests also pass, with
two short-deadline cases made independent of OS observer latency.

One original kc.sh invocation is permitted only after exact independent preflight.
The strict IPv4 listener, public discovery and normal TERM requirements remain.
No login, token or governance operations are part of this verification.

The single admitted call passed: 505 original files/14 directories before launch,
providers containing only the original README, no repository diagnostic classes
before or after, strict selected IPv4 listener and public discovery, then normal
TERM/143 without KILL. Owned group/port cleanup and original inputs/JDK integrity
passed. Both independent actual-result reviews found no findings. The instance
is stopped and this slice permits no further native calls. Actual bean identity,
value or first read were not collected by this configuration test.
