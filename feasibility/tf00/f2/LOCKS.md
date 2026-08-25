# F2A PostgreSQL candidate preflight lock

> Primary sources checked 2026-08-25. This is a research/reproducibility lock, not dependency
> admission, selection, compatibility support, or permission to download or execute the artifact.

## Exact candidate artifact

| Field | Frozen value |
|---|---|
| Candidate family | `postgresql` |
| Upstream version | `18.6` |
| Release date | `2026-08-13` |
| Artifact | `postgresql-18.6.tar.gz` |
| Size reported by official directory | `29598283` bytes |
| Official URL | `https://ftp.postgresql.org/pub/source/v18.6/postgresql-18.6.tar.gz` |
| SHA-256 | `983ee554ec53dbeb9b70797bef9fcf4e67e117e7e48ca1463cc80b3ff8e8ff3f` |
| Checksum URL | `https://ftp.postgresql.org/pub/source/v18.6/postgresql-18.6.tar.gz.sha256` |
| License | PostgreSQL License |
| F2A state | exact upstream source identified; bytes absent; not admitted; F2B unauthorized |

Official evidence:

- [18.6 release notes](https://www.postgresql.org/docs/release/18.6/)
- [official source directory](https://ftp.postgresql.org/pub/source/v18.6/)
- [official SHA-256 file](https://ftp.postgresql.org/pub/source/v18.6/postgresql-18.6.tar.gz.sha256)
- [PostgreSQL License](https://www.postgresql.org/about/licence/)
- [PostgreSQL 18 security information](https://www.postgresql.org/support/security/18/)
- [source-build requirements](https://www.postgresql.org/docs/18/install-requirements.html)
- [macOS platform notes](https://www.postgresql.org/docs/18/installation-platform-notes.html)

PostgreSQL 18.6 is the current supported 18.x release observed for this preflight. The official
release announcement says it contains the August 2026 security fixes; 18.5 was not shipped because
of a post-wrap regression. The security page remains the required recheck immediately before any
future download: a newer supported minor or a new applicable advisory is input drift and stops F2B.

## Host/build preflight observation

The read-only F2A probe observed macOS 26.6.2 arm64 with Xcode selected and these host tools:
Apple clang 21.0.0, GNU Make 3.81, flex 2.6.4, GNU Bison 2.3, Perl 5.34.1, bsdtar 3.5.3, and Apple
gzip 479. PostgreSQL documents GNU Make 3.81+, a C99 compiler, tar plus gzip/bzip2, flex, Bison 2.3+
and Perl 5.14+ as source-build prerequisites, with additional feature libraries depending on build
options. Presence and version output do not prove that a build will succeed or that optional/default
libraries are safe and available.

F2B must therefore freeze and review, before download:

1. a task-local source, build, install, data, socket and log root created under one explicit temporary
   directory; no `/usr/local` or other global install;
2. exact configure flags and optional features, including the decision for readline, ICU, OpenSSL,
   XML, LZ4 and Zstandard; no implicit package-manager resolution;
3. SHA-256 verification before unpacking, regular-file/path-traversal checks, and a pristine source
   archive retained only for the bounded run;
4. unprivileged build/test execution within the TF00 CPU, memory, disk, child-process and time caps;
5. one dynamically allocated loopback endpoint, local trust/authentication rules, synthetic data only,
   and environment-value allowlisting with no persistent credential;
6. graceful stop followed by forced-stop fallback, enumeration of child processes and listeners, and
   removal verification for the temporary cluster, socket, log, build, install and source trees.

No F2A command downloaded, unpacked, built, installed, initialized or started this artifact.
