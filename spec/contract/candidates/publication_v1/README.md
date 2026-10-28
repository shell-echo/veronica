# CT30 Publication and Inbox candidate

Unissued partial Contract candidate for F07.1, locked to accepted r27 member08
and ADR-BP04-001-R1. It has no network or persistence adapter. Synthetic source
and consumer owners explicitly propose state values; publication and Inbox
machinery cannot write these values. This is not complete Contract/Application.

From the repository root, using the already admitted local environment:

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/publication_v1/run.py tests
/usr/bin/python3 -I -S -B spec/contract/candidates/publication_v1/run.py fixtures
```

The launcher verifies the complete accepted r27 package and admitted tools before
execution, and verifies tools again afterward. `--tool-root` can point a no-Git
source export at the original admitted environment; no environment is copied.
Source sections and exact helper dependencies are independently checked.

See [encoding and limits](ENCODING.md), [slice plan](../../../../plans/CT30_PUBLICATION_AND_INBOX.md)
and [review](../../../../plans/contract_foundation/CT30_REVIEW.md). Fixtures are
synthetic protected inputs, never an authentication or operation endpoint.
