# T7 dependency assessment

Current scope: static acquisition/inspection of the official minimal OTLP Collector 0.162.0 for
darwin/arm64. No Collector execution or T7 disposition is approved by this assessment alone.

## Comparison and boundary

The official native `otelcol-otlp` artifact is now available and avoids a container/VM dependency.
The full core/contrib distributions add unnecessary components. A source build adds a Go toolchain,
module acquisition and build provenance; the official container adds unresolved T6 qualification.
The in-memory reference remains mandatory comparison evidence, not a replacement for a real Collector.
Prefer the minimal native artifact for this bounded experiment, not as a formal technology selection.

The versioned distribution manifest contains OTLP receiver, OTLP/gRPC and OTLP/HTTP exporters,
environment/file configuration providers, and grpcnotrace build tag. A later exact runtime candidate
will enable only loopback OTLP/HTTP receive/export, explicit local configuration, disabled internal
telemetry, no discovery or remote endpoints, no credentials, synthetic data, and a deny-default host
sandbox. Normalization, authorization, sampling/redaction and no-export occur before the exporter;
Collector data must not become execution or usage authority.

## Source, integrity and supply chain

The official GitHub release API, checksum asset and Sigstore bundle message digest all identify
`otelcol-otlp_0.162.0_darwin_arm64.tar.gz`, 11,382,048 bytes, SHA-256
`71075a935b43ea57b7f952609d60e09976faeb75c88b4057470769381f6aa852`.
Raw sources and hashes are in RESEARCH_SOURCES.json and metadata/SOURCES.json. The bundle is retained
but no cryptographic certificate/transparency-log verification is claimed. These are correlated
publisher sources, not independent attestations. Acquisition trusts HTTPS to the official release
origin/CDN plus exact bytes, and rejects redirects outside that allowlist. No target code executes
during acquisition. Manual extraction rejects links/devices/path traversal/duplicates and has
member/expanded-byte caps. Preserve archive and extracted hashes for later exact runtime review.

## License

Publisher license is Apache-2.0. The supplied SPDX SBOM has 170 entries: 169 Go modules/runtime plus
the archive. Named licenses are Apache-2.0, MIT, ISC, BSD-3-Clause, MPL-2.0 and combinations. All six
LicenseRef source texts were fetched from their exact versions and match the SBOM's hashes: four
NOTICE files, an Apache-2.0 test file and a Gonum test-suite license offering W3C/BSD alternatives.
Those test-source notices do not create an unknown runtime license. Three NOASSERTION entries are
the distribution itself (publisher Apache-2.0), Go stdlib (locked Go 1.26.8 BSD license), and the
archive aggregate. No code modifications or redistribution are planned; keep LICENSE and notices
with local evidence and reassess obligations before distribution. This is a dependency engineering
assessment, not a project-wide legal approval.

## Security and exposure

metadata/osv-query.json and osv-result.json contain exact-version queries for all 169 Go entries.
There is one module-level match: GO-2026-5932 in golang.org/x/crypto v0.57.0, concerning the unmaintained
OpenPGP packages. The official advisory is preserved. The selected component manifest and planned
OTLP/HTTP JSON fixture/configuration paths do not use OpenPGP; there is no OpenPGP input, plugin or
key-loading action. This is a bounded exposure assessment, not proof the dependency is universally
safe or a symbol-level reachability analysis. Do not enable unrelated components or protocols.

The official Collector advisory feed lists the older decompression-bomb issue fixed in confighttp
0.102.0/configgrpc 0.102.1; the supplied SBOM uses later exact versions. A clean remaining OSV query
is only a dated public-advisory check. Runtime must independently cap request/response/output and
resources, deny external network/user files/unlisted execution, and retain unknown on failure.

## Protocol, upgrade and exit

OTLP protocol specification is pinned independently to opentelemetry-proto v1.10.0, including JSON
trace/span hexadecimal identities and integer enum encoding. It is a comparison protocol, not a
Veronica contract. No language SDK is acquired. Collector implementation is 0.162.0; a later adapter
must document its exact harness-only payload mapping separately. Newer protocol releases do not
silently change that mapping.

Upgrade requires new artifact/source/security locks and regression of the same T7 observations.
Exit is termination of owned Collector processes and removal of the exclusive acquisition directory;
there is no global installation, service or package-manager state. Acquired bytes remain inert until
a separate exact runtime candidate and its necessary independent review are complete.
