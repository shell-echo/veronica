# Python install-only transformation source screen

Read-only research on 2026-10-03 used the publisher's fixed 20260901
[release.rs](https://raw.githubusercontent.com/astral-sh/python-build-standalone/20260901/src/release.rs).
One bounded source GET returned 30,407 bytes; SHA-256
`f86793a63f077806d64697fdbd870abd31df2d918a39596c77127875bf8f5186`.
The file declares MPL-2.0. It was read as text, never imported, built or executed;
no source code is vendored here. This is publisher-format evidence, not Veronica authority.

The aarch64 macOS install-only source is the pgo+lto full archive. Conversion
requires python/PYTHON.json, takes python/install/ members, and omits:

- Paths containing /libpython and ending in .a.
- Descendants of the stdlib test packages declared by PYTHON.json.
- shared_lib paths declared for _ctypes_test, _testbuffer, _testcapi,
  _testexternalinspection, _testimportmultiple, _testinternalcapi,
  _testlimitedcapi, _testmultiphase and _testsinglephase.

Remaining paths replace python/install/ with python/. Payloads are unchanged.
The separate stripped conversion is not applicable. The checker locks these rules,
validates metadata paths, reports exclusions, and still requires every retained
path, type, size, digest or link target to match the old exact manifest.
Source association is not reproducible-build proof or toolchain qualification.

Browser research of the release documentation and source is separate from this
measured source GET; its transport byte count is unavailable. No artifact was fetched.
