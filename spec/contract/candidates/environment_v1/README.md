# CT50 assessment environment candidate

Finite unissued F10.2 Contract candidate: immutable environment content, its sole
owner's current/replacement/revocation model and exact consumer bindings.
See [encoding](ENCODING.md), [plan](../../../../plans/CT50_ASSESSMENT_ENVIRONMENT.md)
and [review](../../../../plans/contract_foundation/CT50_REVIEW.md).

```sh
/usr/bin/python3 -I -S -B spec/contract/candidates/environment_v1/run.py tests
/usr/bin/python3 -I -S -B spec/contract/candidates/environment_v1/run.py fixtures
```

The offline launcher verifies the existing admitted tools and accepted r27 package.
A relocated no-Git export uses `--tool-root` to name the separately admitted original
`tools/contract`. No install, download, provisioning or real test execution occurs.
All source authorization/currentness and external owner projections are explicit
protected fixture premises. A matching environment grants no operation or Gate.
