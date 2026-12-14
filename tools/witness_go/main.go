// Veronica Independent Second-Language Kernel Witness (Go, pure stdlib — CT681).
//
// Zero third-party Go modules. Independently recomputes canonical JSON SHA-256
// digests (byte-for-byte compatible with Python `json.dumps(sort_keys=True,
// separators=(',', ':'), ensure_ascii=False)`) and fail-closed verifies
// Veronica tamper-evident audit snapshots across language boundaries:
//   - verify-agent-audit     (veronica-governed-agent-audit-snapshot-v1)
//   - verify-module-audit    (veronica-ap00-module-audit-snapshot-v1)
//   - verify-workorder-audit (veronica-ap00-workorder-audit-snapshot-v1)
//
// Honesty boundary: local AP00 cross-language witness; does NOT alter formal Gate status.
package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"regexp"
	"sort"
	"strconv"
	"strings"
)

const (
	formatAgentAudit     = "veronica-governed-agent-audit-snapshot-v1"
	formatModuleAudit    = "veronica-ap00-module-audit-snapshot-v1"
	formatWorkOrderAudit = "veronica-ap00-workorder-audit-snapshot-v1"
)

var (
	sha256Re = regexp.MustCompile(`^sha256:[0-9a-f]{64}$`)
	safeIDRe = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`)

	negativeMaturityFlagsCommon = []string{
		"formal_contract_gate_passed",
		"application_dependency_lock_passed",
		"platform_integration_gate_passed",
		"deployment_qualified",
		"production_approved",
	}

	agentStoreFilenames = []string{
		"bp03_agent_grant.sqlite",
		"bp03r1_llm_usage_ledger.sqlite",
		"bp01_agent_turn_log.sqlite",
	}

	workOrderStoreFilenames = []string{
		"bp03_admission.sqlite",
		"bp03_grants.sqlite",
		"bp01_execution.sqlite",
		"bp03_credential.sqlite",
		"bp03r2_handling.sqlite",
		"bp01_context.sqlite",
		"bp03r3_artifact_scan.sqlite",
		"bp02_artifact_eligibility.sqlite",
		"bp03_technical_usage.sqlite",
		"bp03_budget_ledger.sqlite",
		"bp03_settlement.sqlite",
		"bp04_capacity.sqlite",
		"bp04_dispatch.sqlite",
		"bp04_convergence.sqlite",
		"bp04_handoff.sqlite",
		"bp04_resource_cleanup.sqlite",
		"bp04_cleanup_dispatch.sqlite",
	}
)

func encodeJSONString(s string) (string, error) {
	var buf bytes.Buffer
	buf.WriteByte('"')
	for _, r := range s {
		switch r {
		case '"':
			buf.WriteString(`\"`)
		case '\\':
			buf.WriteString(`\\`)
		case '\b':
			buf.WriteString(`\b`)
		case '\f':
			buf.WriteString(`\f`)
		case '\n':
			buf.WriteString(`\n`)
		case '\r':
			buf.WriteString(`\r`)
		case '\t':
			buf.WriteString(`\t`)
		default:
			if r >= 0 && r < 0x20 {
				fmt.Fprintf(&buf, `\u%04x`, r)
			} else {
				buf.WriteRune(r)
			}
		}
	}
	buf.WriteByte('"')
	return buf.String(), nil
}

func writeCanonicalJSON(buf *bytes.Buffer, v any) error {
	switch val := v.(type) {
	case nil:
		buf.WriteString("null")
		return nil
	case bool:
		if val {
			buf.WriteString("true")
		} else {
			buf.WriteString("false")
		}
		return nil
	case json.Number:
		buf.WriteString(val.String())
		return nil
	case int:
		buf.WriteString(strconv.Itoa(val))
		return nil
	case int64:
		buf.WriteString(strconv.FormatInt(val, 10))
		return nil
	case float64:
		buf.WriteString(strconv.FormatFloat(val, 'f', -1, 64))
		return nil
	case string:
		enc, err := encodeJSONString(val)
		if err != nil {
			return err
		}
		buf.WriteString(enc)
		return nil
	case []any:
		buf.WriteByte('[')
		for i, item := range val {
			if i > 0 {
				buf.WriteByte(',')
			}
			if err := writeCanonicalJSON(buf, item); err != nil {
				return err
			}
		}
		buf.WriteByte(']')
		return nil
	case map[string]any:
		keys := make([]string, 0, len(val))
		for k := range val {
			keys = append(keys, k)
		}
		sort.Strings(keys)
		buf.WriteByte('{')
		for i, k := range keys {
			if i > 0 {
				buf.WriteByte(',')
			}
			encKey, err := encodeJSONString(k)
			if err != nil {
				return err
			}
			buf.WriteString(encKey)
			buf.WriteByte(':')
			if err := writeCanonicalJSON(buf, val[k]); err != nil {
				return err
			}
		}
		buf.WriteByte('}')
		return nil
	default:
		return fmt.Errorf("unsupported-canonical-json-type:%T", v)
	}
}

func canonicalDigest(obj map[string]any) (string, error) {
	var buf bytes.Buffer
	if err := writeCanonicalJSON(&buf, obj); err != nil {
		return "", err
	}
	sum := sha256.Sum256(buf.Bytes())
	return "sha256:" + hex.EncodeToString(sum[:]), nil
}

func readJSONObjectNoSymlink(path string) (map[string]any, error) {
	info, err := os.Lstat(path)
	if err != nil {
		return nil, fmt.Errorf("witness-file-stat-failed:%w", err)
	}
	if info.Mode()&os.ModeSymlink != 0 {
		return nil, errors.New("witness-symlink-rejected")
	}
	if !info.Mode().IsRegular() {
		return nil, errors.New("witness-not-regular-file")
	}
	raw, err := os.ReadFile(path)
	if err != nil {
		return nil, fmt.Errorf("witness-file-read-failed:%w", err)
	}
	dec := json.NewDecoder(bytes.NewReader(raw))
	dec.UseNumber()
	var top any
	if err := dec.Decode(&top); err != nil {
		return nil, fmt.Errorf("witness-invalid-json:%w", err)
	}
	var trailing any
	if err := dec.Decode(&trailing); err != io.EOF {
		return nil, errors.New("witness-trailing-json-tokens")
	}
	obj, ok := top.(map[string]any)
	if !ok {
		return nil, errors.New("witness-json-must-be-object")
	}
	return obj, nil
}

func requireString(m map[string]any, key string) (string, error) {
	raw, ok := m[key]
	if !ok {
		return "", fmt.Errorf("missing-key:%s", key)
	}
	s, ok := raw.(string)
	if !ok {
		return "", fmt.Errorf("non-string-key:%s", key)
	}
	return s, nil
}

func requireValidID(m map[string]any, key string) (string, error) {
	s, err := requireString(m, key)
	if err != nil {
		return "", err
	}
	if !safeIDRe.MatchString(s) || strings.Contains(s, "..") {
		return "", fmt.Errorf("invalid-identifier:%s", key)
	}
	return s, nil
}

func requireSHA256(m map[string]any, key string) (string, error) {
	s, err := requireString(m, key)
	if err != nil {
		return "", err
	}
	if !sha256Re.MatchString(s) {
		return "", fmt.Errorf("invalid-sha256:%s", key)
	}
	return s, nil
}

func requireExactInt(m map[string]any, key string) (int64, error) {
	raw, ok := m[key]
	if !ok {
		return 0, fmt.Errorf("missing-key:%s", key)
	}
	num, ok := raw.(json.Number)
	if !ok {
		return 0, fmt.Errorf("non-int-key:%s", key)
	}
	s := num.String()
	if strings.ContainsAny(s, ".eE") {
		return 0, fmt.Errorf("non-int-key:%s", key)
	}
	v, err := strconv.ParseInt(s, 10, 64)
	if err != nil {
		return 0, fmt.Errorf("invalid-int-key:%s", key)
	}
	return v, nil
}

func verifyHonestMaturity(m map[string]any, requireContractIssuedFalse bool) error {
	raw, ok := m["maturity"]
	if !ok {
		return errors.New("maturity-missing")
	}
	mat, ok := raw.(map[string]any)
	if !ok {
		return errors.New("maturity-invalid")
	}
	for _, flag := range negativeMaturityFlagsCommon {
		v, ok := mat[flag].(bool)
		if !ok || v {
			return fmt.Errorf("maturity-flag-not-false:%s", flag)
		}
	}
	if requireContractIssuedFalse {
		v, ok := mat["contract_issued"].(bool)
		if !ok || v {
			return errors.New("maturity-flag-not-false:contract_issued")
		}
		if len(mat) != 8 {
			return errors.New("maturity-extra-keys-rejected")
		}
	}
	parents, err := requireExactInt(mat, "original_parents_open")
	if err != nil || parents != 8600 {
		return errors.New("maturity-original-parents-invalid")
	}
	r36, err := requireString(mat, "r36_49_formal_status")
	if err != nil || r36 != "not_executed" {
		return errors.New("maturity-r36-status-invalid")
	}
	return nil
}

func bodyWithoutKey(m map[string]any, dropKey string) map[string]any {
	out := make(map[string]any, len(m)-1)
	for k, v := range m {
		if k != dropKey {
			out[k] = v
		}
	}
	return out
}

func verifyAgentAuditSnapshot(snap map[string]any) (map[string]any, error) {
	declared, err := requireSHA256(snap, "agent_audit_snapshot_digest")
	if err != nil {
		return nil, errors.New("agent-audit-digest-format")
	}
	body := bodyWithoutKey(snap, "agent_audit_snapshot_digest")
	expectedKeys := map[string]bool{
		"format": true, "tenant_id": true, "store_sha256s": true,
		"grant_count": true, "active_grant_count": true,
		"completed_turn_count": true, "failed_turn_count": true,
		"total_tokens_used": true, "maturity": true,
	}
	if len(body) != len(expectedKeys) {
		return nil, errors.New("agent-audit-keys")
	}
	for k := range body {
		if !expectedKeys[k] {
			return nil, errors.New("agent-audit-keys")
		}
	}
	fmtVal, err := requireString(body, "format")
	if err != nil || fmtVal != formatAgentAudit {
		return nil, errors.New("agent-audit-format")
	}
	tenantID, err := requireValidID(body, "tenant_id")
	if err != nil {
		return nil, errors.New("agent-audit-tenant-invalid")
	}
	storesRaw, ok := body["store_sha256s"].(map[string]any)
	if !ok || len(storesRaw) != len(agentStoreFilenames) {
		return nil, errors.New("agent-audit-stores")
	}
	for _, fn := range agentStoreFilenames {
		if _, err := requireSHA256(storesRaw, fn); err != nil {
			return nil, errors.New("agent-audit-store-sha256")
		}
	}
	gc, err := requireExactInt(body, "grant_count")
	if err != nil || gc < 0 {
		return nil, errors.New("agent-audit-count-invalid")
	}
	agc, err := requireExactInt(body, "active_grant_count")
	if err != nil || agc < 0 || agc > gc {
		return nil, errors.New("agent-audit-active-grants-invalid")
	}
	ctc, err := requireExactInt(body, "completed_turn_count")
	if err != nil || ctc < 0 {
		return nil, errors.New("agent-audit-count-invalid")
	}
	ftc, err := requireExactInt(body, "failed_turn_count")
	if err != nil || ftc < 0 {
		return nil, errors.New("agent-audit-count-invalid")
	}
	ttu, err := requireExactInt(body, "total_tokens_used")
	if err != nil || ttu < 0 {
		return nil, errors.New("agent-audit-count-invalid")
	}
	if err := verifyHonestMaturity(body, true); err != nil {
		return nil, err
	}
	recomputed, err := canonicalDigest(body)
	if err != nil {
		return nil, err
	}
	if recomputed != declared {
		return nil, errors.New("agent-audit-digest-tampered")
	}
	return map[string]any{
		"verified":                    true,
		"witness_language":            "go",
		"format":                      formatAgentAudit,
		"tenant_id":                   tenantID,
		"agent_audit_snapshot_digest": declared,
		"completed_turn_count":        ctc,
		"failed_turn_count":           ftc,
		"total_tokens_used":           ttu,
	}, nil
}

func verifyModuleAuditSnapshot(snap map[string]any) (map[string]any, error) {
	fmtVal, err := requireString(snap, "format")
	if err != nil || fmtVal != formatModuleAudit {
		return nil, errors.New("module-audit-snapshot-format-invalid")
	}
	tenantID, err := requireValidID(snap, "tenant_id")
	if err != nil {
		return nil, errors.New("module-audit-snapshot-tenant-invalid")
	}
	if _, err := requireValidID(snap, "principal_id"); err != nil {
		return nil, errors.New("module-audit-snapshot-principal-invalid")
	}
	if _, err := requireSHA256(snap, "bp02_store_sha256"); err != nil {
		return nil, errors.New("module-audit-snapshot-bp02-digest-invalid")
	}
	ptrRaw, exists := snap["pointer_index_sha256"]
	if !exists {
		return nil, errors.New("module-audit-snapshot-pointer-digest-invalid")
	}
	if ptrRaw != nil {
		if ptrStr, ok := ptrRaw.(string); !ok || !sha256Re.MatchString(ptrStr) {
			return nil, errors.New("module-audit-snapshot-pointer-digest-invalid")
		}
	}
	modsRaw, ok := snap["modules"].([]any)
	if !ok {
		return nil, errors.New("module-audit-snapshot-modules-invalid")
	}
	for _, item := range modsRaw {
		if _, ok := item.(map[string]any); !ok {
			return nil, errors.New("module-audit-snapshot-modules-invalid")
		}
	}
	modCount, err := requireExactInt(snap, "module_count")
	if err != nil || modCount != int64(len(modsRaw)) {
		return nil, errors.New("module-audit-snapshot-modules-invalid")
	}
	if err := verifyHonestMaturity(snap, false); err != nil {
		return nil, err
	}
	declared, err := requireSHA256(snap, "module_audit_snapshot_digest")
	if err != nil {
		return nil, errors.New("module-audit-snapshot-digest-missing")
	}
	body := bodyWithoutKey(snap, "module_audit_snapshot_digest")
	recomputed, err := canonicalDigest(body)
	if err != nil {
		return nil, err
	}
	if recomputed != declared {
		return nil, errors.New("module-audit-snapshot-digest-tampered")
	}
	return map[string]any{
		"verified":                     true,
		"witness_language":             "go",
		"format":                       formatModuleAudit,
		"tenant_id":                    tenantID,
		"module_count":                 modCount,
		"module_audit_snapshot_digest": declared,
	}, nil
}

func verifyWorkOrderAuditSnapshot(snap map[string]any) (map[string]any, error) {
	fmtVal, err := requireString(snap, "format")
	if err != nil || fmtVal != formatWorkOrderAudit {
		return nil, errors.New("audit-snapshot-format-invalid")
	}
	tenantID, err := requireValidID(snap, "tenant_id")
	if err != nil {
		return nil, errors.New("audit-snapshot-tenant-invalid")
	}
	principalID, err := requireValidID(snap, "principal_id")
	if err != nil {
		return nil, errors.New("audit-snapshot-principal-invalid")
	}
	woID, err := requireValidID(snap, "work_order_id")
	if err != nil {
		return nil, errors.New("audit-snapshot-workorder-invalid")
	}
	expectedOwnerDigest, err := canonicalDigest(map[string]any{
		"format":        "veronica-workorder-owner-v1",
		"tenant_id":     tenantID,
		"principal_id":  principalID,
		"work_order_id": woID,
	})
	if err != nil {
		return nil, err
	}
	ownerDigest, err := requireSHA256(snap, "owner_digest")
	if err != nil || ownerDigest != expectedOwnerDigest {
		return nil, errors.New("audit-snapshot-owner-digest-invalid")
	}
	if _, err := requireSHA256(snap, "observation_digest"); err != nil {
		return nil, errors.New("audit-snapshot-observation-digest-invalid")
	}
	storesRaw, ok := snap["sqlite_store_digests"].(map[string]any)
	if !ok || len(storesRaw) != len(workOrderStoreFilenames) {
		return nil, errors.New("audit-snapshot-sqlite-stores-invalid")
	}
	storeCount, err := requireExactInt(snap, "sqlite_store_count")
	if err != nil || storeCount != int64(len(workOrderStoreFilenames)) {
		return nil, errors.New("audit-snapshot-sqlite-stores-invalid")
	}
	for _, fn := range workOrderStoreFilenames {
		if _, err := requireSHA256(storesRaw, fn); err != nil {
			return nil, errors.New("audit-snapshot-sqlite-stores-invalid")
		}
	}
	if err := verifyHonestMaturity(snap, false); err != nil {
		return nil, err
	}
	declared, err := requireSHA256(snap, "audit_snapshot_digest")
	if err != nil {
		return nil, errors.New("audit-snapshot-digest-missing")
	}
	body := bodyWithoutKey(snap, "audit_snapshot_digest")
	recomputed, err := canonicalDigest(body)
	if err != nil {
		return nil, err
	}
	if recomputed != declared {
		return nil, errors.New("audit-snapshot-digest-tampered")
	}
	return map[string]any{
		"verified":              true,
		"witness_language":      "go",
		"format":                formatWorkOrderAudit,
		"tenant_id":             tenantID,
		"work_order_id":         woID,
		"sqlite_store_count":    storeCount,
		"audit_snapshot_digest": declared,
	}, nil
}

func runCLI(args []string, stdout, stderr io.Writer) int {
	if len(args) != 2 {
		fmt.Fprintln(stderr, "usage: veronica-witness-go <verify-agent-audit|verify-module-audit|verify-workorder-audit> <file>")
		return 2
	}
	cmd, path := args[0], args[1]
	obj, err := readJSONObjectNoSymlink(path)
	if err != nil {
		fmt.Fprintln(stderr, err.Error())
		return 1
	}
	var res map[string]any
	switch cmd {
	case "verify-agent-audit":
		res, err = verifyAgentAuditSnapshot(obj)
	case "verify-module-audit":
		res, err = verifyModuleAuditSnapshot(obj)
	case "verify-workorder-audit":
		res, err = verifyWorkOrderAuditSnapshot(obj)
	default:
		fmt.Fprintf(stderr, "unknown-command:%s\n", cmd)
		return 2
	}
	if err != nil {
		fmt.Fprintln(stderr, err.Error())
		return 1
	}
	var buf bytes.Buffer
	if err := writeCanonicalJSON(&buf, res); err != nil {
		fmt.Fprintln(stderr, err.Error())
		return 1
	}
	fmt.Fprintln(stdout, buf.String())
	return 0
}

func main() {
	os.Exit(runCLI(os.Args[1:], os.Stdout, os.Stderr))
}
