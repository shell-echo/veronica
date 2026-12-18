package main

import (
	"bytes"
	"crypto/ed25519"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestCanonicalJSONMatchesPythonRules(t *testing.T) {
	// Must sort keys, omit spaces, keep Unicode & U+2028/U+2029 unescaped,
	// emit \b/\f like Python, and NOT escape < > &.
	obj := map[string]any{
		"z": "a<b&c>d 中文\b\f\u2028\u2029",
		"a": json.Number("8600"),
		"m": []any{true, false, nil},
	}
	var buf bytes.Buffer
	if err := writeCanonicalJSON(&buf, obj); err != nil {
		t.Fatalf("writeCanonicalJSON failed: %v", err)
	}
	want := "{\"a\":8600,\"m\":[true,false,null],\"z\":\"a<b&c>d 中文\\b\\f\u2028\u2029\"}"
	if got := buf.String(); got != want {
		t.Fatalf("canonical JSON mismatch:\n got: %s\nwant: %s", got, want)
	}
}

func TestCanonicalJSONConformanceVectors(t *testing.T) {
	// Conformance vectors covering control chars 0x00..0x1f, Unicode/CJK/emoji,
	// U+2028/U+2029, HTML chars, nested objects/arrays, negative/zero/large ints,
	// and strict decoding rejections (duplicate keys, trailing tokens, non-finite numbers, invalid UTF-8).
	vectors := []struct {
		name string
		obj  map[string]any
		want string
	}{
		{
			name: "control_chars_and_escapes",
			obj: map[string]any{
				"ctrl": "\x00\x01\x07\b\t\n\x0b\f\r\x1f",
				"q":    `"quoted"\slash`,
			},
			want: `{"ctrl":"\u0000\u0001\u0007\b\t\n\u000b\f\r\u001f","q":"\"quoted\"\\slash"}`,
		},
		{
			name: "unicode_key_order_and_html",
			obj: map[string]any{
				"β":    "emoji 🚀",
				"a":    "<tag>&value</tag>",
				"Z":    "upper-before-lower",
				"中文键":  "\u2028line\u2029sep",
			},
			want: "{\"Z\":\"upper-before-lower\",\"a\":\"<tag>&value</tag>\",\"β\":\"emoji 🚀\",\"中文键\":\"\u2028line\u2029sep\"}",
		},
		{
			name: "numbers_booleans_nested",
			obj: map[string]any{
				"neg":    json.Number("-9007199254740993"),
				"zero":   json.Number("0"),
				"neg0":   json.Number("-0"),
				"neg0f":  json.Number("-0.0"),
				"sci0":   json.Number("1e0"),
				"sci16":  json.Number("1e16"),
				"scim4":  json.Number("1e-4"),
				"scim5":  json.Number("1e-5"),
				"big":    json.Number("18446744073709551615"),
				"nested": map[string]any{"b": []any{nil, false, true}, "a": map[string]any{}},
			},
			want: `{"big":18446744073709551615,"neg":-9007199254740993,"neg0":0,"neg0f":-0.0,"nested":{"a":{},"b":[null,false,true]},"sci0":1.0,"sci16":1e+16,"scim4":0.0001,"scim5":1e-05,"zero":0}`,
		},
	}
	for _, tc := range vectors {
		var buf bytes.Buffer
		if err := writeCanonicalJSON(&buf, tc.obj); err != nil {
			t.Fatalf("%s: writeCanonicalJSON error: %v", tc.name, err)
		}
		if got := buf.String(); got != tc.want {
			t.Fatalf("%s: mismatch\n got: %s\nwant: %s", tc.name, got, tc.want)
		}
	}

	// Valid surrogate pair decoding (emoji 🚀 = \uD83D\uDE80) must succeed and canonicalize identically.
	dir := t.TempDir()
	validSurrogateFile := filepath.Join(dir, "valid_surrogate.json")
	if err := os.WriteFile(validSurrogateFile, []byte(`{"rocket":"\uD83D\uDE80","neg0":-0,"one":1e0}`), 0o600); err != nil {
		t.Fatalf("write valid_surrogate failed: %v", err)
	}
	parsedValid, err := readJSONObjectNoSymlink(validSurrogateFile)
	if err != nil {
		t.Fatalf("expected valid surrogate pair to parse, got %v", err)
	}
	var surBuf bytes.Buffer
	if err := writeCanonicalJSON(&surBuf, parsedValid); err != nil {
		t.Fatalf("writeCanonicalJSON failed: %v", err)
	}
	if got, want := surBuf.String(), `{"neg0":0,"one":1.0,"rocket":"🚀"}`; got != want {
		t.Fatalf("surrogate/number canonical mismatch:\n got: %s\nwant: %s", got, want)
	}

	// Strict decoding negative vectors.
	negatives := []struct {
		name    string
		raw     []byte
		wantErr string
	}{
		{"duplicate_key", []byte(`{"a":1,"a":2}`), "witness-duplicate-json-key"},
		{"nested_duplicate_key", []byte(`{"x":{"k":1,"k":2}}`), "witness-duplicate-json-key"},
		{"trailing_token", []byte(`{"a":1} 2`), "witness-trailing-json-tokens"},
		{"nan_token", []byte(`{"a":NaN}`), "witness-invalid-json"},
		{"infinity_token", []byte(`{"a":Infinity}`), "witness-invalid-json"},
		{"invalid_utf8", []byte{'"', 0xff, 0xfe, '"'}, "witness-invalid-utf8"},
		{"unpaired_high_surrogate", []byte(`{"s":"\ud800"}`), "witness-invalid-unicode-surrogate"},
		{"unpaired_low_surrogate", []byte(`{"s":"\udc00"}`), "witness-invalid-unicode-surrogate"},
		{"broken_surrogate_pair", []byte(`{"s":"\ud800\u0041"}`), "witness-invalid-unicode-surrogate"},
		{"top_level_array", []byte(`[1,2,3]`), "witness-json-must-be-object"},
		{"int_4301_digits_exceeded", []byte(`{"big_int":` + strings.Repeat("9", 4301) + `}`), "witness-json-integer-digits-exceeded"},
	}
	// Exact 4300-digit boundary MUST match Python 3.13 json.loads and be accepted cleanly.
	exact4300File := filepath.Join(dir, "int_4300_ok.json")
	exact4300Val := strings.Repeat("9", 4300)
	if err := os.WriteFile(exact4300File, []byte(`{"big_int":`+exact4300Val+`}`), 0o600); err != nil {
		t.Fatalf("write int_4300_ok failed: %v", err)
	}
	parsed4300, err := readJSONObjectNoSymlink(exact4300File)
	if err != nil {
		t.Fatalf("expected 4300-digit integer to parse, got %v", err)
	}
	var buf4300 bytes.Buffer
	if err := writeCanonicalJSON(&buf4300, parsed4300); err != nil {
		t.Fatalf("canonicalize 4300-digit integer failed: %v", err)
	}
	if buf4300.String() != `{"big_int":`+exact4300Val+`}` {
		t.Fatalf("4300-digit canonical mismatch")
	}
	for _, tc := range negatives {
		p := filepath.Join(dir, tc.name+".json")
		if err := os.WriteFile(p, tc.raw, 0o600); err != nil {
			t.Fatalf("%s: write failed: %v", tc.name, err)
		}
		if _, err := readJSONObjectNoSymlink(p); err == nil || !strings.Contains(err.Error(), tc.wantErr) {
			t.Fatalf("%s: expected error containing %q, got %v", tc.name, tc.wantErr, err)
		}
	}
}

func TestVerifyAgentAuditSnapshotPositiveAndNegative(t *testing.T) {
	sha := "sha256:" + strings.Repeat("a", 64)
	body := map[string]any{
		"format":    formatAgentAudit,
		"tenant_id": "tenant-go-test",
		"store_sha256s": map[string]any{
			"bp03_agent_grant.sqlite":        sha,
			"bp03r1_llm_usage_ledger.sqlite": sha,
			"bp01_agent_turn_log.sqlite":     sha,
		},
		"grant_count":          json.Number("1"),
		"active_grant_count":   json.Number("1"),
		"completed_turn_count": json.Number("2"),
		"failed_turn_count":    json.Number("0"),
		"total_tokens_used":    json.Number("42"),
		"maturity": map[string]any{
			"formal_contract_gate_passed":        false,
			"contract_issued":                    false,
			"application_dependency_lock_passed": false,
			"platform_integration_gate_passed":   false,
			"deployment_qualified":               false,
			"production_approved":                false,
			"original_parents_open":              json.Number("8600"),
			"r36_49_formal_status":               "not_executed",
		},
	}
	dig, err := canonicalDigest(body)
	if err != nil {
		t.Fatalf("canonicalDigest failed: %v", err)
	}
	snap := map[string]any{"agent_audit_snapshot_digest": dig}
	for k, v := range body {
		snap[k] = v
	}

	res, err := verifyAgentAuditSnapshot(snap)
	if err != nil {
		t.Fatalf("expected valid snapshot, got error: %v", err)
	}
	if res["verified"] != true || res["witness_language"] != "go" {
		t.Fatalf("unexpected verification result: %v", res)
	}

	// Tampering total_tokens_used must fail closed.
	snap["total_tokens_used"] = json.Number("0")
	if _, err := verifyAgentAuditSnapshot(snap); err == nil || !strings.Contains(err.Error(), "agent-audit-digest-tampered") {
		t.Fatalf("expected tamper rejection, got: %v", err)
	}

	// Dishonest maturity flag must fail closed even if digest is recomputed.
	body["maturity"].(map[string]any)["production_approved"] = true
	dishonestDig, _ := canonicalDigest(body)
	dishonest := map[string]any{"agent_audit_snapshot_digest": dishonestDig}
	for k, v := range body {
		dishonest[k] = v
	}
	if _, err := verifyAgentAuditSnapshot(dishonest); err == nil || !strings.Contains(err.Error(), "maturity-flag-not-false") {
		t.Fatalf("expected maturity rejection, got: %v", err)
	}

	// Extra injected maturity key must fail closed even if digest is recomputed (P2-3).
	body["maturity"].(map[string]any)["production_approved"] = false
	body["maturity"].(map[string]any)["extra_claim"] = true
	extraDig, _ := canonicalDigest(body)
	extraMat := map[string]any{"agent_audit_snapshot_digest": extraDig}
	for k, v := range body {
		extraMat[k] = v
	}
	if _, err := verifyAgentAuditSnapshot(extraMat); err == nil || !strings.Contains(err.Error(), "maturity-extra-keys-rejected") {
		t.Fatalf("expected extra maturity key rejection, got: %v", err)
	}
}

func TestVerifyModuleAndWorkOrderEdgeCasesAndTrailingTokens(t *testing.T) {
	sha := "sha256:" + strings.Repeat("b", 64)
	baseMat := map[string]any{
		"formal_contract_gate_passed":        false,
		"application_dependency_lock_passed": false,
		"platform_integration_gate_passed":   false,
		"deployment_qualified":               false,
		"production_approved":                false,
		"original_parents_open":              json.Number("8600"),
		"r36_49_formal_status":               "not_executed",
	}

	// 1. Module audit snapshot missing pointer_index_sha256 key must fail closed (P2-2).
	modBody := map[string]any{
		"format":            formatModuleAudit,
		"tenant_id":         "tenant-m",
		"principal_id":      "principal-m",
		"bp02_store_sha256": sha,
		"module_count":      json.Number("0"),
		"modules":           []any{},
		"maturity":          baseMat,
	}
	modDig, _ := canonicalDigest(modBody)
	modSnap := map[string]any{"module_audit_snapshot_digest": modDig}
	for k, v := range modBody {
		modSnap[k] = v
	}
	if _, err := verifyModuleAuditSnapshot(modSnap); err == nil || !strings.Contains(err.Error(), "module-audit-snapshot-pointer-digest-invalid") {
		t.Fatalf("expected missing pointer_index_sha256 rejection, got: %v", err)
	}

	// 2. Workorder audit snapshot with forged store name must fail closed (P2-1).
	forgedStores := map[string]any{}
	for i, fn := range workOrderStoreFilenames {
		if i == 0 {
			forgedStores["forged_store.sqlite"] = sha
		} else {
			forgedStores[fn] = sha
		}
	}
	ownerDig, _ := canonicalDigest(map[string]any{
		"format":        "veronica-workorder-owner-v1",
		"tenant_id":     "tenant-w",
		"principal_id":  "principal-w",
		"work_order_id": "wo-1",
	})
	woBody := map[string]any{
		"format":               formatWorkOrderAudit,
		"tenant_id":            "tenant-w",
		"principal_id":         "principal-w",
		"work_order_id":        "wo-1",
		"owner_digest":         ownerDig,
		"observation_digest":   sha,
		"sqlite_store_count":   json.Number("17"),
		"sqlite_store_digests": forgedStores,
		"maturity":             baseMat,
	}
	woDig, _ := canonicalDigest(woBody)
	woSnap := map[string]any{"audit_snapshot_digest": woDig}
	for k, v := range woBody {
		woSnap[k] = v
	}
	if _, err := verifyWorkOrderAuditSnapshot(woSnap); err == nil || !strings.Contains(err.Error(), "audit-snapshot-sqlite-stores-invalid") {
		t.Fatalf("expected forged store name rejection, got: %v", err)
	}

	// 3. Trailing JSON tokens rejected by CLI.
	dir := t.TempDir()
	trailingFile := filepath.Join(dir, "trailing.json")
	if err := os.WriteFile(trailingFile, []byte(`{}{}`), 0o600); err != nil {
		t.Fatalf("write failed: %v", err)
	}
	var out, errBuf bytes.Buffer
	rc := runCLI([]string{"verify-agent-audit", trailingFile}, &out, &errBuf)
	if rc == 0 || !strings.Contains(errBuf.String(), "witness-trailing-json-tokens") {
		t.Fatalf("expected trailing token rejection, rc=%d stderr=%q", rc, errBuf.String())
	}
}

func TestVerifyHandoffPacketAndGateSubmissionNegatives(t *testing.T) {
	// Dishonest handoff packet (ready_for_formal_gate=true) must fail even with valid digest.
	hpBody := map[string]any{
		"format": formatHandoffPacket,
		"maturity": map[string]any{
			"ready_for_formal_gate":              true,
			"formal_contract_gate_passed":        false,
			"contract_issued":                    false,
			"application_dependency_lock_passed": false,
			"platform_integration_gate_passed":   false,
			"deployment_qualified":               false,
			"production_approved":                false,
			"original_parents_open":              json.Number("8600"),
			"r36_49_formal_status":               "not_executed",
		},
	}
	hpDig, _ := canonicalDigest(hpBody)
	hp := map[string]any{"handoff_packet_digest": hpDig}
	for k, v := range hpBody {
		hp[k] = v
	}
	if _, err := verifyHandoffPacket(hp); err == nil || !strings.Contains(err.Error(), "handoff-packet-maturity-flag-invalid:ready_for_formal_gate") {
		t.Fatalf("expected dishonest handoff rejection, got: %v", err)
	}

	// Gate submission bundle with nonzero runtime_dependency_count must fail closed.
	sha := "sha256:" + strings.Repeat("c", 64)
	subBody := map[string]any{
		"format":             formatGateSubmission,
		"blueprint_revision": "r36",
		"blueprint_digest":   sha,
		"manifest_digest":    sha,
		"dependency_lock_baseline": map[string]any{
			"lock_baseline_digest":     sha,
			"pyproject_sha256":         sha,
			"lock_file_sha256":         sha,
			"runtime_dependency_count": json.Number("1"),
			"locked_wheel_count":       json.Number("9"),
		},
		"runtime_candidate_lock": map[string]any{
			"runtime_lock_sha256":         sha,
			"runtime_lock_summary_digest": sha,
			"lock_status":                 "candidate_locked_pending_gate",
		},
		"external_target_env_handoff": nil,
		"external_a2_docker_evidence": nil,
		"signoff_checklist": map[string]any{
			"c7_contract_artifact_gate": map[string]any{
				"status":                    "pending_independent_signoff",
				"formal_gate_passed":        false,
				"contract_issued":           false,
				"external_handoff_attached": false,
				"explicit_blockers": []any{
					"original_parents_open:8600",
					"r36_new_architecture_requirements_unexecuted:49",
					"target_environment_evidence_missing",
				},
			},
			"application_dependency_lock_gate": map[string]any{
				"status":                             "pending_independent_signoff",
				"application_dependency_lock_passed": false,
				"external_a2_docker_attached":        false,
			},
		},
		"maturity": map[string]any{
			"formal_contract_gate_passed":        false,
			"contract_issued":                    false,
			"application_dependency_lock_passed": false,
			"platform_integration_gate_passed":   false,
			"deployment_qualified":               false,
			"production_approved":                false,
			"original_parents_open":              json.Number("8600"),
			"r36_49_formal_status":               "not_executed",
		},
	}
	subDig, _ := canonicalDigest(subBody)
	sub := map[string]any{"submission_bundle_digest": subDig}
	for k, v := range subBody {
		sub[k] = v
	}
	if _, err := verifyGateSubmissionBundle(sub); err == nil || !strings.Contains(err.Error(), "submission-bundle-unlocked-runtime-deps") {
		t.Fatalf("expected unlocked runtime dep rejection, got: %v", err)
	}

	// Embedded A2 Docker report digest tamper must fail closed (CT682 P3-3).
	subBody["dependency_lock_baseline"].(map[string]any)["runtime_dependency_count"] = json.Number("0")
	a2Tampered := map[string]any{
		"verified":                     true,
		"platform":                     "linux/arm64",
		"readonly_rootfs_verified":     true,
		"ed25519_auth_verified":        true,
		"body_limit_413_verified":      true,
		"sigkill_recovery_verified":    true,
		"audit_snapshot_digest":        sha,
		"module_audit_snapshot_digest": sha,
		"a2_docker_report_digest":      "sha256:" + strings.Repeat("f", 64),
	}
	subBody["external_a2_docker_evidence"] = a2Tampered
	subBody["signoff_checklist"].(map[string]any)["application_dependency_lock_gate"].(map[string]any)["external_a2_docker_attached"] = true
	a2SubDig, _ := canonicalDigest(subBody)
	a2Sub := map[string]any{"submission_bundle_digest": a2SubDig}
	for k, v := range subBody {
		a2Sub[k] = v
	}
	if _, err := verifyGateSubmissionBundle(a2Sub); err == nil || !strings.Contains(err.Error(), "submission-bundle-a2-docker-digest-tampered") {
		t.Fatalf("expected embedded A2 docker tamper rejection, got: %v", err)
	}

	// Checklist attachment-flag mismatch must fail closed even with valid outer digest (CT682 P3-3).
	subBody["external_a2_docker_evidence"] = nil
	mismatchDig, _ := canonicalDigest(subBody)
	mismatchSub := map[string]any{"submission_bundle_digest": mismatchDig}
	for k, v := range subBody {
		mismatchSub[k] = v
	}
	if _, err := verifyGateSubmissionBundle(mismatchSub); err == nil || !strings.Contains(err.Error(), "submission-bundle-adl-checklist-violation") {
		t.Fatalf("expected checklist attachment mismatch rejection, got: %v", err)
	}
}

func TestSymlinkRejectedByCLI(t *testing.T) {
	dir := t.TempDir()
	realFile := filepath.Join(dir, "real.json")
	if err := os.WriteFile(realFile, []byte(`{}`), 0o600); err != nil {
		t.Fatalf("write failed: %v", err)
	}
	link := filepath.Join(dir, "link.json")
	if err := os.Symlink(realFile, link); err != nil {
		t.Fatalf("symlink failed: %v", err)
	}
	var out, errBuf bytes.Buffer
	rc := runCLI([]string{"verify-agent-audit", link}, &out, &errBuf)
	if rc == 0 || !strings.Contains(errBuf.String(), "witness-symlink-rejected") {
		t.Fatalf("expected symlink rejection, rc=%d stderr=%q", rc, errBuf.String())
	}
}

func TestVerifyA3ContainerStackPositiveAndNegative(t *testing.T) {
	sha := "sha256:" + strings.Repeat("a", 64)
	makeLiveBody := func() map[string]any {
		return map[string]any{
			"format":                         formatA3ContainerStack,
			"blueprint_revision":             "veronica-blueprint-kernel-v1-revision-0036",
			"mode":                           "live_a3_container_stack",
			"verified":                       true,
			"contracts_verified":             true,
			"lock_package_count":             json.Number("14"),
			"postgres_backend_verified":      true,
			"ed25519_auth_verified":          true,
			"unsigned_rejected_401":          true,
			"cross_tenant_rejected_403":      true,
			"read_only_rootfs_verified":      true,
			"sigkill_cold_recovery_verified": true,
			"agent_audit_snapshot_digest":    sha,
			"contract_digests": map[string]any{
				"compose_a3_sha256":           sha,
				"dockerfile_a3_sha256":        sha,
				"dockerignore_a3_sha256":      sha,
				"requirements_a3_lock_sha256": sha,
				"runtime_lock_summary_digest": sha,
			},
			"maturity": map[string]any{
				"formal_contract_gate_passed":        false,
				"application_dependency_lock_passed": false,
				"platform_integration_gate_passed":   false,
				"deployment_qualified":               false,
				"production_approved":                false,
				"original_parents_open":              json.Number("8600"),
				"r36_49_formal_status":               "not_executed",
			},
		}
	}
	seal := func(body map[string]any) map[string]any {
		d, err := canonicalDigest(body)
		if err != nil {
			t.Fatalf("digest failed: %v", err)
		}
		out := map[string]any{"a3_container_stack_digest": d}
		for k, v := range body {
			out[k] = v
		}
		return out
	}

	// Positive live mode
	liveRes, err := verifyA3ContainerStackReport(seal(makeLiveBody()))
	if err != nil || liveRes["verified"] != true || liveRes["mode"] != "live_a3_container_stack" {
		t.Fatalf("expected valid live A3 report, got res=%v err=%v", liveRes, err)
	}

	// Positive contracts_only mode
	contractsBody := map[string]any{
		"format":             formatA3ContainerStack,
		"blueprint_revision": "veronica-blueprint-kernel-v1-revision-0036",
		"mode":               "contracts_only",
		"verified":           true,
		"contracts_verified": true,
		"lock_package_count": json.Number("14"),
		"contract_digests":   makeLiveBody()["contract_digests"],
		"maturity":           makeLiveBody()["maturity"],
	}
	contractsRes, err := verifyA3ContainerStackReport(seal(contractsBody))
	if err != nil || contractsRes["verified"] != true || contractsRes["mode"] != "contracts_only" {
		t.Fatalf("expected valid contracts_only A3 report, got res=%v err=%v", contractsRes, err)
	}

	// Negative: extra injected key inside maturity (even with rehashed digest)
	badMatExtra := makeLiveBody()
	badMatExtra["maturity"].(map[string]any)["contract_issued"] = true
	if _, err := verifyA3ContainerStackReport(seal(badMatExtra)); err == nil || !strings.Contains(err.Error(), "maturity-extra-keys-rejected") {
		t.Fatalf("expected maturity-extra-keys-rejected, got: %v", err)
	}

	// Negative: tampered digest
	tampered := seal(makeLiveBody())
	tampered["a3_container_stack_digest"] = "sha256:" + strings.Repeat("0", 64)
	if _, err := verifyA3ContainerStackReport(tampered); err == nil || !strings.Contains(err.Error(), "a3-container-stack-digest-tampered") {
		t.Fatalf("expected digest tamper error, got: %v", err)
	}

	// Negative: sigkill_cold_recovery_verified=false (even with rehashed digest)
	badSigkill := makeLiveBody()
	badSigkill["sigkill_cold_recovery_verified"] = false
	if _, err := verifyA3ContainerStackReport(seal(badSigkill)); err == nil || !strings.Contains(err.Error(), "a3-container-stack-flag-invalid:sigkill_cold_recovery_verified") {
		t.Fatalf("expected sigkill flag rejection, got: %v", err)
	}

	// Negative: overclaimed maturity
	badMat := makeLiveBody()
	badMat["maturity"].(map[string]any)["production_approved"] = true
	if _, err := verifyA3ContainerStackReport(seal(badMat)); err == nil || !strings.Contains(err.Error(), "maturity") {
		t.Fatalf("expected maturity rejection, got: %v", err)
	}

	// Negative: wrong lock_package_count
	badCount := makeLiveBody()
	badCount["lock_package_count"] = json.Number("13")
	if _, err := verifyA3ContainerStackReport(seal(badCount)); err == nil || !strings.Contains(err.Error(), "a3-container-stack-lock-count-invalid") {
		t.Fatalf("expected lock count rejection, got: %v", err)
	}

	// Negative: extra unexpected key
	badKey := makeLiveBody()
	badKey["extra_field"] = true
	if _, err := verifyA3ContainerStackReport(seal(badKey)); err == nil || !strings.Contains(err.Error(), "a3-container-stack-keys-invalid") {
		t.Fatalf("expected extra key rejection, got: %v", err)
	}

	// Submission bundle with embedded live A3 container report (positive + tampered)
	subBody := map[string]any{
		"format":             formatGateSubmission,
		"blueprint_revision": "veronica-blueprint-kernel-v1-revision-0036",
		"blueprint_digest":   sha,
		"manifest_digest":    sha,
		"dependency_lock_baseline": map[string]any{
			"lock_baseline_digest":     sha,
			"pyproject_sha256":         sha,
			"lock_file_sha256":         sha,
			"runtime_dependency_count": json.Number("0"),
			"locked_wheel_count":       json.Number("9"),
		},
		"runtime_candidate_lock": map[string]any{
			"runtime_lock_sha256":         sha,
			"runtime_lock_summary_digest": sha,
			"lock_status":                 "candidate_locked_pending_gate",
		},
		"external_target_env_handoff":    nil,
		"external_a2_docker_evidence":    nil,
		"external_a3_container_evidence": seal(makeLiveBody()),
		"signoff_checklist": map[string]any{
			"c7_contract_artifact_gate": map[string]any{
				"status":                    "pending_independent_signoff",
				"formal_gate_passed":        false,
				"contract_issued":           false,
				"external_handoff_attached": false,
				"explicit_blockers": []any{
					"original_parents_open:8600",
					"r36_new_architecture_requirements_unexecuted:49",
					"target_environment_evidence_missing",
				},
			},
			"application_dependency_lock_gate": map[string]any{
				"status":                             "pending_independent_signoff",
				"application_dependency_lock_passed": false,
				"external_a2_docker_attached":        false,
				"external_a3_container_attached":     true,
			},
		},
		"maturity": map[string]any{
			"formal_contract_gate_passed":        false,
			"contract_issued":                    false,
			"application_dependency_lock_passed": false,
			"platform_integration_gate_passed":   false,
			"deployment_qualified":               false,
			"production_approved":                false,
			"original_parents_open":              json.Number("8600"),
			"r36_49_formal_status":               "not_executed",
		},
	}
	subDig, _ := canonicalDigest(subBody)
	subBundle := map[string]any{"submission_bundle_digest": subDig}
	for k, v := range subBody {
		subBundle[k] = v
	}
	subRes, err := verifyGateSubmissionBundle(subBundle)
	if err != nil || subRes["verified"] != true || subRes["external_a3_container_attached"] != true {
		t.Fatalf("expected valid A3 submission bundle, got res=%v err=%v", subRes, err)
	}
	subBody["signoff_checklist"].(map[string]any)["application_dependency_lock_gate"].(map[string]any)["external_a3_container_attached"] = false
	badSubDig, _ := canonicalDigest(subBody)
	badSub := map[string]any{"submission_bundle_digest": badSubDig}
	for k, v := range subBody {
		badSub[k] = v
	}
	if _, err := verifyGateSubmissionBundle(badSub); err == nil || !strings.Contains(err.Error(), "submission-bundle-adl-checklist-violation") {
		t.Fatalf("expected A3 checklist violation, got: %v", err)
	}
}

func TestVerifyC7BlockerClosureDossierPositiveAndNegative(t *testing.T) {
	sha := "sha256:" + strings.Repeat("b", 64)
	makeDossierBody := func(attached bool) map[string]any {
		var hpDig any = nil
		if attached {
			hpDig = sha
		}
		return map[string]any{
			"format":                   formatC7BlockerDossier,
			"decision_sequence":        "G1-A+G2-A",
			"target_environment_scope": targetEnvScopeA2,
			"blueprint_revision":       "veronica-blueprint-kernel-v1-revision-0036",
			"blueprint_digest":         sha,
			"manifest_digest":          sha,
			"canonical_package_count":  json.Number("31"),
			"blocker_b1_original_parents": map[string]any{
				"blocker_id":                       "original_parents_open:8600",
				"inventory_sha256":                 sha,
				"table_count":                      json.Number("13"),
				"unique_parents_total":             json.Number("8600"),
				"r36_named_parents_total":          json.Number("8600"),
				"unmapped_parents_total":           json.Number("0"),
				"formal_status":                    "open",
				"ready_for_independent_c7_signoff": true,
			},
			"blocker_b2_r36_49_requirements": map[string]any{
				"blocker_id":                       "r36_new_architecture_requirements_unexecuted:49",
				"coverage_map_sha256":              sha,
				"requirement_count":                json.Number("49"),
				"total_mapped_path_refs":           json.Number("97"),
				"unique_mapped_test_file_count":    json.Number("48"),
				"formal_status":                    "not_executed",
				"ready_for_independent_c7_signoff": true,
			},
			"blocker_b3_target_environment": map[string]any{
				"blocker_id":                       "target_environment_evidence_missing",
				"external_handoff_attached":        attached,
				"target_env_evidence_attached":     attached,
				"handoff_packet_digest":            hpDig,
				"formal_status":                    "not_executed",
				"ready_for_independent_c7_signoff": attached,
			},
			"maturity": map[string]any{
				"formal_contract_gate_passed":        false,
				"contract_issued":                    false,
				"application_dependency_lock_passed": false,
				"platform_integration_gate_passed":   false,
				"deployment_qualified":               false,
				"production_approved":                false,
				"original_parents_open":              json.Number("8600"),
				"r36_49_formal_status":               "not_executed",
			},
		}
	}
	seal := func(body map[string]any) map[string]any {
		d, err := canonicalDigest(body)
		if err != nil {
			t.Fatalf("digest failed: %v", err)
		}
		out := map[string]any{"c7_blocker_dossier_digest": d}
		for k, v := range body {
			out[k] = v
		}
		return out
	}

	// Positive with attached target-env handoff
	resAtt, err := verifyC7BlockerClosureDossier(seal(makeDossierBody(true)))
	if err != nil || resAtt["verified"] != true || resAtt["all_three_blockers_ready_for_signoff"] != true {
		t.Fatalf("expected attached dossier verified, got res=%v err=%v", resAtt, err)
	}
	// Positive without attached handoff
	resDet, err := verifyC7BlockerClosureDossier(seal(makeDossierBody(false)))
	if err != nil || resDet["verified"] != true || resDet["all_three_blockers_ready_for_signoff"] != false {
		t.Fatalf("expected detached dossier verified, got res=%v err=%v", resDet, err)
	}
	// Negative: B1 unmapped parents > 0
	badB1 := makeDossierBody(true)
	badB1["blocker_b1_original_parents"].(map[string]any)["unmapped_parents_total"] = json.Number("1")
	if _, err := verifyC7BlockerClosureDossier(seal(badB1)); err == nil || !strings.Contains(err.Error(), "c7-dossier-b1-invalid") {
		t.Fatalf("expected b1 rejection, got: %v", err)
	}
	// Negative: B2 requirement_count != 49
	badB2 := makeDossierBody(true)
	badB2["blocker_b2_r36_49_requirements"].(map[string]any)["requirement_count"] = json.Number("48")
	if _, err := verifyC7BlockerClosureDossier(seal(badB2)); err == nil || !strings.Contains(err.Error(), "c7-dossier-b2-invalid") {
		t.Fatalf("expected b2 rejection, got: %v", err)
	}
	// Negative: B3 claims ready when target_env_evidence_attached is false
	badB3 := makeDossierBody(true)
	badB3["blocker_b3_target_environment"].(map[string]any)["target_env_evidence_attached"] = false
	if _, err := verifyC7BlockerClosureDossier(seal(badB3)); err == nil || !strings.Contains(err.Error(), "c7-dossier-b3-handoff-invalid") {
		t.Fatalf("expected b3 mismatch rejection, got: %v", err)
	}
	// Negative: detached B3 has non-nil handoff_packet_digest
	badB3Det := makeDossierBody(false)
	badB3Det["blocker_b3_target_environment"].(map[string]any)["handoff_packet_digest"] = sha
	if _, err := verifyC7BlockerClosureDossier(seal(badB3Det)); err == nil || !strings.Contains(err.Error(), "c7-dossier-b3-handoff-invalid") {
		t.Fatalf("expected detached b3 digest rejection, got: %v", err)
	}
	// Negative: extra injected key inside maturity
	badMat := makeDossierBody(true)
	badMat["maturity"].(map[string]any)["extra_flag"] = false
	if _, err := verifyC7BlockerClosureDossier(seal(badMat)); err == nil || !strings.Contains(err.Error(), "maturity-extra-keys-rejected") {
		t.Fatalf("expected extra maturity key rejection, got: %v", err)
	}
	// Negative: overclaimed maturity flag (formal_contract_gate_passed = true)
	badMatFlag := makeDossierBody(true)
	badMatFlag["maturity"].(map[string]any)["formal_contract_gate_passed"] = true
	if _, err := verifyC7BlockerClosureDossier(seal(badMatFlag)); err == nil || !strings.Contains(err.Error(), "maturity-flag-not-false:formal_contract_gate_passed") {
		t.Fatalf("expected dishonest maturity flag rejection, got: %v", err)
	}
	// Negative: missing top-level key and unexpected extra key in B1 (exercises hasExactKeys false branches)
	badMissingTop := makeDossierBody(true)
	delete(badMissingTop, "decision_sequence")
	if _, err := verifyC7BlockerClosureDossier(seal(badMissingTop)); err == nil || !strings.Contains(err.Error(), "c7-dossier-keys") {
		t.Fatalf("expected missing top-level key rejection, got: %v", err)
	}
	badExtraB1 := makeDossierBody(true)
	badExtraB1["blocker_b1_original_parents"].(map[string]any)["unexpected_key"] = true
	if _, err := verifyC7BlockerClosureDossier(seal(badExtraB1)); err == nil || !strings.Contains(err.Error(), "c7-dossier-b1-invalid") {
		t.Fatalf("expected extra B1 key rejection, got: %v", err)
	}
	// Negative: tampered digest
	tampered := seal(makeDossierBody(true))
	tampered["c7_blocker_dossier_digest"] = "sha256:" + strings.Repeat("0", 64)
	if _, err := verifyC7BlockerClosureDossier(tampered); err == nil || !strings.Contains(err.Error(), "c7-dossier-digest-tampered") {
		t.Fatalf("expected tamper rejection, got: %v", err)
	}
}

func TestVerifyKernelFreezeChainReport(t *testing.T) {
	shaA := "sha256:" + strings.Repeat("a", 64)
	shaB := "sha256:" + strings.Repeat("b", 64)
	shaC := "sha256:" + strings.Repeat("c", 64)
	shaD := "sha256:" + strings.Repeat("d", 64)
	shaE := "sha256:" + strings.Repeat("e", 64)
	shaF := "sha256:" + strings.Repeat("f", 64)

	makeMaturity := func() map[string]any {
		return map[string]any{
			"formal_contract_gate_passed":        false,
			"contract_issued":                    false,
			"application_dependency_lock_passed": false,
			"platform_integration_gate_passed":   false,
			"deployment_qualified":               false,
			"production_approved":                false,
			"original_parents_open":              json.Number("8600"),
			"r36_49_formal_status":               "not_executed",
		}
	}
	sealBaseline := func() map[string]any {
		body := map[string]any{
			"format":                        formatKernelBaseline,
			"blueprint_revision":            "veronica-blueprint-kernel-v1-revision-0036",
			"blueprint_digest":              shaA,
			"contract_manifest_digest":      shaB,
			"canonical_package_count":       json.Number("31"),
			"lock_baseline_digest":          shaC,
			"runtime_lock_digests":          map[string]any{"A2": shaD, "A3": shaE},
			"k8s_a3_contracts_digest":       shaF,
			"public_extension_targets":      []any{},
			"first_baseline_rule":           true,
			"supported_predecessor_digests": []any{},
			"supported_platforms":           []any{"darwin/arm64", "linux/amd64", "linux/arm64"},
			"maturity":                      makeMaturity(),
		}
		d, err := canonicalDigest(body)
		if err != nil {
			t.Fatalf("baseline digest failed: %v", err)
		}
		out := map[string]any{"kernel_baseline_digest": d}
		for k, v := range body {
			out[k] = v
		}
		return out
	}

	gateSpecs := [][2]string{
		{"ContractArtifactGate", "ContractRevision"},
		{"ApplicationDependencyLockGate", "ApplicationDependencyLockRevision"},
		{"ApplicationBaselineGate", "ApplicationBaselineRevision"},
		{"PlatformIntegrationGate", "PlatformIntegrationRevision"},
		{"ExtensionFreezeGate", "ExtensionQualificationSubjectRevision"},
		{"ReliabilityGate", "KernelBaselineRevision"},
		{"SecurityGate", "KernelBaselineRevision"},
		{"CompatibilityEvolutionGate", "KernelBaselineRevision"},
		{"KernelFreezeGate", "KernelBaselineRevision"},
	}

	makeChain := func(allPassed bool) map[string]any {
		kb := sealBaseline()
		evals := make([]any, 0, len(gateSpecs))
		missing := []any{}
		for i, gs := range gateSpecs {
			if allPassed {
				dig := "sha256:" + strings.Repeat(fmt.Sprintf("%x", i+1), 64)
				evals = append(evals, map[string]any{
					"gate_name":          gs[0],
					"subject_branch":     gs[1],
					"status":             "passed",
					"active_passed":      true,
					"reason":             "ok",
					"gate_result_digest": dig,
				})
			} else {
				evals = append(evals, map[string]any{
					"gate_name":          gs[0],
					"subject_branch":     gs[1],
					"status":             "missing",
					"active_passed":      false,
					"reason":             "gate-result-missing",
					"gate_result_digest": "",
				})
				if i < 8 {
					missing = append(missing, gs[0])
				}
			}
		}
		passedCnt := json.Number("0")
		if allPassed {
			passedCnt = json.Number("8")
		}
		body := map[string]any{
			"format":                               formatKernelFreezeChain,
			"as_of_utc":                            "2026-12-15T12:00:00Z",
			"kernel_baseline":                      kb,
			"gate_evaluations":                     evals,
			"passed_predecessor_count":             passedCnt,
			"missing_predecessor_gates":            missing,
			"failing_or_invalid_predecessor_gates": []any{},
			"all_eight_predecessors_passed":        allPassed,
			"kernel_freeze_gate_passed":            allPassed,
			"eligible_for_freeze_decision":         allPassed,
			"public_activation_created":            false,
			"production_approved":                  false,
			"maturity":                             makeMaturity(),
		}
		d, err := canonicalDigest(body)
		if err != nil {
			t.Fatalf("chain digest failed: %v", err)
		}
		out := map[string]any{"chain_evaluation_digest": d}
		for k, v := range body {
			out[k] = v
		}
		return out
	}

	resign := func(doc map[string]any) map[string]any {
		body := bodyWithoutKey(doc, "chain_evaluation_digest")
		d, err := canonicalDigest(body)
		if err != nil {
			t.Fatalf("resign failed: %v", err)
		}
		body["chain_evaluation_digest"] = d
		return body
	}

	// Positive: 0/8 missing (default honest repo) and 8+1 full eligible chain
	res0, err := verifyKernelFreezeChainReport(makeChain(false))
	if err != nil || res0["verified"] != true || res0["eligible_for_freeze_decision"] != false {
		t.Fatalf("expected 0/8 chain verified, got res=%v err=%v", res0, err)
	}
	res8, err := verifyKernelFreezeChainReport(makeChain(true))
	if err != nil || res8["verified"] != true || res8["eligible_for_freeze_decision"] != true || res8["public_activation_created"] != false {
		t.Fatalf("expected 8+1 chain verified, got res=%v err=%v", res8, err)
	}

	// Negative: forged public_activation_created = true
	badPub := makeChain(true)
	badPub["public_activation_created"] = true
	if _, err := verifyKernelFreezeChainReport(resign(badPub)); err == nil || !strings.Contains(err.Error(), "kernel-freeze-chain-public-activation-violation") {
		t.Fatalf("expected public activation rejection, got: %v", err)
	}

	// Negative: forged production_approved = true
	badProd := makeChain(true)
	badProd["production_approved"] = true
	if _, err := verifyKernelFreezeChainReport(resign(badProd)); err == nil || !strings.Contains(err.Error(), "kernel-freeze-chain-production-approved-violation") {
		t.Fatalf("expected production approval rejection, got: %v", err)
	}

	// Negative: duplicate gate_result_digest across two gates
	badDup := makeChain(true)
	evalsDup := badDup["gate_evaluations"].([]any)
	evalsDup[1].(map[string]any)["gate_result_digest"] = evalsDup[0].(map[string]any)["gate_result_digest"]
	if _, err := verifyKernelFreezeChainReport(resign(badDup)); err == nil || !strings.Contains(err.Error(), "kernel-freeze-eval-duplicate-digest") {
		t.Fatalf("expected duplicate digest rejection, got: %v", err)
	}

	// Negative: gate_result_digest borrowing kernel_baseline_digest
	badBorrow := makeChain(true)
	badBorrow["gate_evaluations"].([]any)[0].(map[string]any)["gate_result_digest"] = badBorrow["kernel_baseline"].(map[string]any)["kernel_baseline_digest"]
	if _, err := verifyKernelFreezeChainReport(resign(badBorrow)); err == nil || !strings.Contains(err.Error(), "kernel-freeze-eval-baseline-digest-borrowed") {
		t.Fatalf("expected borrowed baseline digest rejection, got: %v", err)
	}

	// Negative: contradictory passed status with non-ok reason
	badContra := makeChain(true)
	badContra["gate_evaluations"].([]any)[0].(map[string]any)["reason"] = "contradictory"
	badContra["gate_evaluations"].([]any)[0].(map[string]any)["active_passed"] = false
	if _, err := verifyKernelFreezeChainReport(resign(badContra)); err == nil || !strings.Contains(err.Error(), "kernel-freeze-eval-passed-consistency") {
		t.Fatalf("expected contradictory status rejection, got: %v", err)
	}

	// Negative: invalid calendar UTC date & proleptic year 0000 (matching Python datetime.MINYEAR == 1)
	for _, badTS := range []string{"2026-02-30T00:00:00Z", "0000-01-01T00:00:00Z"} {
		badDate := makeChain(false)
		badDate["as_of_utc"] = badTS
		if _, err := verifyKernelFreezeChainReport(resign(badDate)); err == nil || !strings.Contains(err.Error(), "chain-as-of-utc-invalid") {
			t.Fatalf("expected invalid calendar date rejection for %s, got: %v", badTS, err)
		}
	}

	// Negative: predecessor order violation
	badOrd := makeChain(true)
	ev0 := badOrd["gate_evaluations"].([]any)[0].(map[string]any)
	ev0["status"] = "missing"
	ev0["active_passed"] = false
	ev0["reason"] = "gate-result-missing"
	ev0["gate_result_digest"] = ""
	if _, err := verifyKernelFreezeChainReport(resign(badOrd)); err == nil || !strings.Contains(err.Error(), "kernel-freeze-eval-pred-order-violation") {
		t.Fatalf("expected predecessor order violation rejection, got: %v", err)
	}

	// Negative: non-passed status with reason=="ok", missing status with non-empty digest / wrong reason
	badNonPassOk := makeChain(false)
	badNonPassOk["gate_evaluations"].([]any)[0].(map[string]any)["status"] = "invalid"
	badNonPassOk["gate_evaluations"].([]any)[0].(map[string]any)["reason"] = "ok"
	badNonPassOk["gate_evaluations"].([]any)[0].(map[string]any)["gate_result_digest"] = shaA
	if _, err := verifyKernelFreezeChainReport(resign(badNonPassOk)); err == nil || !strings.Contains(err.Error(), "kernel-freeze-eval-nonpassed-consistency") {
		t.Fatalf("expected nonpassed ok rejection, got: %v", err)
	}

	badMissingDig := makeChain(false)
	badMissingDig["gate_evaluations"].([]any)[0].(map[string]any)["gate_result_digest"] = shaA
	if _, err := verifyKernelFreezeChainReport(resign(badMissingDig)); err == nil || !strings.Contains(err.Error(), "kernel-freeze-eval-missing-digest") {
		t.Fatalf("expected missing non-empty digest rejection, got: %v", err)
	}

	badMissingReason := makeChain(false)
	badMissingReason["gate_evaluations"].([]any)[0].(map[string]any)["reason"] = "other-reason"
	if _, err := verifyKernelFreezeChainReport(resign(badMissingReason)); err == nil || !strings.Contains(err.Error(), "kernel-freeze-eval-missing-reason") {
		t.Fatalf("expected missing wrong reason rejection, got: %v", err)
	}

	// Positive + negative summary list consistency with non-missing failing/revoked gate
	failingChain := makeChain(false)
	evFail0 := failingChain["gate_evaluations"].([]any)[0].(map[string]any)
	evFail0["status"] = "revoked"
	evFail0["reason"] = "gate-result-revoked"
	evFail0["gate_result_digest"] = shaA
	failingChain["missing_predecessor_gates"] = failingChain["missing_predecessor_gates"].([]any)[1:]
	failingChain["failing_or_invalid_predecessor_gates"] = []any{"ContractArtifactGate"}
	if resFail, err := verifyKernelFreezeChainReport(resign(failingChain)); err != nil || resFail["verified"] != true || resFail["eligible_for_freeze_decision"] != false {
		t.Fatalf("expected revoked-predecessor chain report verified, got res=%v err=%v", resFail, err)
	}
	badSummary := makeChain(false)
	badSummary["passed_predecessor_count"] = json.Number("1")
	if _, err := verifyKernelFreezeChainReport(resign(badSummary)); err == nil || !strings.Contains(err.Error(), "kernel-freeze-chain-passed-count") {
		t.Fatalf("expected summary count mismatch rejection, got: %v", err)
	}
	badFailList := resign(failingChain)
	badFailList["failing_or_invalid_predecessor_gates"] = []any{}
	if _, err := verifyKernelFreezeChainReport(resign(badFailList)); err == nil || !strings.Contains(err.Error(), "kernel-freeze-chain-failing-list") {
		t.Fatalf("expected failing list mismatch rejection, got: %v", err)
	}

	// Negative: verifyKernelBaselineRevision invariants (first_baseline_rule, self-cycle, unsorted/dup lists, runtime_locks, maturity, tamper)
	resignBaseline := func(kb map[string]any) map[string]any {
		body := bodyWithoutKey(kb, "kernel_baseline_digest")
		d, err := canonicalDigest(body)
		if err != nil {
			t.Fatalf("baseline resign failed: %v", err)
		}
		body["kernel_baseline_digest"] = d
		return body
	}
	kbFirstWithPred := sealBaseline()
	kbFirstWithPred["supported_predecessor_digests"] = []any{shaA}
	if _, err := verifyKernelBaselineRevision(resignBaseline(kbFirstWithPred)); err == nil || !strings.Contains(err.Error(), "kernel-baseline-first-rule-forbids-predecessors") {
		t.Fatalf("expected first-rule forbids predecessors, got: %v", err)
	}
	kbNonFirstEmpty := sealBaseline()
	kbNonFirstEmpty["first_baseline_rule"] = false
	if _, err := verifyKernelBaselineRevision(resignBaseline(kbNonFirstEmpty)); err == nil || !strings.Contains(err.Error(), "kernel-baseline-non-first-requires-predecessors") {
		t.Fatalf("expected non-first requires predecessors, got: %v", err)
	}
	kbSelfCycle := sealBaseline()
	kbSelfCycle["first_baseline_rule"] = false
	kbSelfCycle["supported_predecessor_digests"] = []any{kbSelfCycle["kernel_baseline_digest"]}
	if _, err := verifyKernelBaselineRevision(kbSelfCycle); err == nil || !strings.Contains(err.Error(), "kernel-baseline-self-predecessor-cycle") {
		t.Fatalf("expected self-predecessor cycle rejection, got: %v", err)
	}
	kbUnsorted := sealBaseline()
	kbUnsorted["supported_platforms"] = []any{"linux/amd64", "darwin/arm64"}
	if _, err := verifyKernelBaselineRevision(resignBaseline(kbUnsorted)); err == nil || !strings.Contains(err.Error(), "kernel-baseline-platforms") {
		t.Fatalf("expected unsorted platforms rejection, got: %v", err)
	}
	kbBadLocks := sealBaseline()
	kbBadLocks["runtime_lock_digests"] = map[string]any{"A2": shaD}
	if _, err := verifyKernelBaselineRevision(resignBaseline(kbBadLocks)); err == nil || !strings.Contains(err.Error(), "kernel-baseline-runtime-locks") {
		t.Fatalf("expected missing A3 runtime lock rejection, got: %v", err)
	}
	kbDishonest := sealBaseline()
	kbDishonest["maturity"].(map[string]any)["formal_contract_gate_passed"] = true
	if _, err := verifyKernelBaselineRevision(resignBaseline(kbDishonest)); err == nil || !strings.Contains(err.Error(), "maturity-flag-not-false:formal_contract_gate_passed") {
		t.Fatalf("expected dishonest baseline maturity rejection, got: %v", err)
	}
	kbTampered := sealBaseline()
	kbTampered["blueprint_revision"] = "tampered-rev"
	if _, err := verifyKernelBaselineRevision(kbTampered); err == nil || !strings.Contains(err.Error(), "kernel-baseline-digest-tampered") {
		t.Fatalf("expected baseline digest tamper rejection, got: %v", err)
	}

	// Negative: tampered chain_evaluation_digest
	badTamper := makeChain(false)
	badTamper["chain_evaluation_digest"] = "sha256:" + strings.Repeat("0", 64)
	if _, err := verifyKernelFreezeChainReport(badTamper); err == nil || !strings.Contains(err.Error(), "kernel-freeze-chain-digest-tampered") {
		t.Fatalf("expected tamper rejection, got: %v", err)
	}
}

func TestVerifyGateEvidenceBundlePositiveAndNegative(t *testing.T) {
	kbDigest := "sha256:" + strings.Repeat("a", 64)
	makeBody := func(gateName string, checkPrefix string) map[string]any {
		return map[string]any{
			"format":                 formatGateEvidence,
			"gate_name":              gateName,
			"subject_branch":         gateEvidenceSubjectBranch,
			"kernel_baseline_digest": kbDigest,
			"checks": []any{
				map[string]any{
					"check_id": checkPrefix + "-01",
					"domain":   "domain_one",
					"passed":   true,
					"detail":   "ok-1",
				},
				map[string]any{
					"check_id": checkPrefix + "-02",
					"domain":   "domain_two",
					"passed":   true,
					"detail":   "ok-2",
				},
			},
			"check_count":        json.Number("2"),
			"passed_count":       json.Number("2"),
			"failed_count":       json.Number("0"),
			"all_checks_passed":  true,
			"prototype_only":     true,
			"formal_gate_passed": false,
			"maturity": map[string]any{
				"formal_contract_gate_passed":        false,
				"contract_issued":                    false,
				"application_dependency_lock_passed": false,
				"platform_integration_gate_passed":   false,
				"deployment_qualified":               false,
				"production_approved":                false,
				"original_parents_open":              json.Number("8600"),
				"r36_49_formal_status":               "not_executed",
			},
		}
	}
	seal := func(body map[string]any) map[string]any {
		d, err := canonicalDigest(body)
		if err != nil {
			t.Fatalf("canonicalDigest failed: %v", err)
		}
		out := map[string]any{"evidence_digest": d}
		for k, v := range body {
			out[k] = v
		}
		return out
	}

	// Positive: all 3 supported gates + --expected-gate CLI roundtrip
	for _, tc := range []struct {
		gate   string
		prefix string
	}{
		{"SecurityGate", "SEC"},
		{"ReliabilityGate", "REL"},
		{"CompatibilityEvolutionGate", "CMP"},
	} {
		doc := seal(makeBody(tc.gate, tc.prefix))
		res, err := verifyGateEvidenceBundle(doc, tc.gate, true)
		if err != nil || res["verified"] != true || res["gate_name"] != tc.gate || res["evidence_digest"] != doc["evidence_digest"] {
			t.Fatalf("expected valid %s bundle, got res=%v err=%v", tc.gate, res, err)
		}
	}

	// Cross-gate substitution and explicit empty expectedGate fail closed
	secDoc := seal(makeBody("SecurityGate", "SEC"))
	if _, err := verifyGateEvidenceBundle(secDoc, "ReliabilityGate", true); err == nil || !strings.Contains(err.Error(), "gate-evidence-gate-name-mismatch") {
		t.Fatalf("expected cross-gate mismatch rejection, got: %v", err)
	}
	if _, err := verifyGateEvidenceBundle(secDoc, "", true); err == nil || !strings.Contains(err.Error(), "gate-evidence-unsupported-expected-gate") {
		t.Fatalf("expected empty explicit expectedGate rejection, got: %v", err)
	}

	// Tampered detail fails digest verification
	tampered := seal(makeBody("SecurityGate", "SEC"))
	tampered["checks"].([]any)[0].(map[string]any)["detail"] = "tampered"
	if _, err := verifyGateEvidenceBundle(tampered, "", false); err == nil || !strings.Contains(err.Error(), "gate-evidence-digest-tampered") {
		t.Fatalf("expected digest tamper rejection, got: %v", err)
	}

	// Dishonest formal_gate_passed / prototype_only / maturity / extra key / dup check_id / count mismatch
	badFormal := makeBody("SecurityGate", "SEC")
	badFormal["formal_gate_passed"] = true
	if _, err := verifyGateEvidenceBundle(seal(badFormal), "", false); err == nil || !strings.Contains(err.Error(), "gate-evidence-formal-gate-must-be-false") {
		t.Fatalf("expected formal_gate_passed rejection, got: %v", err)
	}

	badProto := makeBody("SecurityGate", "SEC")
	badProto["prototype_only"] = false
	if _, err := verifyGateEvidenceBundle(seal(badProto), "", false); err == nil || !strings.Contains(err.Error(), "gate-evidence-prototype-only-must-be-true") {
		t.Fatalf("expected prototype_only rejection, got: %v", err)
	}

	badMat := makeBody("SecurityGate", "SEC")
	badMat["maturity"].(map[string]any)["production_approved"] = true
	if _, err := verifyGateEvidenceBundle(seal(badMat), "", false); err == nil || !strings.Contains(err.Error(), "maturity-flag-not-false:production_approved") {
		t.Fatalf("expected dishonest maturity rejection, got: %v", err)
	}

	badTopExtra := makeBody("SecurityGate", "SEC")
	badTopExtra["injected"] = "x"
	if _, err := verifyGateEvidenceBundle(seal(badTopExtra), "", false); err == nil || !strings.Contains(err.Error(), "gate-evidence-unexpected-or-missing-keys") {
		t.Fatalf("expected top-level extra key rejection, got: %v", err)
	}

	badCheckExtra := makeBody("SecurityGate", "SEC")
	badCheckExtra["checks"].([]any)[0].(map[string]any)["extra"] = true
	if _, err := verifyGateEvidenceBundle(seal(badCheckExtra), "", false); err == nil || !strings.Contains(err.Error(), "gate-evidence-check-entry-keys-invalid") {
		t.Fatalf("expected check-entry extra key rejection, got: %v", err)
	}

	badDup := makeBody("SecurityGate", "SEC")
	badDup["checks"].([]any)[1].(map[string]any)["check_id"] = "SEC-01"
	if _, err := verifyGateEvidenceBundle(seal(badDup), "", false); err == nil || !strings.Contains(err.Error(), "gate-evidence-duplicate-check-id:SEC-01") {
		t.Fatalf("expected duplicate check_id rejection, got: %v", err)
	}

	badCnt := makeBody("SecurityGate", "SEC")
	badCnt["check_count"] = json.Number("3")
	if _, err := verifyGateEvidenceBundle(seal(badCnt), "", false); err == nil || !strings.Contains(err.Error(), "gate-evidence-check-count-mismatch") {
		t.Fatalf("expected check_count mismatch rejection, got: %v", err)
	}

	// CLI: --expected-gate valid, mismatch, empty fail-closed, top/nested duplicate JSON keys, depth cap, invalid UTF-8
	dir := t.TempDir()
	var canonBuf bytes.Buffer
	if err := writeCanonicalJSON(&canonBuf, secDoc); err != nil {
		t.Fatalf("marshal failed: %v", err)
	}
	goodPath := filepath.Join(dir, "sec.json")
	if err := os.WriteFile(goodPath, canonBuf.Bytes(), 0o600); err != nil {
		t.Fatalf("write failed: %v", err)
	}
	var out, errBuf bytes.Buffer
	if rc := runCLI([]string{"verify-gate-evidence", "--expected-gate", "SecurityGate", goodPath}, &out, &errBuf); rc != 0 {
		t.Fatalf("expected CLI exit 0, rc=%d stderr=%q", rc, errBuf.String())
	}
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-gate-evidence", "--expected-gate", "ReliabilityGate", goodPath}, &out, &errBuf); rc == 0 || !strings.Contains(errBuf.String(), "gate-evidence-gate-name-mismatch") {
		t.Fatalf("expected CLI cross-gate rejection, rc=%d stderr=%q", rc, errBuf.String())
	}
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-gate-evidence", "--expected-gate", "", goodPath}, &out, &errBuf); rc == 0 || !strings.Contains(errBuf.String(), "gate-evidence-unsupported-expected-gate") {
		t.Fatalf("expected CLI empty --expected-gate rejection, rc=%d stderr=%q", rc, errBuf.String())
	}
	dupPath := filepath.Join(dir, "dup.json")
	dupContent := `{"formal_gate_passed":true,` + canonBuf.String()[1:]
	if err := os.WriteFile(dupPath, []byte(dupContent), 0o600); err != nil {
		t.Fatalf("write dup failed: %v", err)
	}
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-gate-evidence", dupPath}, &out, &errBuf); rc == 0 || !strings.Contains(errBuf.String(), "witness-duplicate-json-key:formal_gate_passed") {
		t.Fatalf("expected duplicate JSON key rejection, rc=%d stderr=%q", rc, errBuf.String())
	}
	nestedDupPath := filepath.Join(dir, "nested_dup.json")
	nestedDupContent := strings.Replace(canonBuf.String(), `"production_approved":false`, `"production_approved":true,"production_approved":false`, 1)
	if err := os.WriteFile(nestedDupPath, []byte(nestedDupContent), 0o600); err != nil {
		t.Fatalf("write nested dup failed: %v", err)
	}
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-gate-evidence", nestedDupPath}, &out, &errBuf); rc == 0 || !strings.Contains(errBuf.String(), "witness-duplicate-json-key:production_approved") {
		t.Fatalf("expected nested duplicate JSON key rejection, rc=%d stderr=%q", rc, errBuf.String())
	}
	deepPath := filepath.Join(dir, "deep.json")
	deepContent := strings.Repeat(`{"a":`, maxWitnessJSONDepth+2) + `1` + strings.Repeat(`}`, maxWitnessJSONDepth+2)
	if err := os.WriteFile(deepPath, []byte(deepContent), 0o600); err != nil {
		t.Fatalf("write deep failed: %v", err)
	}
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-gate-evidence", deepPath}, &out, &errBuf); rc == 0 || !strings.Contains(errBuf.String(), "witness-json-depth-exceeded") {
		t.Fatalf("expected depth overflow rejection, rc=%d stderr=%q", rc, errBuf.String())
	}
	badUTF8Path := filepath.Join(dir, "bad_utf8.json")
	if err := os.WriteFile(badUTF8Path, []byte("{\"k\":\"\xff\xfe\"}"), 0o600); err != nil {
		t.Fatalf("write bad utf8 failed: %v", err)
	}
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-gate-evidence", badUTF8Path}, &out, &errBuf); rc == 0 || !strings.Contains(errBuf.String(), "witness-invalid-utf8") {
		t.Fatalf("expected invalid utf8 rejection, rc=%d stderr=%q", rc, errBuf.String())
	}
}

func TestVerifyFreezeReadinessDossierPositiveAndNegative(t *testing.T) {
	shaA := "sha256:" + strings.Repeat("a", 64)
	shaB := "sha256:" + strings.Repeat("b", 64)
	shaC := "sha256:" + strings.Repeat("c", 64)
	shaD := "sha256:" + strings.Repeat("d", 64)
	shaE := "sha256:" + strings.Repeat("e", 64)
	shaF := "sha256:" + strings.Repeat("f", 64)
	sha1 := "sha256:" + strings.Repeat("1", 64)
	sha2 := "sha256:" + strings.Repeat("2", 64)
	sha3 := "sha256:" + strings.Repeat("3", 64)

	makeHonestMat := func() map[string]any {
		return map[string]any{
			"formal_contract_gate_passed":        false,
			"contract_issued":                    false,
			"application_dependency_lock_passed": false,
			"platform_integration_gate_passed":   false,
			"deployment_qualified":               false,
			"production_approved":                false,
			"original_parents_open":              json.Number("8600"),
			"r36_49_formal_status":               "not_executed",
		}
	}

	kbBody := map[string]any{
		"format":                        formatKernelBaseline,
		"blueprint_revision":            "veronica-blueprint-kernel-v1-revision-0036",
		"blueprint_digest":              shaA,
		"contract_manifest_digest":      shaB,
		"canonical_package_count":       json.Number("31"),
		"lock_baseline_digest":          shaC,
		"runtime_lock_digests":          map[string]any{"A2": shaD, "A3": shaE},
		"k8s_a3_contracts_digest":       shaF,
		"public_extension_targets":      []any{},
		"first_baseline_rule":           true,
		"supported_predecessor_digests": []any{},
		"supported_platforms":           []any{"darwin/arm64", "linux/amd64", "linux/arm64"},
		"maturity":                      makeHonestMat(),
	}
	kbDigest, err := canonicalDigest(kbBody)
	if err != nil {
		t.Fatalf("kb digest failed: %v", err)
	}
	kbDoc := map[string]any{"kernel_baseline_digest": kbDigest}
	for k, v := range kbBody {
		kbDoc[k] = v
	}

	makeDossierBody := func() map[string]any {
		cand := map[string]any{
			"SecurityGate": map[string]any{
				"format":                 formatGateEvidence,
				"gate_name":              "SecurityGate",
				"kernel_baseline_digest": kbDigest,
				"check_count":            json.Number("10"),
				"passed_count":           json.Number("10"),
				"failed_count":           json.Number("0"),
				"all_checks_passed":      true,
				"evidence_digest":        sha1,
				"prototype_only":         true,
				"formal_gate_passed":     false,
			},
			"ReliabilityGate": map[string]any{
				"format":                 formatGateEvidence,
				"gate_name":              "ReliabilityGate",
				"kernel_baseline_digest": kbDigest,
				"check_count":            json.Number("8"),
				"passed_count":           json.Number("8"),
				"failed_count":           json.Number("0"),
				"all_checks_passed":      true,
				"evidence_digest":        sha2,
				"prototype_only":         true,
				"formal_gate_passed":     false,
			},
			"CompatibilityEvolutionGate": map[string]any{
				"format":                 formatGateEvidence,
				"gate_name":              "CompatibilityEvolutionGate",
				"kernel_baseline_digest": kbDigest,
				"check_count":            json.Number("8"),
				"passed_count":           json.Number("8"),
				"failed_count":           json.Number("0"),
				"all_checks_passed":      true,
				"evidence_digest":        sha3,
				"prototype_only":         true,
				"formal_gate_passed":     false,
			},
		}
		evMap := map[string]string{
			"SecurityGate":               sha1,
			"ReliabilityGate":            sha2,
			"CompatibilityEvolutionGate": sha3,
		}
		matrix := make([]any, 0, len(r36GateCatalog))
		for _, spec := range r36GateCatalog {
			preds := make([]any, 0, len(spec.preds))
			for _, p := range spec.preds {
				preds = append(preds, p)
			}
			var bound any
			if b, ok := expectedBoundSubjectDigest(kbDoc, kbDigest, spec.name); ok {
				bound = b
			}
			var localEv any
			if d, ok := evMap[spec.name]; ok {
				localEv = d
			}
			matrix = append(matrix, map[string]any{
				"gate_name":                             spec.name,
				"subject_branch":                        spec.branch,
				"required_predecessors":                 preds,
				"bound_subject_digest":                  bound,
				"local_candidate_evidence_digest":       localEv,
				"formal_gate_status":                    "not_issued",
				"requires_independent_external_signoff": true,
			})
		}
		return map[string]any{
			"format":                         formatFreezeReadinessDossier,
			"kernel_baseline":                kbDoc,
			"candidate_gate_evidences":       cand,
			"eight_predecessor_gates_matrix": matrix,
			"candidate_evidence_gate_count":  json.Number("3"),
			"total_candidate_checks":         json.Number("26"),
			"passed_candidate_checks":        json.Number("26"),
			"all_candidate_evidence_passed":  true,
			"prototype_only":                 true,
			"formal_kernel_freeze_passed":    false,
			"public_activation_created":      false,
			"production_approved":            false,
			"maturity":                       makeHonestMat(),
		}
	}
	seal := func(body map[string]any) map[string]any {
		d, err := canonicalDigest(body)
		if err != nil {
			t.Fatalf("seal failed: %v", err)
		}
		out := map[string]any{"freeze_readiness_dossier_digest": d}
		for k, v := range body {
			out[k] = v
		}
		return out
	}

	// Positive
	good := seal(makeDossierBody())
	res, err := verifyFreezeReadinessDossier(good)
	if err != nil || res["verified"] != true || res["total_candidate_checks"] != int64(26) || res["formal_kernel_freeze_passed"] != false {
		t.Fatalf("expected valid freeze readiness dossier, got res=%v err=%v", res, err)
	}

	// Negative: tampered outer digest
	badDig := seal(makeDossierBody())
	badDig["freeze_readiness_dossier_digest"] = "sha256:" + strings.Repeat("0", 64)
	if _, err := verifyFreezeReadinessDossier(badDig); err == nil || !strings.Contains(err.Error(), "freeze-dossier-digest-tampered") {
		t.Fatalf("expected digest tamper rejection, got: %v", err)
	}

	// Negative: duplicate evidence_digest across distinct gates & self-cycle with kbDigest
	dupEv := makeDossierBody()
	dupEv["candidate_gate_evidences"].(map[string]any)["ReliabilityGate"].(map[string]any)["evidence_digest"] = sha1
	if _, err := verifyFreezeReadinessDossier(seal(dupEv)); err == nil || !strings.Contains(err.Error(), "freeze-dossier-duplicate-evidence-digest:ReliabilityGate") {
		t.Fatalf("expected duplicate evidence digest rejection, got: %v", err)
	}
	selfCyc := makeDossierBody()
	selfCyc["candidate_gate_evidences"].(map[string]any)["SecurityGate"].(map[string]any)["evidence_digest"] = kbDigest
	if _, err := verifyFreezeReadinessDossier(seal(selfCyc)); err == nil || !strings.Contains(err.Error(), "freeze-dossier-summary-digest-self-cycle:SecurityGate") {
		t.Fatalf("expected self-cycle digest rejection, got: %v", err)
	}

	// Negative: dishonest formal_kernel_freeze_passed / matrix formal_gate_status / matrix order / extra key / maturity
	badFreeze := makeDossierBody()
	badFreeze["formal_kernel_freeze_passed"] = true
	if _, err := verifyFreezeReadinessDossier(seal(badFreeze)); err == nil || !strings.Contains(err.Error(), "freeze-dossier-formal-freeze-must-be-false") {
		t.Fatalf("expected formal_kernel_freeze_passed rejection, got: %v", err)
	}
	badStatus := makeDossierBody()
	badStatus["eight_predecessor_gates_matrix"].([]any)[0].(map[string]any)["formal_gate_status"] = "passed"
	if _, err := verifyFreezeReadinessDossier(seal(badStatus)); err == nil || !strings.Contains(err.Error(), "freeze-dossier-matrix-formal-status-invalid") {
		t.Fatalf("expected matrix formal_gate_status rejection, got: %v", err)
	}
	badOrder := makeDossierBody()
	m := badOrder["eight_predecessor_gates_matrix"].([]any)
	m[0], m[1] = m[1], m[0]
	if _, err := verifyFreezeReadinessDossier(seal(badOrder)); err == nil || !strings.Contains(err.Error(), "freeze-dossier-matrix-order-invalid") {
		t.Fatalf("expected matrix order rejection, got: %v", err)
	}
	badExtra := makeDossierBody()
	badExtra["injected"] = 1
	if _, err := verifyFreezeReadinessDossier(seal(badExtra)); err == nil || !strings.Contains(err.Error(), "freeze-dossier-unexpected-or-missing-keys") {
		t.Fatalf("expected extra key rejection, got: %v", err)
	}
	badMat := makeDossierBody()
	badMat["maturity"].(map[string]any)["production_approved"] = true
	if _, err := verifyFreezeReadinessDossier(seal(badMat)); err == nil || !strings.Contains(err.Error(), "maturity-flag-not-false:production_approved") {
		t.Fatalf("expected dishonest maturity rejection, got: %v", err)
	}

	// Negative: int64 wraparound overflow in aggregated candidate checks rejected fail-closed
	badOverflow := makeDossierBody()
	secOv := badOverflow["candidate_gate_evidences"].(map[string]any)["SecurityGate"].(map[string]any)
	secOv["check_count"] = json.Number("9223372036854775807")
	secOv["passed_count"] = json.Number("9223372036854775807")
	badOverflow["total_candidate_checks"] = json.Number("-9223372036854775793")
	badOverflow["passed_candidate_checks"] = json.Number("-9223372036854775793")
	if _, err := verifyFreezeReadinessDossier(seal(badOverflow)); err == nil || !strings.Contains(err.Error(), "freeze-dossier-total-checks-overflow") {
		t.Fatalf("expected int64 overflow rejection, got: %v", err)
	}

	// CLI roundtrip, --expected-gate rejection (exit 2), and duplicate key rejection
	dir := t.TempDir()
	var buf bytes.Buffer
	if err := writeCanonicalJSON(&buf, good); err != nil {
		t.Fatalf("marshal failed: %v", err)
	}
	goodPath := filepath.Join(dir, "dossier.json")
	if err := os.WriteFile(goodPath, buf.Bytes(), 0o600); err != nil {
		t.Fatalf("write failed: %v", err)
	}
	var out, errBuf bytes.Buffer
	if rc := runCLI([]string{"verify-freeze-readiness-dossier", goodPath}, &out, &errBuf); rc != 0 {
		t.Fatalf("expected CLI exit 0, rc=%d stderr=%q", rc, errBuf.String())
	}
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-freeze-readiness-dossier", "--expected-gate", "SecurityGate", goodPath}, &out, &errBuf); rc != 2 {
		t.Fatalf("expected CLI exit 2 for --expected-gate on dossier command, rc=%d stderr=%q", rc, errBuf.String())
	}
	dupPath := filepath.Join(dir, "dup_dossier.json")
	if err := os.WriteFile(dupPath, []byte(`{"formal_kernel_freeze_passed":true,`+buf.String()[1:]), 0o600); err != nil {
		t.Fatalf("write dup failed: %v", err)
	}
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-freeze-readiness-dossier", dupPath}, &out, &errBuf); rc == 0 || !strings.Contains(errBuf.String(), "witness-duplicate-json-key:formal_kernel_freeze_passed") {
		t.Fatalf("expected CLI duplicate key rejection, rc=%d stderr=%q", rc, errBuf.String())
	}
}

func TestVerifySignedGateBundleEd25519PositiveAndNegative(t *testing.T) {
	makeSeed := func(idx byte) []byte {
		s := make([]byte, ed25519.SeedSize)
		for i := range s {
			s[i] = byte((int(idx)*19 + i) % 256)
		}
		return s
	}
	skContract := ed25519.NewKeyFromSeed(makeSeed(1))
	skPost := ed25519.NewKeyFromSeed(makeSeed(2))
	skOwner := ed25519.NewKeyFromSeed(makeSeed(3))

	shaA := "sha256:" + strings.Repeat("a", 64)
	shaB := "sha256:" + strings.Repeat("b", 64)
	shaC := "sha256:" + strings.Repeat("c", 64)
	shaD := "sha256:" + strings.Repeat("d", 64)
	shaE := "sha256:" + strings.Repeat("e", 64)
	shaF := "sha256:" + strings.Repeat("f", 64)

	makeMat := func() map[string]any {
		return map[string]any{
			"formal_contract_gate_passed":        false,
			"contract_issued":                    false,
			"application_dependency_lock_passed": false,
			"platform_integration_gate_passed":   false,
			"deployment_qualified":               false,
			"production_approved":                false,
			"original_parents_open":              json.Number("8600"),
			"r36_49_formal_status":               "not_executed",
		}
	}
	kbBody := map[string]any{
		"format":                        formatKernelBaseline,
		"blueprint_revision":            "veronica-blueprint-kernel-v1-revision-0036",
		"blueprint_digest":              shaA,
		"contract_manifest_digest":      shaB,
		"canonical_package_count":       json.Number("31"),
		"lock_baseline_digest":          shaC,
		"runtime_lock_digests":          map[string]any{"A2": shaD, "A3": shaE},
		"k8s_a3_contracts_digest":       shaF,
		"public_extension_targets":      []any{},
		"first_baseline_rule":           true,
		"supported_predecessor_digests": []any{},
		"supported_platforms":           []any{"darwin/arm64", "linux/amd64", "linux/arm64"},
		"maturity":                      makeMat(),
	}
	kbDigest, _ := canonicalDigest(kbBody)
	kb := map[string]any{"kernel_baseline_digest": kbDigest}
	for k, v := range kbBody {
		kb[k] = v
	}

	sealKeyring := func(keys map[string]any) map[string]any {
		body := map[string]any{"format": formatGateKeyring, "keys": keys}
		d, err := canonicalDigest(body)
		if err != nil {
			t.Fatalf("keyring digest failed: %v", err)
		}
		return map[string]any{"format": formatGateKeyring, "keys": keys, "keyring_digest": d}
	}
	kr := sealKeyring(map[string]any{
		"auth-contract-k1": map[string]any{
			"public_key_hex":   hex.EncodeToString(skContract.Public().(ed25519.PublicKey)),
			"issuer_authority": "veronica-contract-authority",
			"allowed_gates": []any{
				"ApplicationBaselineGate",
				"ApplicationDependencyLockGate",
				"ContractArtifactGate",
				"ExtensionFreezeGate",
				"PlatformIntegrationGate",
			},
			"revoked": false,
		},
		"auth-post-k1": map[string]any{
			"public_key_hex":   hex.EncodeToString(skPost.Public().(ed25519.PublicKey)),
			"issuer_authority": "veronica-assurance-authority",
			"allowed_gates": []any{
				"CompatibilityEvolutionGate",
				"ReliabilityGate",
				"SecurityGate",
			},
			"revoked": false,
		},
		"auth-owner-k1": map[string]any{
			"public_key_hex":   hex.EncodeToString(skOwner.Public().(ed25519.PublicKey)),
			"issuer_authority": "veronica-release-owner",
			"allowed_gates":    []any{"KernelFreezeGate"},
			"revoked":          false,
		},
	})

	subjMap := map[string]string{
		"ContractArtifactGate":          shaB,
		"ApplicationDependencyLockGate": shaC,
		"ApplicationBaselineGate":       "sha256:" + strings.Repeat("1", 64),
		"PlatformIntegrationGate":       "sha256:" + strings.Repeat("2", 64),
		"ExtensionFreezeGate":           "sha256:" + strings.Repeat("3", 64),
		"ReliabilityGate":               kbDigest,
		"SecurityGate":                  kbDigest,
		"CompatibilityEvolutionGate":    kbDigest,
		"KernelFreezeGate":              kbDigest,
	}
	type signerInfo struct {
		kid  string
		auth string
		sk   ed25519.PrivateKey
	}
	signers := map[string]signerInfo{
		"ContractArtifactGate":          {"auth-contract-k1", "veronica-contract-authority", skContract},
		"ApplicationDependencyLockGate": {"auth-contract-k1", "veronica-contract-authority", skContract},
		"ApplicationBaselineGate":       {"auth-contract-k1", "veronica-contract-authority", skContract},
		"PlatformIntegrationGate":       {"auth-contract-k1", "veronica-contract-authority", skContract},
		"ExtensionFreezeGate":           {"auth-contract-k1", "veronica-contract-authority", skContract},
		"ReliabilityGate":               {"auth-post-k1", "veronica-assurance-authority", skPost},
		"SecurityGate":                  {"auth-post-k1", "veronica-assurance-authority", skPost},
		"CompatibilityEvolutionGate":    {"auth-post-k1", "veronica-assurance-authority", skPost},
		"KernelFreezeGate":              {"auth-owner-k1", "veronica-release-owner", skOwner},
	}

	buildBundle := func() map[string]any {
		issuedDig := map[string]string{}
		entries := make([]any, 0, len(r36GateCatalog))
		evals := make([]any, 0, len(r36GateCatalog))
		for _, spec := range r36GateCatalog {
			si := signers[spec.name]
			preds := map[string]any{}
			for _, p := range spec.preds {
				preds[p] = issuedDig[p]
			}
			grBody := map[string]any{
				"format":                     formatGateResult,
				"gate_name":                  spec.name,
				"subject_branch":             spec.branch,
				"kernel_baseline_digest":     kbDigest,
				"subject_digest":             subjMap[spec.name],
				"applicability":              "required",
				"outcome":                    "passed",
				"issuer_authority":           si.auth,
				"evidence_manifest_digest":   "sha256:" + strings.Repeat("9", 64),
				"valid_from_utc":             "2026-12-01T00:00:00Z",
				"valid_until_utc":            "2027-01-01T00:00:00Z",
				"revoked":                    false,
				"predecessor_result_digests": preds,
				"public_extension_targets":   []any{},
			}
			grDig, err := canonicalDigest(grBody)
			if err != nil {
				t.Fatalf("gr digest failed: %v", err)
			}
			gr := map[string]any{"gate_result_digest": grDig}
			for k, v := range grBody {
				gr[k] = v
			}
			issuedDig[spec.name] = grDig
			msg := strings.Join([]string{gateSigDomainPrefix, si.kid, spec.name, kbDigest, grDig}, "\n")
			sig := ed25519.Sign(si.sk, []byte(msg))
			entries = append(entries, map[string]any{
				"format":              formatSignedGateResult,
				"gate_result":         gr,
				"issuer_key_id":       si.kid,
				"signature_algorithm": gateSigAlgorithm,
				"signature_hex":       hex.EncodeToString(sig),
			})
			evals = append(evals, map[string]any{
				"gate_name":          spec.name,
				"subject_branch":     spec.branch,
				"status":             "passed",
				"active_passed":      true,
				"reason":             "ok",
				"gate_result_digest": grDig,
			})
		}
		chainBody := map[string]any{
			"format":                               formatKernelFreezeChain,
			"as_of_utc":                            "2026-12-15T12:00:00Z",
			"kernel_baseline":                      kb,
			"gate_evaluations":                     evals,
			"passed_predecessor_count":             json.Number("8"),
			"missing_predecessor_gates":            []any{},
			"failing_or_invalid_predecessor_gates": []any{},
			"all_eight_predecessors_passed":        true,
			"kernel_freeze_gate_passed":            true,
			"eligible_for_freeze_decision":         true,
			"public_activation_created":            false,
			"production_approved":                  false,
			"maturity":                             makeMat(),
		}
		chainDig, _ := canonicalDigest(chainBody)
		chainDoc := map[string]any{"chain_evaluation_digest": chainDig}
		for k, v := range chainBody {
			chainDoc[k] = v
		}
		bundleBody := map[string]any{
			"format":                    formatSignedGateBundle,
			"as_of_utc":                 "2026-12-15T12:00:00Z",
			"kernel_baseline":           kb,
			"authority_keyring":         kr,
			"signed_gate_results":       entries,
			"chain_evaluation":          chainDoc,
			"signed_result_count":       json.Number("9"),
			"all_signatures_verified":   true,
			"public_activation_created": false,
			"production_approved":       false,
			"maturity":                  makeMat(),
		}
		bDig, _ := canonicalDigest(bundleBody)
		out := map[string]any{"signed_gate_bundle_digest": bDig}
		for k, v := range bundleBody {
			out[k] = v
		}
		return out
	}

	resign := func(b map[string]any) map[string]any {
		body := bodyWithoutKey(b, "signed_gate_bundle_digest")
		d, err := canonicalDigest(body)
		if err != nil {
			t.Fatalf("resign failed: %v", err)
		}
		body["signed_gate_bundle_digest"] = d
		return body
	}

	// Positive: full 8+1 real Ed25519 verification with external trusted keyring
	good := buildBundle()
	res, err := verifySignedGateBundle(good, kr)
	if err != nil || res["verified"] != true || res["eligible_for_freeze_decision"] != true || res["public_activation_created"] != false {
		t.Fatalf("expected valid signed bundle, got res=%v err=%v", res, err)
	}

	// Negative 1: 1-bit Ed25519 signature tamper rejected
	badSig := buildBundle()
	e0 := badSig["signed_gate_results"].([]any)[0].(map[string]any)
	origSig := e0["signature_hex"].(string)
	if origSig[0] == '0' {
		e0["signature_hex"] = "1" + origSig[1:]
	} else {
		e0["signature_hex"] = "0" + origSig[1:]
	}
	if _, err := verifySignedGateBundle(resign(badSig), kr); err == nil || !strings.Contains(err.Error(), "ed25519-signature-invalid") {
		t.Fatalf("expected ed25519-signature-invalid, got: %v", err)
	}

	// Negative 2: external trusted keyring mismatch (anti-self-signing)
	rogueKr := sealKeyring(map[string]any{
		"rogue-k1": map[string]any{
			"public_key_hex":   hex.EncodeToString(skOwner.Public().(ed25519.PublicKey)),
			"issuer_authority": "rogue",
			"allowed_gates":    []any{"KernelFreezeGate"},
			"revoked":          false,
		},
	})
	if _, err := verifySignedGateBundle(good, rogueKr); err == nil || !strings.Contains(err.Error(), "signed-bundle-keyring-mismatch") {
		t.Fatalf("expected keyring mismatch, got: %v", err)
	}

	// Negative 3: separation of duties (assurance key signing KernelFreezeGate)
	badSoD := buildBundle()
	eKF := badSoD["signed_gate_results"].([]any)[8].(map[string]any)
	eKF["issuer_key_id"] = "auth-post-k1"
	if _, err := verifySignedGateBundle(resign(badSoD), kr); err == nil || !strings.Contains(err.Error(), "signed-gate-key-not-authorized-for-gate:auth-post-k1:KernelFreezeGate") {
		t.Fatalf("expected separation of duties rejection, got: %v", err)
	}

	// Negative 4: chain_evaluation mismatch against signed_gate_results
	badChain := buildBundle()
	badChain["signed_gate_results"] = badChain["signed_gate_results"].([]any)[:8]
	badChain["signed_result_count"] = json.Number("8")
	if _, err := verifySignedGateBundle(resign(badChain), kr); err == nil || !strings.Contains(err.Error(), "signed-bundle-chain-evaluation-mismatch") {
		t.Fatalf("expected chain mismatch rejection, got: %v", err)
	}

	// Negative 5: dishonest public_activation_created=true
	badPub := buildBundle()
	badPub["public_activation_created"] = true
	if _, err := verifySignedGateBundle(resign(badPub), kr); err == nil || !strings.Contains(err.Error(), "signed-bundle-public-activation-must-be-false") {
		t.Fatalf("expected dishonest public_activation rejection, got: %v", err)
	}

	// Negative 6: revoked key in keyring fails closed
	revKeys := map[string]any{}
	for k, v := range kr["keys"].(map[string]any) {
		mCopy := map[string]any{}
		for kk, vv := range v.(map[string]any) {
			mCopy[kk] = vv
		}
		if k == "auth-post-k1" {
			mCopy["revoked"] = true
		}
		revKeys[k] = mCopy
	}
	revKr := sealKeyring(revKeys)
	badRev := buildBundle()
	badRev["authority_keyring"] = revKr
	if _, err := verifySignedGateBundle(resign(badRev), revKr); err == nil || !strings.Contains(err.Error(), "signed-gate-key-revoked:auth-post-k1") {
		t.Fatalf("expected revoked key rejection, got: %v", err)
	}

	// Negative 7: issuer_authority mismatch against keyring
	badAuth := buildBundle()
	eSec := badAuth["signed_gate_results"].([]any)[6].(map[string]any)
	grSec := eSec["gate_result"].(map[string]any)
	grSecBody := bodyWithoutKey(grSec, "gate_result_digest")
	grSecBody["issuer_authority"] = "forged-authority"
	newSecDig, _ := canonicalDigest(grSecBody)
	grSecBody["gate_result_digest"] = newSecDig
	eSec["gate_result"] = grSecBody
	if _, err := verifySignedGateBundle(resign(badAuth), kr); err == nil || !strings.Contains(err.Error(), "signed-gate-issuer-authority-mismatch:auth-post-k1") {
		t.Fatalf("expected issuer_authority mismatch rejection, got: %v", err)
	}

	// Negative 8: tampered outer signed_gate_bundle_digest
	badOuter := buildBundle()
	badOuter["signed_gate_bundle_digest"] = "sha256:" + strings.Repeat("0", 64)
	if _, err := verifySignedGateBundle(badOuter, kr); err == nil || !strings.Contains(err.Error(), "signed-bundle-digest-tampered") {
		t.Fatalf("expected outer digest tamper rejection, got: %v", err)
	}

	// Negative 9: wrong kernel_baseline_digest inside signed GateResult
	badKB := buildBundle()
	e0KB := badKB["signed_gate_results"].([]any)[0].(map[string]any)
	gr0Body := bodyWithoutKey(e0KB["gate_result"].(map[string]any), "gate_result_digest")
	gr0Body["kernel_baseline_digest"] = "sha256:" + strings.Repeat("7", 64)
	newGr0Dig, _ := canonicalDigest(gr0Body)
	gr0Body["gate_result_digest"] = newGr0Dig
	e0KB["gate_result"] = gr0Body
	if _, err := verifySignedGateBundle(resign(badKB), kr); err == nil || !strings.Contains(err.Error(), "signed-gate-baseline-mismatch:ContractArtifactGate") {
		t.Fatalf("expected baseline mismatch rejection, got: %v", err)
	}

	// Negative 10: duplicate gate_result_digest & duplicate gate_name head
	badDupGR := buildBundle()
	esDup := badDupGR["signed_gate_results"].([]any)
	badDupGR["signed_gate_results"] = append(append([]any{}, esDup...), esDup[0])
	badDupGR["signed_result_count"] = json.Number("10")
	if _, err := verifySignedGateBundle(resign(badDupGR), kr); err == nil || !strings.Contains(err.Error(), "signed-bundle-duplicate-gate-result-digest") {
		t.Fatalf("expected duplicate gate_result_digest rejection, got: %v", err)
	}
	badDupHead := buildBundle()
	cag2Body := bodyWithoutKey(badDupHead["signed_gate_results"].([]any)[0].(map[string]any)["gate_result"].(map[string]any), "gate_result_digest")
	cag2Body["evidence_manifest_digest"] = "sha256:" + strings.Repeat("8", 64)
	cag2Dig, _ := canonicalDigest(cag2Body)
	cag2Body["gate_result_digest"] = cag2Dig
	cag2Msg := strings.Join([]string{gateSigDomainPrefix, "auth-contract-k1", "ContractArtifactGate", kbDigest, cag2Dig}, "\n")
	cag2Entry := map[string]any{
		"format":              formatSignedGateResult,
		"gate_result":         cag2Body,
		"issuer_key_id":       "auth-contract-k1",
		"signature_algorithm": gateSigAlgorithm,
		"signature_hex":       hex.EncodeToString(ed25519.Sign(skContract, []byte(cag2Msg))),
	}
	badDupHead["signed_gate_results"] = append(append([]any{}, badDupHead["signed_gate_results"].([]any)...), cag2Entry)
	badDupHead["signed_result_count"] = json.Number("10")
	if _, err := verifySignedGateBundle(resign(badDupHead), kr); err == nil || !strings.Contains(err.Error(), "kernel-freeze-duplicate-gate-head:ContractArtifactGate") {
		t.Fatalf("expected duplicate gate head rejection, got: %v", err)
	}

	// Negative 11: verifyGateResult cross-branch subject_digest invariants (P1-1 parity with Python)
	badKSubjBody := bodyWithoutKey(good["signed_gate_results"].([]any)[6].(map[string]any)["gate_result"].(map[string]any), "gate_result_digest")
	badKSubjBody["subject_digest"] = "sha256:" + strings.Repeat("5", 64)
	badKSubjDig, _ := canonicalDigest(badKSubjBody)
	badKSubjBody["gate_result_digest"] = badKSubjDig
	if _, err := verifyGateResult(badKSubjBody); err == nil || !strings.Contains(err.Error(), "gate-result-kernel-subject-mismatch") {
		t.Fatalf("expected gate-result-kernel-subject-mismatch, got: %v", err)
	}
	badCrossBody := bodyWithoutKey(good["signed_gate_results"].([]any)[0].(map[string]any)["gate_result"].(map[string]any), "gate_result_digest")
	badCrossBody["subject_digest"] = kbDigest
	badCrossDig, _ := canonicalDigest(badCrossBody)
	badCrossBody["gate_result_digest"] = badCrossDig
	if _, err := verifyGateResult(badCrossBody); err == nil || !strings.Contains(err.Error(), "gate-result-cross-branch-subject-reuse") {
		t.Fatalf("expected gate-result-cross-branch-subject-reuse, got: %v", err)
	}

	// CLI: --keyring positive, --keyring "" fail-closed, symlink --keyring rejected, flag isolation (exit 2), duplicate JSON key fail-closed
	dir := t.TempDir()
	var bBuf, krBuf bytes.Buffer
	_ = writeCanonicalJSON(&bBuf, good)
	_ = writeCanonicalJSON(&krBuf, kr)
	bPath := filepath.Join(dir, "signed_bundle.json")
	krPath := filepath.Join(dir, "trusted_keyring.json")
	_ = os.WriteFile(bPath, bBuf.Bytes(), 0o600)
	_ = os.WriteFile(krPath, krBuf.Bytes(), 0o600)
	var out, errBuf bytes.Buffer
	if rc := runCLI([]string{"verify-signed-gate-bundle", "--keyring", krPath, bPath}, &out, &errBuf); rc != 0 {
		t.Fatalf("expected CLI exit 0, rc=%d stderr=%q", rc, errBuf.String())
	}
	// Positive CLI with --enforce-separation-of-duties
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-signed-gate-bundle", "--keyring", krPath, "--enforce-separation-of-duties", bPath}, &out, &errBuf); rc != 0 || !strings.Contains(out.String(), `"separation_of_duties_verified":true`) {
		t.Fatalf("expected CLI exit 0 with SoD verified, rc=%d out=%q stderr=%q", rc, out.String(), errBuf.String())
	}
	// Negative: all-zero Ed25519 pubkey rejected in keyring
	zeroKrBody := map[string]any{
		"format": formatGateKeyring,
		"keys": map[string]any{
			"k-zero": map[string]any{
				"public_key_hex":   strings.Repeat("0", 64),
				"issuer_authority": "zero-auth",
				"allowed_gates":    []any{"SecurityGate"},
				"revoked":          false,
			},
		},
	}
	zeroDig, _ := canonicalDigest(zeroKrBody)
	zeroKrBody["keyring_digest"] = zeroDig
	if _, err := verifyGateKeyring(zeroKrBody); err == nil || !strings.Contains(err.Error(), "gate-keyring-pubkey-invalid:k-zero") {
		t.Fatalf("expected all-zero pubkey rejection, got: %v", err)
	}
	// Negative: SoD rejects single key combining KernelFreezeGate + predecessor
	badSoDKrBody := map[string]any{
		"format": formatGateKeyring,
		"keys": map[string]any{
			"k-combo": map[string]any{
				"public_key_hex":   strings.Repeat("1", 64),
				"issuer_authority": "combo-auth",
				"allowed_gates":    []any{"ContractArtifactGate", "KernelFreezeGate"},
				"revoked":          false,
			},
			"k-other": map[string]any{
				"public_key_hex":   strings.Repeat("2", 64),
				"issuer_authority": "other-auth",
				"allowed_gates":    []any{"SecurityGate"},
				"revoked":          false,
			},
		},
	}
	badSoDDig, _ := canonicalDigest(badSoDKrBody)
	badSoDKrBody["keyring_digest"] = badSoDDig
	if _, err := validateKeyringSeparationOfDuties(badSoDKrBody); err == nil || !strings.Contains(err.Error(), "sod-key-cannot-combine-freeze-and-predecessor:k-combo") {
		t.Fatalf("expected SoD combined freeze/predecessor rejection, got: %v", err)
	}
	// Negative: SoD rejects non-ASCII / NFKC / NFD / casefold confusable authority names fail-closed
	for _, badAuth := range []string{"caf\u00e9-board", "cafe\u0301-board", "\uff56eronica-board", "stra\u00dfe-board"} {
		uniKrBody := map[string]any{
			"format": formatGateKeyring,
			"keys": map[string]any{
				"k-uni": map[string]any{
					"public_key_hex":   strings.Repeat("3", 64),
					"issuer_authority": badAuth,
					"allowed_gates":    []any{"SecurityGate"},
					"revoked":          false,
				},
				"k-ref": map[string]any{
					"public_key_hex":   strings.Repeat("4", 64),
					"issuer_authority": "ascii-board",
					"allowed_gates":    []any{"ReliabilityGate"},
					"revoked":          false,
				},
			},
		}
		uniDig, _ := canonicalDigest(uniKrBody)
		uniKrBody["keyring_digest"] = uniDig
		if _, err := validateKeyringSeparationOfDuties(uniKrBody); err == nil || !strings.Contains(err.Error(), "sod-authority-disallowed-characters:k-uni") {
			t.Fatalf("expected non-ASCII SoD rejection for %q, got: %v", badAuth, err)
		}
	}
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-signed-gate-bundle", "--keyring", "", bPath}, &out, &errBuf); rc == 0 || !strings.Contains(errBuf.String(), "signed-bundle-keyring-path-empty") {
		t.Fatalf("expected empty --keyring rejection, rc=%d stderr=%q", rc, errBuf.String())
	}
	symKrPath := filepath.Join(dir, "sym_kr.json")
	if err := os.Symlink(krPath, symKrPath); err != nil {
		t.Fatalf("symlink failed: %v", err)
	}
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-signed-gate-bundle", "--keyring", symKrPath, bPath}, &out, &errBuf); rc == 0 || !strings.Contains(errBuf.String(), "witness-symlink-rejected") {
		t.Fatalf("expected symlink --keyring rejection, rc=%d stderr=%q", rc, errBuf.String())
	}
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-signed-gate-bundle", "--expected-gate", "SecurityGate", bPath}, &out, &errBuf); rc != 2 {
		t.Fatalf("expected exit 2 for --expected-gate on verify-signed-gate-bundle, rc=%d", rc)
	}
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-gate-evidence", "--keyring", krPath, bPath}, &out, &errBuf); rc != 2 {
		t.Fatalf("expected exit 2 for --keyring on verify-gate-evidence, rc=%d", rc)
	}
	dupPath := filepath.Join(dir, "dup_signed.json")
	_ = os.WriteFile(dupPath, []byte(`{"public_activation_created":true,`+bBuf.String()[1:]), 0o600)
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-signed-gate-bundle", dupPath}, &out, &errBuf); rc == 0 || !strings.Contains(errBuf.String(), "witness-duplicate-json-key:public_activation_created") {
		t.Fatalf("expected duplicate JSON key rejection, rc=%d stderr=%q", rc, errBuf.String())
	}
}

func TestVerifyDeploymentQualificationPositiveAndNegative(t *testing.T) {
	makeMat := func() map[string]any {
		return map[string]any{
			"application_dependency_lock_passed": false,
			"contract_issued":                    false,
			"deployment_qualified":               false,
			"formal_contract_gate_passed":        false,
			"original_parents_open":              json.Number("8600"),
			"platform_integration_gate_passed":   false,
			"production_approved":                false,
			"r36_49_formal_status":               "not_executed",
		}
	}
	makeBody := func() map[string]any {
		checks := make([]any, 0, len(expectedDQCheckIDs))
		for _, cid := range expectedDQCheckIDs {
			checks = append(checks, map[string]any{
				"check_id": cid,
				"domain":   "dq_domain_" + cid,
				"passed":   true,
				"detail":   "verified-" + cid,
			})
		}
		return map[string]any{
			"format":                                 formatDeploymentQual,
			"subject_branch":                         dqSubjectBranch,
			"kernel_baseline_digest":                 "sha256:" + strings.Repeat("1", 64),
			"k8s_a3_contracts_digest":                "sha256:" + strings.Repeat("2", 64),
			"archived_keyring_digest":                "sha256:" + strings.Repeat("3", 64),
			"archived_signed_bundle_digest":          "sha256:" + strings.Repeat("4", 64),
			"checks":                                 checks,
			"check_count":                            json.Number("8"),
			"passed_count":                           json.Number("8"),
			"failed_count":                           json.Number("0"),
			"all_checks_passed":                      true,
			"prototype_only":                         true,
			"formal_deployment_qualification_passed": false,
			"public_activation_created":              false,
			"production_approved":                    false,
			"maturity":                               makeMat(),
		}
	}
	seal := func(body map[string]any) map[string]any {
		d, err := canonicalDigest(body)
		if err != nil {
			t.Fatalf("seal dq failed: %v", err)
		}
		out := map[string]any{"deployment_qualification_digest": d}
		for k, v := range body {
			out[k] = v
		}
		return out
	}

	// Positive
	good := seal(makeBody())
	res, err := verifyDeploymentQualificationBundle(good)
	if err != nil || res["verified"] != true || res["witness_language"] != "go" || res["passed_count"] != int64(8) || res["all_checks_passed"] != true || res["formal_deployment_qualification_passed"] != false || res["public_activation_created"] != false || res["production_approved"] != false {
		t.Fatalf("expected valid DQ bundle, got res=%v err=%v", res, err)
	}

	// Negative: tampered digest
	badDig := seal(makeBody())
	badDig["deployment_qualification_digest"] = "sha256:" + strings.Repeat("0", 64)
	if _, err := verifyDeploymentQualificationBundle(badDig); err == nil || !strings.Contains(err.Error(), "dq-bundle-digest-tampered") {
		t.Fatalf("expected digest tamper rejection, got: %v", err)
	}

	// Negative: all 4 honesty flags
	for _, tc := range []struct {
		key string
		val any
		err string
	}{
		{"prototype_only", false, "dq-bundle-prototype-only-must-be-true"},
		{"formal_deployment_qualification_passed", true, "dq-bundle-formal-dq-passed-must-be-false"},
		{"public_activation_created", true, "dq-bundle-public-activation-must-be-false"},
		{"production_approved", true, "dq-bundle-production-approved-must-be-false"},
	} {
		mut := makeBody()
		mut[tc.key] = tc.val
		if _, err := verifyDeploymentQualificationBundle(seal(mut)); err == nil || !strings.Contains(err.Error(), tc.err) {
			t.Fatalf("expected %s rejection, got: %v", tc.err, err)
		}
	}

	// Negative: maturity mutation
	badMat := makeBody()
	badMat["maturity"].(map[string]any)["deployment_qualified"] = true
	if _, err := verifyDeploymentQualificationBundle(seal(badMat)); err == nil {
		t.Fatalf("expected maturity tamper rejection")
	}

	// Negative: swapped check order & missing check & count mismatch & extra key
	swapped := makeBody()
	chkSlice := swapped["checks"].([]any)
	chkSlice[0], chkSlice[1] = chkSlice[1], chkSlice[0]
	if _, err := verifyDeploymentQualificationBundle(seal(swapped)); err == nil || !strings.Contains(err.Error(), "dq-bundle-check-id-order-mismatch:DQ-01") {
		t.Fatalf("expected check order rejection, got: %v", err)
	}
	short := makeBody()
	short["checks"] = short["checks"].([]any)[:7]
	short["check_count"] = json.Number("7")
	short["passed_count"] = json.Number("7")
	if _, err := verifyDeploymentQualificationBundle(seal(short)); err == nil || !strings.Contains(err.Error(), "dq-bundle-checks-count-invalid") {
		t.Fatalf("expected short checks rejection, got: %v", err)
	}
	badCnt := makeBody()
	badCnt["passed_count"] = json.Number("7")
	if _, err := verifyDeploymentQualificationBundle(seal(badCnt)); err == nil || !strings.Contains(err.Error(), "dq-bundle-passed-count-mismatch") {
		t.Fatalf("expected count mismatch rejection, got: %v", err)
	}
	extra := makeBody()
	extra["unexpected"] = 1
	if _, err := verifyDeploymentQualificationBundle(seal(extra)); err == nil || !strings.Contains(err.Error(), "dq-bundle-unexpected-or-missing-keys") {
		t.Fatalf("expected extra key rejection, got: %v", err)
	}

	// CLI roundtrip, symlink, duplicate key, and unexpected flag rejection
	dir := t.TempDir()
	dqPath := filepath.Join(dir, "dq.json")
	var buf bytes.Buffer
	_ = writeCanonicalJSON(&buf, good)
	_ = os.WriteFile(dqPath, buf.Bytes(), 0o600)
	var out, errBuf bytes.Buffer
	if rc := runCLI([]string{"verify-deployment-qualification", dqPath}, &out, &errBuf); rc != 0 {
		t.Fatalf("expected CLI exit 0, rc=%d stderr=%q", rc, errBuf.String())
	}
	symPath := filepath.Join(dir, "sym_dq.json")
	if err := os.Symlink(dqPath, symPath); err != nil {
		t.Fatalf("symlink failed: %v", err)
	}
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-deployment-qualification", symPath}, &out, &errBuf); rc == 0 || !strings.Contains(errBuf.String(), "witness-symlink-rejected") {
		t.Fatalf("expected symlink rejection, rc=%d stderr=%q", rc, errBuf.String())
	}
	dupPath := filepath.Join(dir, "dup_dq.json")
	_ = os.WriteFile(dupPath, []byte(`{"production_approved":true,`+buf.String()[1:]), 0o600)
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-deployment-qualification", dupPath}, &out, &errBuf); rc == 0 || !strings.Contains(errBuf.String(), "witness-duplicate-json-key:production_approved") {
		t.Fatalf("expected duplicate key rejection, rc=%d stderr=%q", rc, errBuf.String())
	}
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-deployment-qualification", "--keyring", dqPath, dqPath}, &out, &errBuf); rc != 2 {
		t.Fatalf("expected exit 2 for --keyring on verify-deployment-qualification, rc=%d", rc)
	}
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-deployment-qualification", "--expected-gate", "SecurityGate", dqPath}, &out, &errBuf); rc != 2 {
		t.Fatalf("expected exit 2 for --expected-gate on verify-deployment-qualification, rc=%d", rc)
	}
}

func TestVerifyProductionReadinessPositiveAndNegative(t *testing.T) {
	makeMat := func() map[string]any {
		return map[string]any{
			"application_dependency_lock_passed": false,
			"contract_issued":                    false,
			"deployment_qualified":               false,
			"formal_contract_gate_passed":        false,
			"original_parents_open":              json.Number("8600"),
			"platform_integration_gate_passed":   false,
			"production_approved":                false,
			"r36_49_formal_status":               "not_executed",
		}
	}
	makeBody := func() map[string]any {
		checks := make([]any, 0, len(expectedPRCheckIDs))
		for _, cid := range expectedPRCheckIDs {
			checks = append(checks, map[string]any{
				"check_id": cid,
				"domain":   "pr_domain_" + cid,
				"passed":   true,
				"detail":   "verified-" + cid,
			})
		}
		return map[string]any{
			"format":                             formatProductionReadiness,
			"subject_branch":                     prSubjectBranch,
			"kernel_baseline_digest":             "sha256:" + strings.Repeat("1", 64),
			"archived_keyring_digest":            "sha256:" + strings.Repeat("2", 64),
			"archived_signed_bundle_digest":      "sha256:" + strings.Repeat("3", 64),
			"deployment_qualification_digest":    "sha256:" + strings.Repeat("4", 64),
			"module_catalog_digest":              "sha256:" + strings.Repeat("5", 64),
			"checks":                             checks,
			"check_count":                        json.Number("8"),
			"passed_count":                       json.Number("8"),
			"failed_count":                       json.Number("0"),
			"all_checks_passed":                  true,
			"prototype_only":                     true,
			"formal_module_admission_passed":     false,
			"formal_scenario_evaluation_passed":  false,
			"formal_production_readiness_passed": false,
			"public_activation_created":          false,
			"production_approved":                false,
			"maturity":                           makeMat(),
		}
	}
	seal := func(body map[string]any) map[string]any {
		d, err := canonicalDigest(body)
		if err != nil {
			t.Fatalf("seal pr failed: %v", err)
		}
		out := map[string]any{"production_readiness_digest": d}
		for k, v := range body {
			out[k] = v
		}
		return out
	}

	// Positive
	good := seal(makeBody())
	res, err := verifyProductionReadinessBundle(good)
	if err != nil || res["verified"] != true || res["witness_language"] != "go" || res["passed_count"] != int64(8) || res["all_checks_passed"] != true || res["formal_module_admission_passed"] != false || res["formal_scenario_evaluation_passed"] != false || res["formal_production_readiness_passed"] != false || res["public_activation_created"] != false || res["production_approved"] != false {
		t.Fatalf("expected valid PR bundle, got res=%v err=%v", res, err)
	}

	// Negative: tampered digest
	badDig := seal(makeBody())
	badDig["production_readiness_digest"] = "sha256:" + strings.Repeat("0", 64)
	if _, err := verifyProductionReadinessBundle(badDig); err == nil || !strings.Contains(err.Error(), "pr-bundle-digest-tampered") {
		t.Fatalf("expected digest tamper rejection, got: %v", err)
	}

	// Negative: all 6 honesty flags
	for _, tc := range []struct {
		key string
		val any
		err string
	}{
		{"prototype_only", false, "pr-bundle-prototype-only-must-be-true"},
		{"formal_module_admission_passed", true, "pr-bundle-formal-module-admission-must-be-false"},
		{"formal_scenario_evaluation_passed", true, "pr-bundle-formal-scenario-eval-must-be-false"},
		{"formal_production_readiness_passed", true, "pr-bundle-formal-pr-passed-must-be-false"},
		{"public_activation_created", true, "pr-bundle-public-activation-must-be-false"},
		{"production_approved", true, "pr-bundle-production-approved-must-be-false"},
	} {
		mut := makeBody()
		mut[tc.key] = tc.val
		if _, err := verifyProductionReadinessBundle(seal(mut)); err == nil || !strings.Contains(err.Error(), tc.err) {
			t.Fatalf("expected %s rejection, got: %v", tc.err, err)
		}
	}

	// Negative: invalid anchor digest formats
	for _, anchorKey := range []string{
		"kernel_baseline_digest",
		"archived_keyring_digest",
		"archived_signed_bundle_digest",
		"deployment_qualification_digest",
		"module_catalog_digest",
	} {
		badAnchor := makeBody()
		badAnchor[anchorKey] = "sha256:bad"
		if _, err := verifyProductionReadinessBundle(seal(badAnchor)); err == nil || !strings.Contains(err.Error(), "pr-bundle-invalid-"+anchorKey) {
			t.Fatalf("expected invalid %s rejection, got: %v", anchorKey, err)
		}
	}

	// Negative: maturity mutation
	badMat := makeBody()
	badMat["maturity"].(map[string]any)["contract_issued"] = true
	if _, err := verifyProductionReadinessBundle(seal(badMat)); err == nil {
		t.Fatalf("expected maturity tamper rejection")
	}

	// Negative: swapped check order, missing check, count mismatch & extra key
	swapped := makeBody()
	chkSlice := swapped["checks"].([]any)
	chkSlice[0], chkSlice[1] = chkSlice[1], chkSlice[0]
	if _, err := verifyProductionReadinessBundle(seal(swapped)); err == nil || !strings.Contains(err.Error(), "pr-bundle-check-id-order-mismatch:PR-01") {
		t.Fatalf("expected check order rejection, got: %v", err)
	}
	short := makeBody()
	short["checks"] = short["checks"].([]any)[:7]
	short["check_count"] = json.Number("7")
	short["passed_count"] = json.Number("7")
	if _, err := verifyProductionReadinessBundle(seal(short)); err == nil || !strings.Contains(err.Error(), "pr-bundle-checks-count-invalid") {
		t.Fatalf("expected short checks rejection, got: %v", err)
	}
	badCnt := makeBody()
	badCnt["passed_count"] = json.Number("7")
	if _, err := verifyProductionReadinessBundle(seal(badCnt)); err == nil || !strings.Contains(err.Error(), "pr-bundle-passed-count-mismatch") {
		t.Fatalf("expected count mismatch rejection, got: %v", err)
	}
	extra := makeBody()
	extra["unexpected"] = 1
	if _, err := verifyProductionReadinessBundle(seal(extra)); err == nil || !strings.Contains(err.Error(), "pr-bundle-unexpected-or-missing-keys") {
		t.Fatalf("expected extra key rejection, got: %v", err)
	}

	// CLI roundtrip, symlink, duplicate key, and unexpected flag rejection
	dir := t.TempDir()
	prPath := filepath.Join(dir, "pr.json")
	var buf bytes.Buffer
	_ = writeCanonicalJSON(&buf, good)
	_ = os.WriteFile(prPath, buf.Bytes(), 0o600)
	var out, errBuf bytes.Buffer
	if rc := runCLI([]string{"verify-production-readiness", prPath}, &out, &errBuf); rc != 0 {
		t.Fatalf("expected CLI exit 0, rc=%d stderr=%q", rc, errBuf.String())
	}
	symPath := filepath.Join(dir, "sym_pr.json")
	if err := os.Symlink(prPath, symPath); err != nil {
		t.Fatalf("symlink failed: %v", err)
	}
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-production-readiness", symPath}, &out, &errBuf); rc == 0 || !strings.Contains(errBuf.String(), "witness-symlink-rejected") {
		t.Fatalf("expected symlink rejection, rc=%d stderr=%q", rc, errBuf.String())
	}
	dupPath := filepath.Join(dir, "dup_pr.json")
	_ = os.WriteFile(dupPath, []byte(`{"production_approved":true,`+buf.String()[1:]), 0o600)
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-production-readiness", dupPath}, &out, &errBuf); rc == 0 || !strings.Contains(errBuf.String(), "witness-duplicate-json-key:production_approved") {
		t.Fatalf("expected duplicate key rejection, rc=%d stderr=%q", rc, errBuf.String())
	}
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-production-readiness", "--keyring", prPath, prPath}, &out, &errBuf); rc != 2 {
		t.Fatalf("expected exit 2 for --keyring on verify-production-readiness, rc=%d", rc)
	}
	out.Reset()
	errBuf.Reset()
	if rc := runCLI([]string{"verify-production-readiness", "--expected-gate", "SecurityGate", prPath}, &out, &errBuf); rc != 2 {
		t.Fatalf("expected exit 2 for --expected-gate on verify-production-readiness, rc=%d", rc)
	}
}
