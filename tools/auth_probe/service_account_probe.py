"""One disposable loopback service-account experiment, not platform authentication."""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
from pathlib import Path
import secrets
import subprocess
import time
from urllib.parse import urlencode
import uuid

SPEC = importlib.util.spec_from_file_location("native_uuid_helpers", Path(__file__).with_name("native_uuid_probe.py"))
u = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(u)
p, n, r = u.p, u.n, u.r
ROOT = p.ROOT
RUNS = ROOT / "plans/contract_foundation/.checks/ct198-20261030"
LIFESPAN = 8
CLIENT = "probe-service"


def checked_root(path):
    n.require(path.parent.is_dir() and path.parent.resolve() == RUNS.resolve()
              and not path.exists() and not path.is_symlink()
              and not any(q.is_symlink() for q in (path.parent, *path.parent.parents)), "new direct CT198 private root required")
    return path.resolve()


def realm_configuration(realm, secret, subject):
    """Only disposable provider identities; never canonical Veronica references."""
    return dict(realm=realm, enabled=True, sslRequired="none", registrationAllowed=False,
                resetPasswordAllowed=False, accessTokenLifespan=LIFESPAN,
                clients=[dict(clientId=CLIENT, enabled=True, protocol="openid-connect", publicClient=False,
                              clientAuthenticatorType="client-secret", secret=secret,
                              serviceAccountsEnabled=True, standardFlowEnabled=False,
                              directAccessGrantsEnabled=False, implicitFlowEnabled=False,
                              fullScopeAllowed=False, defaultClientScopes=[], optionalClientScopes=[],
                              protocolMappers=[dict(name="self-audience", protocol="openid-connect",
                                                    protocolMapper="oidc-audience-mapper",
                                                    config={"included.client.audience": CLIENT,
                                                            "access.token.claim": "true",
                                                            "introspection.token.claim": "true",
                                                            "id.token.claim": "false"})])],
                users=[dict(id=subject, username="service-account-" + CLIENT, enabled=True,
                            serviceAccountClientId=CLIENT)])


def write_import(kc, realm, secret, subject):
    directory = kc / "data/import"
    n.require(not any(q.is_symlink() for q in (directory, *directory.parents)), "unsafe import directory")
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    n.require(not list(directory.iterdir()), "import directory must be empty")
    path = directory / (realm + "-realm.json")
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        json.dump(realm_configuration(realm, secret, subject), stream)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    return path


def request(port, realm, endpoint, fields, deadline, checkpoint):
    """Fixed URL and one bounded curl; sensitive form fields enter stdin only."""
    n.require(type(port) is int and 1 <= port <= 65535 and realm.startswith("ct198-")
              and len(realm) == 18 and all(c in "0123456789abcdef" for c in realm[6:]), "invalid protocol target")
    paths = {"discovery": "/.well-known/openid-configuration", "token": "/protocol/openid-connect/token",
             "introspect": "/protocol/openid-connect/token/introspect"}
    n.require(endpoint in paths and (fields is None) == (endpoint == "discovery"), "unadmitted HTTP operation")
    checkpoint()
    timeout = p.time_left(deadline, 2)
    argv = ["/usr/bin/curl", "-q", "--silent", "--noproxy", "*", "--proto", "=http",
            "--max-time", str(timeout), "--connect-timeout", str(timeout), "--max-filesize", "65536",
            "--write-out", "\n%{http_code}"]
    body = None
    if fields is not None:
        argv.extend(["--header", "Content-Type: application/x-www-form-urlencoded", "--data-binary", "@-"])
        body = urlencode(fields).encode("ascii")
    argv.append(f"http://127.0.0.1:{port}/realms/{realm}" + paths[endpoint])
    try:
        response = subprocess.run(argv, input=body, capture_output=True,
                                  env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "LANG": "C"}, timeout=timeout + .2)
        checkpoint()
        n.require(response.returncode == 0 and not response.stderr, "protocol transport failed")
        raw, sep, status = response.stdout.rpartition(b"\n")
        n.require(sep and len(raw) <= 65536 and len(status) == 3 and status.isdigit(), "protocol response bounds")
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=p.unique_json, parse_constant=p.reject_constant)
        n.require(type(value) is dict, "protocol response must be an object")
        return int(status), value
    except Exception:
        # JSON/HTTP exceptions can contain response data; never persist their text.
        raise p.ProbeFailure("bounded protocol request failed") from None


def assert_inactive(status, value):
    n.require(status == 200 and set(value) == {"active"} and value["active"] is False, "token was not strictly inactive")


def contains_sensitive(value, sensitive):
    """Inspect original JSON strings, before escaping can hide a sensitive value."""
    if isinstance(value, str):
        return any(item in value.encode("utf-8") for item in sensitive)
    if isinstance(value, dict):
        return any(contains_sensitive(key, sensitive) or contains_sensitive(item, sensitive) for key, item in value.items())
    if isinstance(value, list):
        return any(contains_sensitive(item, sensitive) for item in value)
    return False


def exercise(port, realm, secret, subject, sensitive, checkpoint, deadline, observations=None):
    origin = f"http://127.0.0.1:{port}/realms/{realm}"
    observations = observations if observations is not None else []

    def call(endpoint, fields=None):
        status, value = request(port, realm, endpoint, fields, deadline, checkpoint)
        for key in ("access_token", "refresh_token", "id_token"):
            if isinstance(value.get(key), str) and value[key]:
                sensitive.append(value[key].encode())
        # Retain bounded selected fields, never token, raw body, error_description or credentials.
        keys = {"discovery": ("issuer", "token_endpoint", "introspection_endpoint"),
                "token": ("error", "token_type", "expires_in"),
                "introspect": ("error", "active", "iss", "client_id", "sub", "username", "aud", "exp")}
        selected = {key: value[key] for key in keys[endpoint] if key in value}
        if endpoint == "token":
            selected["access_token_present"] = "access_token" in value
        encoded = json.dumps(selected).encode()
        n.require(len(encoded) <= 4096 and not contains_sensitive(selected, sensitive), "selected response is unsafe to record")
        observations.append(dict(endpoint=endpoint, http_status=status, selected=selected))
        return status, value
    status, data = call("discovery")
    n.require(status == 200 and data.get("issuer") == origin
              and data.get("token_endpoint") == origin + "/protocol/openid-connect/token"
              and data.get("introspection_endpoint") == origin + "/protocol/openid-connect/token/introspect",
              "realm discovery differs from independent expectation")
    credentials = dict(client_id=CLIENT, client_secret=secret)
    wrong = dict(client_id=CLIENT, client_secret="wrong-" + secret)
    status, data = call("token", dict(wrong, grant_type="client_credentials"))
    n.require("access_token" not in data, "rejected credential response contained access_token")
    n.require(status == 401 and data.get("error") == "unauthorized_client", "credential rejection status/error differs from native expectation")
    status, data = call("token", dict(credentials, grant_type="client_credentials"))
    token = data.get("access_token")
    n.require(status == 200 and isinstance(token, str) and 20 < len(token) <= 16384
              and token.isascii() and data.get("token_type", "").lower() == "bearer"
              and type(data.get("expires_in")) is int and 1 <= data["expires_in"] <= LIFESPAN
              and "refresh_token" not in data and "id_token" not in data, "invalid token acquisition")
    issued = time.monotonic()
    lifetime = data["expires_in"]
    status, data = call("introspect", dict(wrong, token=token))
    n.require(status == 401 and data.get("error") == "invalid_client" and "active" not in data, "unprotected introspection")
    status, data = call("introspect", dict(credentials, token=token))
    aud = data.get("aud")
    n.require(status == 200 and data.get("active") is True and data.get("iss") == origin
              and data.get("client_id") == CLIENT and data.get("sub") == subject
              and data.get("username") == "service-account-" + CLIENT
              and (aud == CLIENT or type(aud) is list and aud == [CLIENT])
              and type(data.get("exp")) is int, "active token binding mismatch")
    assert_inactive(*call("introspect", dict(credentials, token="invalid-token")))
    # Full expires_in after receipt plus two seconds; no wall-clock trust claim.
    until = issued + lifetime + 2
    while time.monotonic() < until:
        checkpoint()
        time.sleep(max(0, min(.5, until - time.monotonic(), p.time_left(deadline, .5))))
    assert_inactive(*call("introspect", dict(credentials, token=token)))
    return dict(discovery_bound=True, wrong_credentials_rejected=True, token_acquired=True,
                introspection_protected=True, active_binding_verified=True, invalid_inactive=True,
                expired_inactive=True, expires_in=lifetime, http_requests=7)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--work-root", type=Path, required=True)
    args = parser.parse_args()
    root = checked_root(args.work_root)
    n.require(subprocess.check_output(["/usr/bin/uname", "-sm"], text=True).strip() == "Darwin arm64", "unadmitted platform")
    os.umask(0o077)
    root.mkdir(mode=0o700)
    kc, java = p.prepare(args.cache.resolve(), root)
    artifact = json.loads(p.CATALOG.read_text())["artifacts"][0]
    stock = u.verify_stock(kc, args.cache.resolve() / artifact["filename"])
    u.check_original_script(kc)
    r.components(kc)
    before = p.tree_snapshot(java)
    directory = root / "application"
    directory.mkdir(mode=0o700)
    flags = [*n.java_options(directory), "-D" + n.PROPERTY + "=" + r.UUID]
    port, realm, subject = p.free_port(), "ct198-" + secrets.token_hex(6), str(uuid.uuid4())
    secret = secrets.token_urlsafe(32)
    sensitive = [secret.encode()]
    path = write_import(kc, realm, secret, subject)
    argv, env = p.native_launch(kc, java, directory, port, flags)
    argv.append("--import-realm")
    intention = dict(realm=realm, client=CLIENT, subject=subject, configured_implementation=r.UUID,
                     lifetime=LIFESPAN, protocol_origin=f"http://127.0.0.1:{port}/realms/{realm}",
                     max_protocol_requests=7, argv_sha256=u.encoded_digest(argv), env_sha256=u.encoded_digest(env))
    (root / "intention.json").write_text(json.dumps(intention, indent=2) + "\n")
    observations = []
    result = dict(stock_before=stock, intention=intention, observations=observations, application=None, integrity_verified=False,
                  import_removed=False, logs_without_credentials=False, error=None, passed=False)
    try:
        result["application"] = p.supervise(argv, env, directory, port, startup_timeout=120, grace=5,
            on_ready=lambda checkpoint, deadline: exercise(port, realm, secret, subject, sensitive, checkpoint, deadline, observations))
    except Exception:
        result["error"] = "lifecycle invocation failed"
    application = result["application"]
    if application and application.get("cleanup_verified"):
        try:
            path.unlink()
            result["import_removed"] = not path.exists()
            n.require(u.providers_snapshot(kc) == stock["providers"], "providers changed")
            u.no_diagnostic_classes(kc)
            u.check_original_script(kc)
            r.components(kc)
            n.require(p.tree_snapshot(java) == before, "JDK changed")
            result["integrity_verified"] = True
            log = directory / "server.log"
            n.require(log.is_file() and log.stat().st_size <= 8 * 1024**2, "invalid server log")
            content = log.read_bytes()
            n.require(not any(value in content for value in sensitive), "credential appeared in private log")
            result["logs_without_credentials"] = True
        except Exception:
            result["error"] = "post-execution verification failed"
    result["passed"] = bool(application and application.get("passed") and application.get("operation")
                            and result["integrity_verified"] and result["import_removed"]
                            and result["logs_without_credentials"] and not result["error"])
    (root / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: result[key] for key in ("passed", "integrity_verified", "import_removed", "logs_without_credentials", "error")}))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
