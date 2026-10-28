# CT01 validation toolchain admission

## Decision and scope

Accepted for the bounded use below after independent 0/0/0 correction review. Research date: 2026-10-03.
This record admits only a repository-local, offline CT01 artifact validator on
macOS arm64. It is not an Application dependency lock or platform security approval.
All nine artifacts have now been downloaded and matched the exact byte counts and
SHA-256 values below. Tar/ZIP static checks, full wheel RECORD checks, offline
installation and exact eight-package environment verification passed. No platform
runtime was started.

Use CPython 3.13.16 with jsonschema 4.26.0, cbor2 6.1.5 and rfc8785 0.1.4.
CPython's supported 3.13 line has compatible prebuilt wheels and the current security
fixes; the host 3.9.6 is unsuitable. The alternative Node/Ajv 2020 + canonicalize +
CBOR stack implements the same standards but introduces a second tool ecosystem
without a demonstrated requirement. A custom generic validator or serializer is
unjustified. The Python selection keeps strict domain adapters separate from mature
standards implementations. rfc8785 is small and marked Beta upstream; admit only
with independent RFC vectors, never by trusting self-generated expected bytes.
[Ajv](https://ajv.js.org/json-schema.html),
[canonicalize](https://github.com/erdtman/canonicalize),
[rfc8785](https://github.com/trailofbits/rfc8785.py/tree/v0.1.4).

Use PyPA installer 1.0.1 for wheel-only offline installation, not an online dependency
resolver. It declares no runtime dependencies and its source tree has no vendored
package directory. An isolated runpy bootstrap inserts only the hash-verified wheel into sys.path;
create the venv with --without-pip. No build hooks, sdists, pip, setuptools, extras,
Rust compiler or system/global installation are authorized. Whole wheels, including
native code, are the admitted unit; this does not claim a reproducible source build.
[installer CLI](https://installer.pypa.io/en/stable/cli/installer/).

## Exact artifacts

The JSON block is the acquisition table, not a platform manifest or Gate artifact.
One runtime and eight wheels are the entire acquired closure. The metadata URLs and
source revisions below are provenance; runtime checks consume hashes, not mutable
latest indexes. File size must also match. No implicit platform fallback is allowed.

```json
{
  "runtime": {
    "name": "CPython",
    "version": "3.13.16",
    "distribution": "python-build-standalone 20261001",
    "platform": "aarch64-apple-darwin; cp313, traditional GIL",
    "filename": "cpython-3.13.16+20261001-aarch64-apple-darwin-install_only.tar.gz",
    "url": "https://github.com/astral-sh/python-build-standalone/releases/download/20261001/cpython-3.13.16%2B20261001-aarch64-apple-darwin-install_only.tar.gz",
    "sha256": "ca8aa2715d2c89a213b6fbf85f76ae0be7e8e8796f9c61f770d8154caf53bcec",
    "size": 25374794,
    "source": "https://github.com/astral-sh/python-build-standalone/tree/63249f9a31f23542d5a58754aed0b93cc432e761"
  },
  "wheels": [
    {
      "name": "jsonschema",
      "version": "4.26.0",
      "filename": "jsonschema-4.26.0-py3-none-any.whl",
      "url": "https://files.pythonhosted.org/packages/69/90/f63fb5873511e014207a475e2bb4e8b2e570d655b00ac19a9a0ca0a385ee/jsonschema-4.26.0-py3-none-any.whl",
      "sha256": "d489f15263b8d200f8387e64b4c3a75f06629559fb73deb8fdfb525f2dab50ce",
      "size": 90630,
      "requires_python": ">=3.10",
      "requires_dist": [
        "attrs>=22.2.0",
        "jsonschema-specifications>=2023.03.6",
        "referencing>=0.28.4",
        "rpds-py>=0.25.0",
        "fqdn; extra == \"format\"",
        "idna; extra == \"format\"",
        "isoduration; extra == \"format\"",
        "jsonpointer>1.13; extra == \"format\"",
        "rfc3339-validator; extra == \"format\"",
        "rfc3987; extra == \"format\"",
        "uri-template; extra == \"format\"",
        "webcolors>=1.11; extra == \"format\"",
        "fqdn; extra == \"format-nongpl\"",
        "idna; extra == \"format-nongpl\"",
        "isoduration; extra == \"format-nongpl\"",
        "jsonpointer>1.13; extra == \"format-nongpl\"",
        "rfc3339-validator; extra == \"format-nongpl\"",
        "rfc3986-validator>0.1.0; extra == \"format-nongpl\"",
        "rfc3987-syntax>=1.1.0; extra == \"format-nongpl\"",
        "uri-template; extra == \"format-nongpl\"",
        "webcolors>=24.6.0; extra == \"format-nongpl\""
      ],
      "license": "MIT",
      "source": "https://github.com/python-jsonschema/jsonschema/tree/a7277432b0f7bcd0551f6e589d30457017125df4",
      "metadata": "https://pypi.org/pypi/jsonschema/4.26.0/json",
      "wheel_requires_dist": [
        "attrs>=22.2.0",
        "jsonschema-specifications>=2023.03.6",
        "referencing>=0.28.4",
        "rpds-py>=0.25.0",
        "fqdn; extra == 'format'",
        "idna; extra == 'format'",
        "isoduration; extra == 'format'",
        "jsonpointer>1.13; extra == 'format'",
        "rfc3339-validator; extra == 'format'",
        "rfc3987; extra == 'format'",
        "uri-template; extra == 'format'",
        "webcolors>=1.11; extra == 'format'",
        "fqdn; extra == 'format-nongpl'",
        "idna; extra == 'format-nongpl'",
        "isoduration; extra == 'format-nongpl'",
        "jsonpointer>1.13; extra == 'format-nongpl'",
        "rfc3339-validator; extra == 'format-nongpl'",
        "rfc3986-validator>0.1.0; extra == 'format-nongpl'",
        "rfc3987-syntax>=1.1.0; extra == 'format-nongpl'",
        "uri-template; extra == 'format-nongpl'",
        "webcolors>=24.6.0; extra == 'format-nongpl'"
      ]
    },
    {
      "name": "cbor2",
      "version": "6.1.5",
      "filename": "cbor2-6.1.5-cp313-cp313-macosx_11_0_arm64.whl",
      "url": "https://files.pythonhosted.org/packages/f9/db/a40752361f48c5b369f7e39ad80d8c67dfebe021f06042fadb5425592084/cbor2-6.1.5-cp313-cp313-macosx_11_0_arm64.whl",
      "sha256": "f850860e43d47312cb962bfdfe1cd879b180a04d0e7352f80e426b3852be8b79",
      "size": 406941,
      "requires_python": ">=3.10",
      "requires_dist": [],
      "license": "MIT",
      "source": "https://github.com/agronholm/cbor2/tree/cf5b8c5cc96609f423a9ef07bde2da0f284c9169",
      "metadata": "https://pypi.org/pypi/cbor2/6.1.5/json"
    },
    {
      "name": "rfc8785",
      "version": "0.1.4",
      "filename": "rfc8785-0.1.4-py3-none-any.whl",
      "url": "https://files.pythonhosted.org/packages/4d/78/119878110660b2ad709888c8a1614fce7e2fab39080ab960656dc8605bf6/rfc8785-0.1.4-py3-none-any.whl",
      "sha256": "520d690b448ecf0703691c76e1a34a24ddcd4fc5bc41d589cb7c58ec651bcd48",
      "size": 9240,
      "requires_python": ">=3.8",
      "requires_dist": [
        "rfc8785[doc,lint,test]; extra == \"dev\"",
        "build; extra == \"dev\"",
        "pdoc; extra == \"doc\"",
        "ruff~=0.3; extra == \"lint\"",
        "mypy>=1.0; extra == \"lint\"",
        "interrogate; extra == \"lint\"",
        "pytest; extra == \"test\"",
        "pytest-cov; extra == \"test\"",
        "coverage; extra == \"test\""
      ],
      "license": "Apache-2.0",
      "source": "https://github.com/trailofbits/rfc8785.py/tree/4d9b161f6054301d98d0566e813d020fb019ee10",
      "metadata": "https://pypi.org/pypi/rfc8785/0.1.4/json",
      "wheel_requires_dist": [
        "rfc8785[doc,test,lint] ; extra == \"dev\"",
        "build ; extra == \"dev\"",
        "pdoc ; extra == \"doc\"",
        "ruff ~= 0.3 ; extra == \"lint\"",
        "mypy >= 1.0 ; extra == \"lint\"",
        "interrogate ; extra == \"lint\"",
        "pytest ; extra == \"test\"",
        "pytest-cov ; extra == \"test\"",
        "coverage ; extra == \"test\""
      ]
    },
    {
      "name": "attrs",
      "version": "26.1.0",
      "filename": "attrs-26.1.0-py3-none-any.whl",
      "url": "https://files.pythonhosted.org/packages/64/b4/17d4b0b2a2dc85a6df63d1157e028ed19f90d4cd97c36717afef2bc2f395/attrs-26.1.0-py3-none-any.whl",
      "sha256": "c647aa4a12dfbad9333ca4e71fe62ddc36f4e63b2d260a37a8b83d2f043ac309",
      "size": 67548,
      "requires_python": ">=3.9",
      "requires_dist": [],
      "license": "MIT",
      "source": "https://github.com/python-attrs/attrs/tree/7bfc49e9b22d5ba25b6e429524c3d49fee27cb36",
      "metadata": "https://pypi.org/pypi/attrs/26.1.0/json"
    },
    {
      "name": "jsonschema-specifications",
      "version": "2025.9.1",
      "filename": "jsonschema_specifications-2025.9.1-py3-none-any.whl",
      "url": "https://files.pythonhosted.org/packages/41/45/1a4ed80516f02155c51f51e8cedb3c1902296743db0bbc66608a0db2814f/jsonschema_specifications-2025.9.1-py3-none-any.whl",
      "sha256": "98802fee3a11ee76ecaca44429fda8a41bff98b00a0f2838151b113f210cc6fe",
      "size": 18437,
      "requires_python": ">=3.9",
      "requires_dist": [
        "referencing>=0.31.0"
      ],
      "license": "MIT",
      "source": "https://github.com/python-jsonschema/jsonschema-specifications/tree/3b846010c34ce254d8ced23023451d1d64de37f5",
      "metadata": "https://pypi.org/pypi/jsonschema-specifications/2025.9.1/json"
    },
    {
      "name": "referencing",
      "version": "0.37.0",
      "filename": "referencing-0.37.0-py3-none-any.whl",
      "url": "https://files.pythonhosted.org/packages/2c/58/ca301544e1fa93ed4f80d724bf5b194f6e4b945841c5bfd555878eea9fcb/referencing-0.37.0-py3-none-any.whl",
      "sha256": "381329a9f99628c9069361716891d34ad94af76e461dcb0335825aecc7692231",
      "size": 26766,
      "requires_python": ">=3.10",
      "requires_dist": [
        "attrs>=22.2.0",
        "rpds-py>=0.7.0",
        "typing-extensions>=4.4.0; python_version < \"3.13\""
      ],
      "license": "MIT",
      "source": "https://github.com/python-jsonschema/referencing/tree/944ed5a20bc5125f2349156cbdc365daac0e67e6",
      "metadata": "https://pypi.org/pypi/referencing/0.37.0/json",
      "wheel_requires_dist": [
        "attrs>=22.2.0",
        "rpds-py>=0.7.0",
        "typing-extensions>=4.4.0; python_version < '3.13'"
      ]
    },
    {
      "name": "rpds-py",
      "version": "2026.6.3",
      "filename": "rpds_py-2026.6.3-cp313-cp313-macosx_11_0_arm64.whl",
      "url": "https://files.pythonhosted.org/packages/f3/6b/686d9dc4359a8f163cfbbf89ee0b4e586431de22fe8248edb63a8cf50d49/rpds_py-2026.6.3-cp313-cp313-macosx_11_0_arm64.whl",
      "sha256": "f4d78253f6996be4901669ad25319f842f740eccf4d58e3c7f3dd39e6dde1d8f",
      "size": 338203,
      "requires_python": ">=3.11",
      "requires_dist": [],
      "license": "MIT",
      "source": "https://github.com/crate-py/rpds/tree/7277eb681f6efd67eca1bbaa32f78d78bdc044a5",
      "metadata": "https://pypi.org/pypi/rpds-py/2026.6.3/json"
    },
    {
      "name": "installer",
      "version": "1.0.1",
      "filename": "installer-1.0.1-py3-none-any.whl",
      "url": "https://files.pythonhosted.org/packages/26/48/bedf3ba4163e7db392c9d4cbdfc8217423196c8fccbe5a404a0f094fde63/installer-1.0.1-py3-none-any.whl",
      "sha256": "011d045df8b954ced7dde3a7e42ae4418da40ecda7990f2d11d5ed7c146fd98b",
      "size": 464455,
      "requires_python": ">=3.10",
      "requires_dist": [],
      "license": "MIT",
      "source": "https://github.com/pypa/installer/tree/7ffa96f4ada5f38792e340ba7f9e1c43e0104768",
      "metadata": "https://pypi.org/pypi/installer/1.0.1/json"
    }
  ]
}
```

Wheel static inspection confirmed lexical metadata differences: jsonschema and referencing use
single quotes for markers; rfc8785 uses spaces and a different order inside the
excluded dev extras list. The exact observed strings are retained separately as
wheel_requires_dist. Version, ranges, selected closure and artifact bytes are
unchanged; setup compares literal wheel values, without a general marker resolver.

## Dependency closure and license review

No extras are selected. jsonschema requires attrs, jsonschema-specifications,
referencing and rpds-py; specifications requires referencing; referencing requires
attrs and rpds-py. Its typing-extensions marker is false on Python 3.13.16. The
remaining packages have no selected runtime Python dependencies. Exact Requires-Dist
metadata above retains excluded extras/markers for audit. Compare wheel METADATA to
this closure before installation; any unexpected requirement stops setup.

Python runtime is Python-2.0/CNRI-Python; the standalone build project is MPL-2.0.
The runtime distribution includes third-party notices: retain all LICENSE files and
package dist-info licenses in the local installation; no binary redistribution is
part of this slice. MIT and Apache-2.0 package licenses are linked at exact sources
above; retain rfc8785's Apache notice/license. Verify actual artifact notices before
execution. No license text is removed or replaced by our project license.

Standalone source build inputs are locked by the selected immutable build commit's
[downloads.json](https://raw.githubusercontent.com/astral-sh/python-build-standalone/63249f9a31f23542d5a58754aed0b93cc432e761/pythonbuild/downloads.json).
It includes CPython 3.13.16, OpenSSL 3.5.9 (Apache-2.0), Expat 2.8.5 (MIT),
bzip2 1.0.8 (bzip2-1.0.6), libedit 20240808-3.1 (BSD-3-Clause), libffi 3.4.8 (MIT),
ncurses 6.5 (X11), sqlite 3.53.1 (public domain), xz/liblzma 5.8.4 (0BSD),
zlib 1.3.2 (Zlib), mpdecimal 4.0.0 (BSD-2-Clause), and Tcl/Tk notices (TCL).
This is build-source provenance, not a claim that every target embeds every library.
The exact runtime bytes are pinned as one distribution; install_only omits build
PYTHON.json. Verify bundled notices and observable SSL/Expat/sqlite versions after
acquisition; never infer a source-reproducibility guarantee from metadata. Bundled
pip/setuptools are not exposed in the --without-pip venv or used as setup tools.

Native cbor2 source dependency closure is locked by
[rust/Cargo.lock](https://raw.githubusercontent.com/agronholm/cbor2/cf5b8c5cc96609f423a9ef07bde2da0f284c9169/rust/Cargo.lock),
SHA-256 f6fa6e1228612a0d2508d576f8f015cf6f42f02e43ff8e96c6a37638c2bff747;
rpds-py by [Cargo.lock](https://raw.githubusercontent.com/crate-py/rpds/7277eb681f6efd67eca1bbaa32f78d78bdc044a5/Cargo.lock),
SHA-256 6c04984e9c05d00e24e23eeade8463ea09d7a7fba9f8f5706da9bdbc026baee4.
Their locked native transitive versions are part of the binary/source review, not
additional separately downloaded packages. No source builds or unlocked native deps.

## Security and supply-chain decision

Official versioned PyPI metadata reports no yanked selected wheels or known
vulnerabilities. OSV queries for all eight exact Python packages on 2026-10-03
returned no matching advisory. This is a dated no-known-match observation, not proof
of safety. The 37 distinct registry name/version pairs in both Cargo locks were also checked
against crates.io metadata and OSV: none yanked, no matching advisory. Licenses are
MIT and/or Apache-2.0 except target-lexicon (Apache-2.0 WITH LLVM-exception),
unicode-ident ((MIT OR Apache-2.0) AND Unicode-3.0), and zerocopy/derive
(BSD-2-Clause OR Apache-2.0 OR MIT). Retain these notices with any future binary
redistribution; this slice does not redistribute. Exact native versions:

- archery 1.2.2; autocfg 1.5.0; bigdecimal 0.4.10; cfg-if 1.0.4; crunchy 0.2.4;
  half 2.7.1; heck 0.5.0; libc 0.2.177 / 0.2.182; libm 0.2.16;
  num-bigint 0.4.6; num-integer 0.1.46; num-traits 0.2.19; once_cell 1.21.3.
- portable-atomic 1.11.1 / 1.13.1; proc-macro2 1.0.103 / 1.0.106; pyo3 0.29.0;
  pyo3-build-config 0.28.2 / 0.29.0; pyo3-ffi/macros/macros-backend 0.29.0;
  quote 1.0.42 / 1.0.44; rpds 1.2.1; smallvec 1.15.1; syn 2.0.111 / 2.0.117.
- target-lexicon 0.13.3 / 0.13.5; triomphe 0.1.15; unicode-ident 1.0.22 / 1.0.24;
  zerocopy and zerocopy-derive 0.8.40.

Crate checks use https://crates.io/api/v1/crates/{name}/{version}; advisory checks
use https://api.osv.dev/v1/querybatch with exact ecosystem/name/version. Checksums
and dependency edges remain pinned in the two source Cargo.lock digests above.

The [CPython release](https://www.python.org/downloads/release/python-31316/)
contains current security fixes, including SSLContext lifetime, hostname validation,
archive extraction and decompression defects. Choose this release instead of the
older host. No untrusted archives, TLS service or credentials enter the validator.

**cbor2 needs a restricted-use mitigation.**
[GHSA-r668-x5f9-3qp8](https://github.com/agronholm/cbor2/security/advisories/GHSA-r668-x5f9-3qp8)
reports native encoder recursion failure in 6.1.4 and does not name a fixed release;
6.1.5's changelog does not explicitly establish a fix. Treat it as potentially
present. Before any encode, require exact built-in list, length 3 or 4, and exact
built-in strings; reject all nested/cyclic/subclass/custom objects. Maximum aggregate
encoded input is 64 KiB, an operational resource bound, not an identity length rule.
Before decode, inspect only the fixed array/text framing and bounds, rejecting tags,
maps, nested arrays, indefinite/nonminimal lengths, trailing bytes and oversize
lengths. Then use a fresh mature decoder with max_depth=2, allow_indefinite=False,
strict UTF-8 and no hooks; re-encode and compare exact bytes. The preflight is a small
profile guard, not a general CBOR parser. Tests must prove forbidden input does not
reach the native decoder/encoder. Do not expose cbor2 directly as a public API.

Other upstream advisories identify older patched versions (5.6.2, 5.8.0, 5.9.0),
with inconsistent broad range wording in some records; fresh decoder per invocation
and forbidding all semantic tags/value sharing also avoid reuse/tag attack surfaces.
An empty semantic_decoders map does NOT disable built-in tag handlers.
[Advisory list](https://github.com/agronholm/cbor2/security/advisories),
[API](https://cbor2.readthedocs.io/en/latest/api.html),
[changelog](https://cbor2.readthedocs.io/en/latest/versionhistory.html).
This admission covers only the mitigated flat profile; general nested CBOR use is
not admitted. If guards cannot be demonstrated, stop rather than broaden access.

JSON input also has a 64 KiB transport cap, strict duplicate-key and Unicode checks,
no nonfinite/exact-number coercion, and bounded nesting. The schema registry is
explicitly supplied and offline; unknown refs/checks fail. No remote URI resolution,
format plugins, callbacks, custom objects, dynamic imports or dependency fetching.
Fixture data can never supply code, schema locations or import paths.

GitHub's [immutable release](https://github.com/astral-sh/python-build-standalone/releases/tag/20261001)
provides the runtime asset SHA; PyPI provides wheel hashes. Upstream release-commit
verification and HTTPS are provenance evidence, not independent binary signatures.
We have not independently verified a build attestation or reproduced native builds.
Publisher compromise remains a risk. Acquisition trusts these exact upstream
publishers, verifies size/SHA before extraction/import, validates archive member paths
and links before extraction, and refuses any digest mismatch or redirected unknown
artifact identity. Retain review limits rather than claiming independent attestation.

## Bounded acquisition and static inspection

These are local setup safeguards, not a reusable platform acquisition mechanism.
Use the host standard library only for download/static inspection; no artifact code
is imported until its whole-file hash and archive-member integrity checks pass.

- Download the nine table entries over HTTPS with normal certificate verification.
  Initial hosts are only github.com and files.pythonhosted.org; at most two redirects
  per attempt, only HTTPS to github.com, release-assets.githubusercontent.com or
  files.pythonhosted.org. No credentials, cookies, authentication headers or URL
  userinfo. Do not inherit arbitrary proxy/auth configuration: use only the already
  configured local HTTP proxy http://127.0.0.1:7890, without credentials, or direct
  access if that local proxy is absent. Do not change system proxy/TLS settings.
- At most two attempts per artifact, 30-second socket timeout, 180-second wall limit
  per attempt, 64 KiB chunks, exact table size as streaming ceiling (read at most one
  extra byte to detect overflow). Check final byte count and SHA-256 before atomic
  rename from an exclusively created .part file. Reject conflicting existing files;
  reuse only an exact verified artifact. Remove only this attempt's partial file on
  failure, KeyboardInterrupt and handled SIGTERM; restore signal handlers afterward.
  SIGKILL/power-loss partials require manual inspection and fail closed on the next
  invocation. No unbounded retries or alternate mirrors/artifacts.
- Inspect the entire tar before extracting: at most 10,000 members, at most 256 MiB
  regular-file expansion, at most 64 MiB per member. Only directories, regular files
  and relative in-root symlinks are allowed; reject hardlinks, devices, FIFOs, sparse
  entries, absolute/backslash/NUL/dot-dot paths, duplicate paths and members nested
  under symlink paths. All entries are below python/. Every link target must resolve
  inside that root without a link cycle. Reject setuid/setgid/sticky bits; extraction
  preserves only owner-write/read and original execute bits, removing group/other
  write. Do not trust archive ownership. Extract into a fresh exclusively owned root.
- Inspect each wheel ZIP before any import/install: at most 10,000 entries, at most
  64 MiB total expansion and 16 MiB per member; stored/deflate only, no encryption,
  symlinks, special files, duplicate paths, absolute/backslash/NUL/dot-dot paths or
  executable .pth/startup hooks. Require the expected single dist-info directory,
  METADATA Name/Version/Requires-Python/Requires-Dist match the exact admission, and
  license/notice files. No undeclared .data relocation payload is allowed.
- Parse the wheel RECORD as CSV using the host standard library. Require exactly one
  entry per regular archive file; RECORD itself has empty hash/size, every other file
  has a correct SHA-256 (URL-safe base64) and decimal size. Reject missing, duplicate,
  extra, unsigned or mismatched members before loading even installer from its wheel.
  Then also invoke installer with **--validate-record all --no-compile-bytecode**
  for every wheel, including installer; never accept its default validation=none.
- Create a fresh exclusive tools/contract/.venv using the verified runtime and
  --without-pip. Reject pre-existing environments instead of merging. All generated
  scripts/site-packages remain below it; symlinks may target only the selected runtime
  inside tools/contract/artifacts. Verify installed RECORD paths stay under the venv,
  versions/dependency closure and ownership before importing validation libraries.
  No source build hooks, package startup hooks or setup-time network access.

## Setup, upgrades and exit

After independent acceptance, acquire only this table into tools/contract/artifacts/,
extract the runtime there and create tools/contract/.venv/ with --without-pip. Inspect
wheel METADATA, RECORD and licenses before installing with the verified installer
wheel. Installation uses isolated Python and a minimal explicit child environment, offline,
without compile/build scripts or cwd module precedence. Verify exact installed
versions and absence of undeclared dependencies before candidate tests. Tests and
validation perform no network I/O. Keep the environment private to this repository.

An upgrade, changed artifact, platform, marker evaluation or additional dependency
requires updating this record/lock and independent review before acquisition/use.
No loose ranges or mixed-version fallback. Another computer uses this exact platform
or performs a newly reviewed platform admission; Git alone does not copy binaries.
Rollback/removal deletes only owned tools/contract/.venv and artifacts children after
preserving locks and diagnostics. Source fixtures and expected bytes stay portable;
a different standards library needs the same conformance tests and reviewed adapter.

## Deviation and remaining risk

Using an offline wheel installer avoids an online resolver and its larger vendored
closure. Restricting CBOR ahead of the mature library addresses the concrete native
recursion risk without implementing another generic serializer. Local artifact
validation does not establish runtime trust, production safety, cross-language
compatibility, full Contract completion or platform Gate passage. Artifact notices, setup, 78 fixtures and 32 guard/semantic/setup tests passed;
both independent candidate correction reviews reached 0/0/0.
