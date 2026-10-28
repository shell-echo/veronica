"""Bounded public metadata recovery; no downloaded code is imported or executed.

SDK recovery, fixed publisher text research, and a bounded OSV batch. Actual
dispatch requires independent review of the exact helper and inventory.
"""
import argparse
import base64
import contextlib
import datetime
import hashlib
import io
import json
import os
from pathlib import Path
import re
import signal
import stat
import tempfile
import time
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SDK = {
    "name": "temporalio-1.33.0-cp310-abi3-macosx_11_0_arm64.whl",
    "url": "https://files.pythonhosted.org/packages/dd/89/91e8ed945b6e35f948e4cb01335bd8db0aa973f94d5ed86ead3c0f1fa6c2/temporalio-1.33.0-cp310-abi3-macosx_11_0_arm64.whl",
    "api": "https://pypi.org/pypi/temporalio/1.33.0/json",
    "bytes": 13572589,
    "sha256": "a46970c35acf77dfe142ee2aa3504462a3ff7aa12abdada57e7e8e2488930cbc",
}
MEMBERS = {
    "temporalio/bridge/Cargo.lock": ("SDK_CARGO.lock", 91996, "77bb651c9f5c6f45479072051d43409487963382801e784e7771f3f1c3a4a78e"),
    "temporalio-1.33.0.dist-info/sboms/temporal-sdk-bridge.cyclonedx.json":
        ("SDK_SBOM.json", 437818, "3c232cac101a4dcfbd5246aa41c99f7d779b4e404701fb4bda6ca0a98704330b"),
}
INPUTS = {
    "feasibility/tf00/t2_t3_prebuilt_supplement_v9/RESULT.md": "f88157b856e2bfab013f16fff9e945790480f3d2b7be88331a3b5c7650578945",
    "feasibility/tf00/t2_t3_prebuilt_recovery_v1/RESULT.md": "707db05871f3d96bb60f3efb2a367ada484ffe1199a876ce6d990db31a4f50c7",
    "feasibility/tf00/t2_t3_prebuilt_supplement_v3/DECODER_RESULT.md": "845261c8fe909a4c0cf15ba567ef4c5416113fb0775ae8eda5ccb571578c445d",
}
SOURCE_URLS = (
    "https://raw.githubusercontent.com/astral-sh/python-build-standalone/20260901/pythonbuild/downloads.py",
    "https://raw.githubusercontent.com/pypa/pip/26.2.1/src/pip/_vendor/vendor.txt",
    "https://raw.githubusercontent.com/temporalio/cli/v1.9.1/go.mod",
    "https://api.github.com/repos/temporalio/sdk-python/contents/temporalio/bridge/sdk-core?ref=ab52fdde33ee8ed193402625bfdba25d240a762d",
)
SDK_RECEIPT_SHA = "6793e301e741d37c95d0b85cc9f432ffa93dc51ef63655d5adfb14e9cd0a82e4"
INVENTORY_SHA = "cde7af66d444ba6cd049945f58435c439f22be353012f1363d01aa14a4984694"
OSV_BATCH = "https://api.osv.dev/v1/querybatch"
OSV_DETAIL = "https://api.osv.dev/v1/vulns/"
OSV_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
ADVISORIES_SHA = "ba3672a678fd51bc15f8fc06007a761e78fd0a3bc4704f88b52d216b4b7e5100"
FOLLOWUP_SOURCES = (
    "https://raw.githubusercontent.com/temporalio/sdk-python/ab52fdde33ee8ed193402625bfdba25d240a762d/temporalio/bridge/Cargo.toml",
    "https://raw.githubusercontent.com/temporalio/sdk-python/ab52fdde33ee8ed193402625bfdba25d240a762d/pyproject.toml",
)
LICENSE_BATCH = "https://api.deps.dev/v3alpha/versionbatch"
FOLLOWUP_SHA = "bdd737ebd34cf033be7b03ce7498bc52d0b8815310cee371c1cd3fe180a642e2"


class Stop(RuntimeError):
    pass


def require(ok, reason):
    if not ok:
        raise Stop(reason)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        raise Stop("redirect-forbidden")


def open_public(url, seconds):
    require(url in (SDK["api"], SDK["url"]) + SOURCE_URLS, "unlisted-url")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    request = urllib.request.Request(url, headers={"User-Agent": "Veronica-static-metadata-assessment"})
    return opener.open(request, timeout=min(15, seconds))


@contextlib.contextmanager
def deadline(seconds):
    require(signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0), "existing-timer")
    previous = signal.getsignal(signal.SIGALRM)
    def expired(*_):
        raise Stop("request-deadline")
    signal.signal(signal.SIGALRM, expired)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield time.monotonic() + seconds
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


@contextlib.contextmanager
def cancellation():
    watched = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)
    previous = {sig: signal.getsignal(sig) for sig in watched}
    def stop(sig, _):
        # Let the first cancellation unwind the request and temporary directory.
        for watched_sig in watched:
            signal.signal(watched_sig, signal.SIG_IGN)
        raise Stop("cancelled-signal:" + str(sig))
    try:
        for sig in watched:
            signal.signal(sig, stop)
        yield
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


class Ledger:
    def __init__(self, directory):
        self.directory = directory
        self.path = directory / "SOURCES.json"
        require(directory.is_dir() and not directory.is_symlink(), "output-directory")
        require(not self.path.exists() and not self.path.is_symlink(), "one-shot-ledger-exists")
        self.data = {"schema": "tf00-qualification-sdk-recovery-v1", "state": "started",
                     "qualification": "not-qualified", "started_at": now(), "requests": [],
                     "historical_transfer_bytes": 464246754, "transfer_cap": 491100884,
                     "prior_advisory_requests": 2, "prior_advisory_bytes": 4,
                     "script_sha256": sha(Path(__file__).read_bytes()), "members": [],
                     "scratch_removed": False}
        with self.path.open("x", encoding="utf-8") as stream:
            json.dump(self.data, stream)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        self.identity = self.path.stat().st_ino

    def persist(self):
        require(not self.path.is_symlink() and self.path.stat().st_ino == self.identity, "ledger-replaced")
        temp = self.path.with_suffix(".tmp")
        require(not temp.exists() and not temp.is_symlink(), "ledger-temp-exists")
        try:
            with temp.open("x", encoding="utf-8") as stream:
                json.dump(self.data, stream, ensure_ascii=False, sort_keys=True, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp, self.path)
            self.identity = self.path.stat().st_ino
        finally:
            temp.unlink(missing_ok=True)

    def begin(self, kind, url):
        require(kind in ("metadata", "artifact"), "request-kind")
        require(url == SDK["api"] if kind == "metadata" else url == SDK["url"], "unlisted-url")
        require(not any(x["url"] == url for x in self.data["requests"]), "request-already-attempted")
        require(len(self.data["requests"]) < 2, "request-count")
        entry = {"kind": kind, "url": url, "method": "GET", "state": "attempted",
                 "started_at": now(), "bytes": 0}
        self.data["requests"].append(entry)
        self.persist()
        return entry


class SourceLedger(Ledger):
    def __init__(self, directory):
        self.directory = directory
        self.path = directory / "SOURCES.json"
        require(directory.is_dir() and not directory.is_symlink(), "output-directory")
        require(self.path.is_file() and not self.path.is_symlink(), "source-ledger-missing")
        self.identity = self.path.stat().st_ino
        raw = self.path.read_bytes()
        require(sha(raw) == SDK_RECEIPT_SHA, "sdk-receipt-drift-or-source-consumed")
        self.data = json.loads(raw)
        require(self.data.get("state") == "metadata-recovered-review-pending" and
                self.data.get("scratch_removed") is True and "source_phase" not in self.data,
                "source-phase-already-attempted-or-sdk-failed")
        for output, size, digest in MEMBERS.values():
            raw = (directory / output).read_bytes()
            require(len(raw) == size and sha(raw) == digest, "sdk-metadata-drift")
        self.data["source_phase"] = {"state": "started", "started_at": now(),
                                     "script_sha256": sha(Path(__file__).read_bytes())}
        self.persist()

    def begin(self, kind, url):
        require(kind == "source" and url in SOURCE_URLS, "unlisted-source")
        require(not any(x["url"] == url for x in self.data["requests"]), "request-already-attempted")
        sources = [x for x in self.data["requests"] if x["kind"] in ("source", "metadata")]
        require(len(sources) < 12 and sum(x["bytes"] for x in sources) + (1 << 20) <= 8 << 20,
                "source-budget")
        entry = {"kind": kind, "url": url, "method": "GET", "state": "attempted",
                 "started_at": now(), "bytes": 0}
        self.data["requests"].append(entry)
        self.persist()
        return entry


def receive(ledger, kind, url, maximum, seconds, sink=None):
    entry = ledger.begin(kind, url)
    digest = hashlib.sha256()
    raw = bytearray()
    try:
        with deadline(seconds) as end:
            with open_public(url, seconds) as response:
                require(response.status == 200 and response.geturl() == url, "response-status-or-url")
                while True:
                    require(time.monotonic() < end, "request-deadline")
                    block = response.read(min(1 << 20, maximum - entry["bytes"] + 1))
                    if not block:
                        break
                    entry["bytes"] += len(block)
                    digest.update(block)
                    entry["sha256"] = digest.hexdigest()
                    ledger.persist()
                    require(entry["bytes"] <= maximum, "response-size")
                    if kind == "artifact":
                        require(ledger.data["historical_transfer_bytes"] + entry["bytes"] <= ledger.data["transfer_cap"], "transfer-cap")
                    if sink is not None:
                        sink.write(block)
                    else:
                        raw.extend(block)
        entry.update(state="received", finished_at=now(), sha256=digest.hexdigest())
        ledger.persist()
        return bytes(raw), entry
    except BaseException as exc:
        entry.update(state="failed", finished_at=now(), error=type(exc).__name__ + ":" + str(exc)[:300])
        ledger.persist()
        raise


def selected_members(path, spec=MEMBERS):
    selected = {}
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        require(len(members) <= 100000, "zip-member-count")
        for name, (output, size, digest) in spec.items():
            matches = [x for x in members if x.filename == name]
            require(len(matches) == 1, "metadata-member-count")
            member = matches[0]
            require(not member.is_dir() and not member.flag_bits & 1 and
                    stat.S_IFMT(member.external_attr >> 16) in (0, stat.S_IFREG) and
                    member.file_size == size and size <= 1 << 20, "metadata-member-shape")
            with archive.open(member) as stream:
                raw = stream.read(size + 1)
            require(len(raw) == size and sha(raw) == digest, "metadata-member-digest")
            raw.decode("utf-8", "strict")
            selected[output] = raw
    return selected


def recover_sdk(directory=HERE, scratch_parent=None, sdk=SDK, members=MEMBERS):
    scratch_parent = scratch_parent or directory.parent
    for output, _, _ in members.values():
        require(not (directory / output).exists() and not (directory / output).is_symlink(), "metadata-output-exists")
    ledger = Ledger(directory)
    scratch = None
    try:
        with tempfile.TemporaryDirectory(prefix=".t2t3-qualification-v1-", dir=scratch_parent) as name:
            scratch = Path(name)
            raw, metadata_entry = receive(ledger, "metadata", sdk["api"], 1 << 20, 15)
            metadata = json.loads(raw)
            matches = [x for x in metadata.get("urls", []) if x.get("filename") == sdk["name"]]
            require(len(matches) == 1, "publisher-count")
            item = matches[0]
            require(item.get("size") == sdk["bytes"] and item.get("digests", {}).get("sha256") == sdk["sha256"] and
                    item.get("url") == sdk["url"] and item.get("yanked") is False, "publisher-drift")
            metadata_entry["state"] = "verified"
            ledger.persist()
            path = scratch / "sdk.whl"
            with path.open("xb") as sink:
                _, artifact_entry = receive(ledger, "artifact", sdk["url"], sdk["bytes"], 180, sink)
            require(path.stat().st_size == sdk["bytes"] and sha(path.read_bytes()) == sdk["sha256"], "sdk-digest")
            require(path.stat().st_size <= 32 << 20, "scratch-cap")
            artifact_entry["state"] = "verified"
            ledger.persist()
            selected = selected_members(path, members)
            for output, content in selected.items():
                with (directory / output).open("xb") as target:
                    target.write(content)
                    target.flush()
                    os.fsync(target.fileno())
                ledger.data["members"].append({"path": output, "bytes": len(content), "sha256": sha(content)})
            ledger.data["state"] = "metadata-recovered-review-pending"
    except BaseException as exc:
        ledger.data.update(state="terminal-failed", reason=type(exc).__name__ + ":" + str(exc)[:300])
        raise
    finally:
        ledger.data["scratch_removed"] = scratch is None or not scratch.exists()
        ledger.data["finished_at"] = now()
        ledger.persist()
    return ledger.data


def recover_sources(directory=HERE):
    ledger = SourceLedger(directory)
    try:
        for url in SOURCE_URLS:
            raw, entry = receive(ledger, "source", url, 1 << 20, 15)
            entry["text"] = raw.decode("utf-8", "strict")
            ledger.persist()
        ledger.data["source_phase"]["state"] = "received-review-pending"
    except BaseException as exc:
        ledger.data["source_phase"].update(state="terminal-failed", error=type(exc).__name__ + ":" + str(exc)[:300])
        raise
    finally:
        ledger.data["source_phase"]["finished_at"] = now()
        ledger.persist()
    return ledger.data["source_phase"]


def inventory_request(directory=HERE):
    path = directory / "INVENTORY.json"
    require(path.is_file() and not path.is_symlink(), "inventory-path")
    raw = path.read_bytes()
    require(sha(raw) == INVENTORY_SHA, "inventory-drift")
    inventory = json.loads(raw)
    for name, digest in inventory["input_sha256"].items():
        require(sha((ROOT / name).read_bytes()) == digest, "inventory-input-drift:" + name)
    queries = inventory["queries"]
    require(1 <= len(queries) <= 1000, "query-count")
    payload = json.dumps({"queries": [x["query"] for x in queries]}, sort_keys=True, separators=(",", ":")).encode()
    require(len(payload) <= 256 << 10 and len(payload) == inventory["request_bytes"] and
            sha(payload) == inventory["request_sha256"], "request-drift")
    return inventory, payload


class AdvisoryLedger(Ledger):
    def __init__(self, directory, inventory, payload):
        self.directory = directory
        self.path = directory / "ADVISORIES.json"
        require(directory.is_dir() and not directory.is_symlink(), "output-directory")
        require(not self.path.exists() and not self.path.is_symlink(), "advisory-phase-already-attempted")
        self.data = {"schema": "tf00-qualification-advisories-v1", "state": "started",
                     "qualification": "not-qualified", "started_at": now(), "requests": [],
                     "inventory_sha256": INVENTORY_SHA, "request_sha256": sha(payload),
                     "request_bytes": len(payload), "query_count": len(inventory["queries"]),
                     "script_sha256": sha(Path(__file__).read_bytes()),
                     "prior_advisory_requests": 2, "prior_advisory_bytes": 4,
                     "allowed_ids": [], "query_results": [], "unresolved": []}
        with self.path.open("x", encoding="utf-8") as stream:
            json.dump(self.data, stream)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        self.identity = self.path.stat().st_ino

    def begin(self, kind, url):
        if kind == "batch":
            require(url == OSV_BATCH and not self.data["requests"], "batch-already-attempted-or-url")
        else:
            require(kind == "detail" and url.startswith(OSV_DETAIL) and
                    url[len(OSV_DETAIL):] in self.data["allowed_ids"], "unlisted-detail")
        require(not any(x["url"] == url for x in self.data["requests"]), "request-already-attempted")
        require(len(self.data["requests"]) < 14, "advisory-request-cap")
        maximum = 8 << 20 if kind == "batch" else 1 << 20
        require(4 + sum(x["bytes"] for x in self.data["requests"]) + maximum <= 16 << 20,
                "advisory-byte-budget")
        entry = {"kind": kind, "url": url, "method": "POST" if kind == "batch" else "GET",
                 "state": "attempted", "started_at": now(), "bytes": 0, "body_base64": ""}
        self.data["requests"].append(entry)
        self.persist()
        return entry

    def check_bytes(self):
        require(4 + sum(x["bytes"] for x in self.data["requests"]) <= 16 << 20, "advisory-byte-budget")


def open_advisory(url, payload, seconds):
    require((url == OSV_BATCH and payload is not None) or
            (url.startswith(OSV_DETAIL) and OSV_ID.fullmatch(url[len(OSV_DETAIL):]) and payload is None),
            "advisory-url-or-method")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    headers = {"User-Agent": "Veronica-static-metadata-assessment"}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    return opener.open(urllib.request.Request(url, data=payload, headers=headers), timeout=15)


def receive_advisory(ledger, kind, url, payload=None, limits=None, opener=None, parse_json=True):
    entry = ledger.begin(kind, url)
    maximum, seconds = limits or (((8 << 20), 30) if kind == "batch" else ((1 << 20), 15))
    raw = bytearray()
    try:
        with deadline(seconds) as end:
            with (opener or open_advisory)(url, payload, seconds) as response:
                require(response.status == 200 and response.geturl() == url, "response-status-or-url")
                while True:
                    require(time.monotonic() < end, "request-deadline")
                    block = response.read(min(65536, maximum - len(raw) + 1))
                    if not block:
                        break
                    raw.extend(block)
                    entry.update(bytes=len(raw), sha256=sha(raw), body_base64=base64.b64encode(raw).decode("ascii"))
                    ledger.persist()
                    require(len(raw) <= maximum, "advisory-response-size")
                    ledger.check_bytes()
        entry.update(state="received", finished_at=now(), sha256=sha(raw))
        ledger.persist()
        text = raw.decode("utf-8", "strict")
        return json.loads(text) if parse_json else text
    except BaseException as exc:
        entry.update(state="failed", finished_at=now(), error=type(exc).__name__ + ":" + str(exc)[:300])
        ledger.persist()
        raise


def query_advisories(directory=HERE):
    inventory, payload = inventory_request(directory)
    ledger = AdvisoryLedger(directory, inventory, payload)
    try:
        batch = receive_advisory(ledger, "batch", OSV_BATCH, payload)
        require(isinstance(batch, dict) and set(batch) == {"results"} and
                isinstance(batch["results"], list) and len(batch["results"]) == len(inventory["queries"]),
                "batch-result-count-or-shape")
        ids = set()
        for query, result in zip(inventory["queries"], batch["results"]):
            require(isinstance(result, dict) and not (set(result) - {"vulns", "next_page_token"}), "query-result-shape")
            vulns = result.get("vulns", [])
            require(isinstance(vulns, list), "vulnerability-list")
            for vuln in vulns:
                require(isinstance(vuln, dict) and isinstance(vuln.get("id"), str) and
                        OSV_ID.fullmatch(vuln["id"]) and isinstance(vuln.get("modified"), str), "vulnerability-shape")
                ids.add(vuln["id"])
            ledger.data["query_results"].append({"query_id": query["id"], "component_ids": query["component_ids"], "result": result})
            if result.get("next_page_token"):
                ledger.data["unresolved"].append("pagination:" + query["id"])
        ledger.data["allowed_ids"] = sorted(ids)
        ledger.persist()
        if len(ids) > 13:
            ledger.data["unresolved"].append("detail-count-exceeds-13:" + str(len(ids)))
        if ledger.data["unresolved"]:
            ledger.data["state"] = "terminal-incomplete"
        else:
            for identity in sorted(ids):
                record = receive_advisory(ledger, "detail", OSV_DETAIL + identity)
                require(isinstance(record, dict) and record.get("id") == identity and
                        isinstance(record.get("affected"), list), "detail-identity-or-shape")
            ledger.data["state"] = "received-review-pending"
    except BaseException as exc:
        ledger.data.update(state="terminal-failed", reason=type(exc).__name__ + ":" + str(exc)[:300])
        raise
    finally:
        ledger.data["finished_at"] = now()
        ledger.persist()
    return ledger.data


def license_request(inventory):
    systems = {"Go": "GO", "crates.io": "CARGO", "PyPI": "PYPI"}
    requests = []
    for entry in inventory["queries"]:
        query = entry["query"]
        if "package" not in query or query["package"] == {"ecosystem": "Go", "name": "stdlib"}:
            continue
        p = query["package"]
        requests.append({"versionKey": {"system": systems[p["ecosystem"]], "name": p["name"], "version": query["version"]}})
    payload = json.dumps({"requests": requests}, sort_keys=True, separators=(",", ":")).encode()
    require(len(requests) == 604 and len(payload) <= 256 << 10, "license-query-count-or-bytes")
    return requests, payload


class FollowupLedger(AdvisoryLedger):
    def __init__(self, directory, batch, payload):
        self.directory = directory
        self.path = directory / "FOLLOWUP.json"
        require(directory.is_dir() and not directory.is_symlink(), "output-directory")
        require(not self.path.exists() and not self.path.is_symlink(), "followup-already-attempted")
        self.data = {"schema": "tf00-qualification-followup-v1", "state": "started", "started_at": now(),
                     "qualification": "not-qualified", "inventory_sha256": INVENTORY_SHA,
                     "batch_sha256": ADVISORIES_SHA, "allowed_ids": batch["allowed_ids"],
                     "historical_advisory_requests": 3, "historical_advisory_bytes": 3334,
                     "historical_source_requests": 5, "historical_source_bytes": 152992,
                     "license_request_sha256": sha(payload), "license_request_bytes": len(payload),
                     "license_query_count": 604, "requests": [], "unresolved": [],
                     "data_attribution": "Open Source Insights / deps.dev; generated data CC-BY-4.0; https://deps.dev/",
                     "script_sha256": sha(Path(__file__).read_bytes())}
        with self.path.open("x", encoding="utf-8") as stream:
            json.dump(self.data, stream)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        self.identity = self.path.stat().st_ino

    def begin(self, kind, url):
        details = [x for x in self.data["requests"] if x["kind"] == "detail"]
        sources = [x for x in self.data["requests"] if x["kind"] != "detail"]
        require(not any(x["url"] == url for x in self.data["requests"]), "request-already-attempted")
        if kind == "detail":
            require(url.startswith(OSV_DETAIL) and url[len(OSV_DETAIL):] in self.data["allowed_ids"], "unlisted-detail")
            require(len(details) < 17 and not sources, "detail-request-cap-or-order")
            require(3334 + sum(x["bytes"] for x in details) + (1 << 20) <= 16 << 20, "advisory-byte-budget")
        else:
            require(len(details) == 17 and all(x.get("identity_verified") for x in details), "details-not-complete")
            require((kind == "source" and url in FOLLOWUP_SOURCES) or
                    (kind == "license" and url == LICENSE_BATCH and len(sources) == 2 and
                     all(x.get("text_verified") for x in sources)), "unlisted-source-or-order")
            maximum = (7 << 20) if kind == "license" else (1 << 20)
            require(5 + len(sources) < 12 and 152992 + sum(x["bytes"] for x in sources) + maximum <= 8 << 20,
                    "source-budget")
        entry = {"kind": kind, "url": url, "method": "POST" if kind == "license" else "GET",
                 "state": "attempted", "started_at": now(), "bytes": 0, "body_base64": ""}
        self.data["requests"].append(entry)
        self.persist()
        return entry

    def check_bytes(self):
        require(3334 + sum(x["bytes"] for x in self.data["requests"] if x["kind"] == "detail") <= 16 << 20,
                "advisory-byte-budget")
        require(152992 + sum(x["bytes"] for x in self.data["requests"] if x["kind"] != "detail") <= 8 << 20,
                "source-budget")


def open_followup(url, payload, seconds):
    if url.startswith(OSV_DETAIL):
        return open_advisory(url, payload, seconds)
    require((url in FOLLOWUP_SOURCES and payload is None) or (url == LICENSE_BATCH and payload is not None),
            "followup-url-or-method")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    headers = {"User-Agent": "Veronica-static-metadata-assessment"}
    if payload is not None:
        headers["Content-Type"] = "application/json"
    return opener.open(urllib.request.Request(url, data=payload, headers=headers), timeout=15)


def validate_licenses(response, requests):
    require(isinstance(response, dict) and isinstance(response.get("responses"), list), "license-response-shape")
    if "nextPageToken" in response:
        require(isinstance(response["nextPageToken"], str) and len(response["nextPageToken"].encode()) <= 4096 and
                all(ord(c) >= 32 for c in response["nextPageToken"]), "license-token-shape")
    expected = {json.dumps(x, sort_keys=True) for x in requests}
    seen, issues = set(), []
    if response.get("nextPageToken"):
        issues.append("license-pagination")
    for item in response["responses"]:
        require(isinstance(item, dict) and isinstance(item.get("request"), dict), "license-item-shape")
        key = json.dumps(item["request"], sort_keys=True)
        require(key in expected and key not in seen, "license-request-association")
        seen.add(key)
        version = item.get("version")
        if not version:
            issues.append("license-version-missing:" + key)
            continue
        require(isinstance(version, dict), "license-version-shape")
        if version.get("versionKey") != item["request"]["versionKey"]:
            issues.append("license-canonical-identity-drift:" + key)
        licenses = version.get("licenseDetails", [])
        if not isinstance(licenses, list) or not licenses or any(
                not isinstance(x, dict) or not isinstance(x.get("spdx"), str) or
                not x["spdx"] or x["spdx"] == "non-standard" for x in licenses):
            issues.append("license-unknown-or-nonstandard:" + key)
    issues.extend("license-response-missing:" + key for key in sorted(expected - seen))
    return issues


def followup(directory=HERE):
    inventory, _ = inventory_request(directory)
    raw = (directory / "ADVISORIES.json").read_bytes()
    require(sha(raw) == ADVISORIES_SHA, "batch-receipt-drift")
    batch = json.loads(raw)
    require(batch["state"] == "terminal-incomplete" and len(batch["allowed_ids"]) == 17 and
            len(set(batch["allowed_ids"])) == 17 and all(OSV_ID.fullmatch(x) for x in batch["allowed_ids"]),
            "batch-not-exact-followup-subject")
    requests, payload = license_request(inventory)
    ledger = FollowupLedger(directory, batch, payload)
    try:
        for identity in batch["allowed_ids"]:
            record = receive_advisory(ledger, "detail", OSV_DETAIL + identity, opener=open_followup)
            require(isinstance(record, dict) and record.get("id") == identity and
                    isinstance(record.get("affected"), list), "detail-identity-or-shape")
            ledger.data["requests"][-1]["identity_verified"] = True
            ledger.persist()
        for url in FOLLOWUP_SOURCES:
            text = receive_advisory(ledger, "source", url, opener=open_followup, parse_json=False)
            if url == FOLLOWUP_SOURCES[0]:
                original = json.loads((ROOT / "feasibility/tf00/t2_t3_prebuilt_recovery_v1/RESULT.md").read_text().split("```json\n")[1].split("\n```")[0])
                member = next(x for x in original["scan"][2]["manifest"] if x["path"] == "temporalio/bridge/Cargo.toml")
                require(len(text.encode()) == member["bytes"] and sha(text.encode()) == member["sha256"], "sdk-cargo-source-drift")
            ledger.data["requests"][-1]["text_verified"] = True
            ledger.persist()
        response = receive_advisory(ledger, "license", LICENSE_BATCH, payload,
                                    limits=(7 << 20, 30), opener=open_followup)
        ledger.data["unresolved"] = validate_licenses(response, requests)
        ledger.data["state"] = "received-with-gaps" if ledger.data["unresolved"] else "received-review-pending"
    except BaseException as exc:
        ledger.data.update(state="terminal-failed", reason=type(exc).__name__ + ":" + str(exc)[:300])
        raise
    finally:
        ledger.data["finished_at"] = now()
        ledger.persist()
    return ledger.data


class LicensePageLedger(AdvisoryLedger):
    def __init__(self, directory, seed_payload):
        self.directory = directory
        self.path = directory / "LICENSE_PAGES.json"
        require(directory.is_dir() and not directory.is_symlink(), "output-directory")
        require(not self.path.exists() and not self.path.is_symlink(), "license-pages-already-attempted")
        self.data = {"schema": "tf00-qualification-license-pages-v1", "state": "started", "started_at": now(),
                     "qualification": "not-qualified", "inventory_sha256": INVENTORY_SHA,
                     "followup_sha256": FOLLOWUP_SHA, "seed_payload_sha256": sha(seed_payload),
                     "historical_source_requests": 8, "historical_source_bytes": 264736,
                     "script_sha256": sha(Path(__file__).read_bytes()), "requests": [], "unresolved": [],
                     "data_attribution": "Open Source Insights / deps.dev; generated data CC-BY-4.0; https://deps.dev/"}
        with self.path.open("x", encoding="utf-8") as stream:
            json.dump(self.data, stream)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        self.identity = self.path.stat().st_ino
        self.next_token = None
        self.payload_sha = None

    def begin(self, kind, url):
        require(kind == "license-page" and url == LICENSE_BATCH, "license-page-url-or-kind")
        token = self.next_token
        require(isinstance(token, str) and 0 < len(token.encode()) <= 4096 and
                all(ord(c) >= 32 for c in token) and self.payload_sha, "license-page-token")
        require(not any(x["page_token"] == token for x in self.data["requests"]), "repeated-page-token")
        require(len(self.data["requests"]) < 6 and
                264736 + sum(x["bytes"] for x in self.data["requests"]) + (1 << 20) <= 8 << 20,
                "license-page-budget")
        entry = {"kind": kind, "url": url, "method": "POST", "state": "attempted", "started_at": now(),
                 "page_token": token, "request_sha256": self.payload_sha, "bytes": 0, "body_base64": ""}
        self.data["requests"].append(entry)
        self.persist()
        return entry

    def check_bytes(self):
        require(264736 + sum(x["bytes"] for x in self.data["requests"]) <= 8 << 20, "source-budget")


def license_pages(directory=HERE):
    inventory, _ = inventory_request(directory)
    requests, seed_payload = license_request(inventory)
    raw = (directory / "FOLLOWUP.json").read_bytes()
    require(sha(raw) == FOLLOWUP_SHA, "followup-receipt-drift")
    seed = json.loads(raw)
    require(seed["state"] == "received-with-gaps" and seed["license_request_sha256"] == sha(seed_payload),
            "license-seed-state-or-payload")
    response_raw = base64.b64decode(seed["requests"][-1]["body_base64"], validate=True)
    require(sha(response_raw) == seed["requests"][-1]["sha256"], "license-seed-response-drift")
    response = json.loads(response_raw)
    validate_licenses(response, requests)
    responses = list(response["responses"])
    seen = {json.dumps(x["request"], sort_keys=True) for x in responses}
    token = response.get("nextPageToken")
    require(token, "no-license-page-to-fetch")
    ledger = LicensePageLedger(directory, seed_payload)
    try:
        for _ in range(6):
            ledger.next_token = token
            payload = json.dumps({"requests": requests, "pageToken": token}, sort_keys=True, separators=(",", ":")).encode()
            require(len(payload) <= 256 << 10, "license-page-request-size")
            ledger.payload_sha = sha(payload)
            page = receive_advisory(ledger, "license-page", LICENSE_BATCH, payload,
                                    limits=(1 << 20, 15), opener=open_followup)
            validate_licenses(page, requests)
            for item in page["responses"]:
                key = json.dumps(item["request"], sort_keys=True)
                require(key not in seen, "duplicate-license-across-pages")
                seen.add(key)
                responses.append(item)
            require(len(responses) <= len(requests), "license-response-count")
            token = page.get("nextPageToken")
            if not token:
                break
        combined = {"responses": responses}
        if token:
            combined["nextPageToken"] = token
        ledger.data["unresolved"] = validate_licenses(combined, requests)
        ledger.data["received_version_count"] = len(responses)
        ledger.data["pagination_complete"] = not token and len(responses) == len(requests)
        ledger.data["state"] = "received-with-gaps" if ledger.data["unresolved"] else "received-review-pending"
    except BaseException as exc:
        ledger.data.update(state="terminal-failed", reason=type(exc).__name__ + ":" + str(exc)[:300])
        raise
    finally:
        ledger.data["finished_at"] = now()
        ledger.persist()
    return ledger.data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--recover-sdk", action="store_true")
    modes.add_argument("--sources", action="store_true")
    modes.add_argument("--advisories", action="store_true")
    modes.add_argument("--followup", action="store_true")
    modes.add_argument("--license-pages", action="store_true")
    args = parser.parse_args()
    for path, digest in INPUTS.items():
        require(sha((ROOT / path).read_bytes()) == digest, "input-drift:" + path)
    if args.recover_sdk:
        with cancellation():
            result = recover_sdk()
        print(json.dumps({"state": result["state"], "scratch_removed": result["scratch_removed"]}))
    elif args.sources:
        with cancellation():
            result = recover_sources()
        print(json.dumps({"source_state": result["state"]}))
    elif args.advisories:
        with cancellation():
            result = query_advisories()
        print(json.dumps({"advisory_state": result["state"], "ids": result["allowed_ids"]}))
    elif args.followup:
        with cancellation():
            result = followup()
        print(json.dumps({"followup_state": result["state"], "unresolved_count": len(result["unresolved"])}))
    elif args.license_pages:
        with cancellation():
            result = license_pages()
        print(json.dumps({"license_pages_state": result["state"], "unresolved_count": len(result["unresolved"]),
                          "received_version_count": result.get("received_version_count")}))
    else:
        print("offline-inputs-validated; no requests")


if __name__ == "__main__":
    main()
