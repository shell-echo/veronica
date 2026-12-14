package main

import (
	"bytes"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestCanonicalJSONMatchesPythonRules(t *testing.T) {
	// Must sort keys, omit spaces, keep Unicode unescaped, and NOT escape < > &.
	obj := map[string]any{
		"z": "a<b&c>d 中文",
		"a": json.Number("8600"),
		"m": []any{true, false, nil},
	}
	var buf bytes.Buffer
	if err := writeCanonicalJSON(&buf, obj); err != nil {
		t.Fatalf("writeCanonicalJSON failed: %v", err)
	}
	want := `{"a":8600,"m":[true,false,null],"z":"a<b&c>d 中文"}`
	if got := buf.String(); got != want {
		t.Fatalf("canonical JSON mismatch:\n got: %s\nwant: %s", got, want)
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
