// Veronica Independent Second-Language Kernel Witness (Go, pure stdlib — CT681).
//
// Zero third-party Go modules. Independently recomputes canonical JSON SHA-256
// digests (byte-for-byte compatible with Python `json.dumps(sort_keys=True,
// separators=(',', ':'), ensure_ascii=False)`) and fail-closed verifies
// Veronica tamper-evident audit snapshots across language boundaries:
//   - verify-agent-audit     (veronica-governed-agent-audit-snapshot-v1)
//   - verify-module-audit    (veronica-ap00-module-audit-snapshot-v1)
//   - verify-workorder-audit (veronica-ap00-workorder-audit-snapshot-v1)
//   - verify-gate-submission    (veronica-c7-and-lock-gate-submission-v1)
//   - verify-handoff-packet     (veronica-handoff-packet-v1)
//   - verify-a3-container-stack (veronica-ap00-a3-container-stack-v1)
//   - verify-c7-blockers        (veronica-c7-blocker-closure-dossier-v1)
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
	formatGateSubmission   = "veronica-c7-and-lock-gate-submission-v1"
	formatHandoffPacket    = "veronica-handoff-packet-v1"
	formatA3ContainerStack = "veronica-ap00-a3-container-stack-v1"
	formatC7BlockerDossier = "veronica-c7-blocker-closure-dossier-v1"
	targetEnvScopeA2       = "option-a2-readonly-container-linux-arm64-amd64"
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
	} else if len(mat) != 7 {
		return errors.New("maturity-extra-keys-rejected")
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

func verifyHandoffPacket(packet map[string]any) (map[string]any, error) {
	fmtVal, err := requireString(packet, "format")
	if err != nil || fmtVal != formatHandoffPacket {
		return nil, errors.New("handoff-packet-format-invalid")
	}
	declared, err := requireSHA256(packet, "handoff_packet_digest")
	if err != nil {
		return nil, errors.New("handoff-packet-digest-missing")
	}
	body := bodyWithoutKey(packet, "handoff_packet_digest")
	recomputed, err := canonicalDigest(body)
	if err != nil {
		return nil, err
	}
	if recomputed != declared {
		return nil, errors.New("handoff-packet-tampered")
	}
	matRaw, ok := packet["maturity"].(map[string]any)
	if !ok {
		return nil, errors.New("handoff-packet-maturity-invalid")
	}
	reqFlags := []string{
		"ready_for_formal_gate",
		"formal_contract_gate_passed",
		"contract_issued",
		"application_dependency_lock_passed",
		"platform_integration_gate_passed",
		"deployment_qualified",
		"production_approved",
	}
	for _, flag := range reqFlags {
		v, ok := matRaw[flag].(bool)
		if !ok || v {
			return nil, fmt.Errorf("handoff-packet-maturity-flag-invalid:%s", flag)
		}
	}
	parents, err := requireExactInt(matRaw, "original_parents_open")
	if err != nil || parents != 8600 {
		return nil, errors.New("handoff-packet-maturity-counts-invalid")
	}
	r36, err := requireString(matRaw, "r36_49_formal_status")
	if err != nil || r36 != "not_executed" {
		return nil, errors.New("handoff-packet-maturity-counts-invalid")
	}
	return map[string]any{
		"verified":              true,
		"witness_language":      "go",
		"format":                formatHandoffPacket,
		"handoff_packet_digest": declared,
	}, nil
}

func validateEmbeddedA2Docker(a2 map[string]any) error {
	declared, err := requireSHA256(a2, "a2_docker_report_digest")
	if err != nil {
		return errors.New("submission-bundle-a2-docker-digest-tampered")
	}
	raw := bodyWithoutKey(a2, "a2_docker_report_digest")
	expectedKeys := map[string]bool{
		"verified": true, "platform": true, "readonly_rootfs_verified": true,
		"ed25519_auth_verified": true, "body_limit_413_verified": true,
		"sigkill_recovery_verified": true, "audit_snapshot_digest": true,
		"module_audit_snapshot_digest": true,
	}
	if len(raw) != len(expectedKeys) {
		return errors.New("submission-a2-docker-shape")
	}
	for k := range raw {
		if !expectedKeys[k] {
			return errors.New("submission-a2-docker-shape")
		}
	}
	for _, flag := range []string{
		"verified", "readonly_rootfs_verified", "ed25519_auth_verified",
		"body_limit_413_verified", "sigkill_recovery_verified",
	} {
		v, ok := raw[flag].(bool)
		if !ok || !v {
			return fmt.Errorf("submission-a2-docker-flag:%s", flag)
		}
	}
	plat, err := requireString(raw, "platform")
	if err != nil || plat == "" {
		return errors.New("submission-a2-docker-platform")
	}
	for _, dk := range []string{"audit_snapshot_digest", "module_audit_snapshot_digest"} {
		if _, err := requireSHA256(raw, dk); err != nil {
			return fmt.Errorf("submission-a2-docker-%s", dk)
		}
	}
	recomputed, err := canonicalDigest(raw)
	if err != nil || recomputed != declared {
		return errors.New("submission-bundle-a2-docker-digest-tampered")
	}
	return nil
}

func verifyGateSubmissionBundle(bundle map[string]any) (map[string]any, error) {
	declared, err := requireSHA256(bundle, "submission_bundle_digest")
	if err != nil {
		return nil, errors.New("submission-bundle-digest-format")
	}
	body := bodyWithoutKey(bundle, "submission_bundle_digest")
	expectedKeys := map[string]bool{
		"format": true, "blueprint_revision": true, "blueprint_digest": true,
		"manifest_digest": true, "dependency_lock_baseline": true,
		"runtime_candidate_lock": true, "external_target_env_handoff": true,
		"external_a2_docker_evidence": true, "signoff_checklist": true,
		"maturity": true,
	}
	_, a3Attached := body["external_a3_container_evidence"]
	if a3Attached {
		expectedKeys["external_a3_container_evidence"] = true
	}
	if len(body) != len(expectedKeys) {
		return nil, errors.New("submission-bundle-keys")
	}
	for k := range body {
		if !expectedKeys[k] {
			return nil, errors.New("submission-bundle-keys")
		}
	}
	fmtVal, err := requireString(body, "format")
	if err != nil || fmtVal != formatGateSubmission {
		return nil, errors.New("submission-bundle-format")
	}
	bpRev, err := requireString(body, "blueprint_revision")
	if err != nil || bpRev == "" {
		return nil, errors.New("submission-bundle-blueprint")
	}
	if _, err := requireSHA256(body, "blueprint_digest"); err != nil {
		return nil, errors.New("submission-bundle-blueprint_digest")
	}
	manifestDigest, err := requireSHA256(body, "manifest_digest")
	if err != nil {
		return nil, errors.New("submission-bundle-manifest_digest")
	}
	dlb, ok := body["dependency_lock_baseline"].(map[string]any)
	if !ok {
		return nil, errors.New("submission-bundle-dlb-shape")
	}
	rtDeps, err := requireExactInt(dlb, "runtime_dependency_count")
	if err != nil || rtDeps != 0 {
		return nil, errors.New("submission-bundle-unlocked-runtime-deps")
	}
	wheels, err := requireExactInt(dlb, "locked_wheel_count")
	if err != nil || wheels <= 0 {
		return nil, errors.New("submission-bundle-wheel-count")
	}
	for _, k := range []string{"lock_baseline_digest", "pyproject_sha256", "lock_file_sha256"} {
		if _, err := requireSHA256(dlb, k); err != nil {
			return nil, fmt.Errorf("submission-bundle-dlb-%s", k)
		}
	}
	rcl, ok := body["runtime_candidate_lock"].(map[string]any)
	if !ok {
		return nil, errors.New("submission-bundle-rcl-shape")
	}
	if st, err := requireString(rcl, "lock_status"); err != nil || st != "candidate_locked_pending_gate" {
		return nil, errors.New("submission-bundle-rcl-status")
	}
	for _, k := range []string{"runtime_lock_sha256", "runtime_lock_summary_digest"} {
		if _, err := requireSHA256(rcl, k); err != nil {
			return nil, fmt.Errorf("submission-bundle-rcl-%s", k)
		}
	}
	handoffAttached := body["external_target_env_handoff"] != nil
	if handoffAttached {
		h, ok := body["external_target_env_handoff"].(map[string]any)
		if !ok {
			return nil, errors.New("submission-bundle-handoff-invalid")
		}
		v, ok := h["verified"].(bool)
		if !ok || !v {
			return nil, errors.New("submission-bundle-handoff-invalid")
		}
		if _, err := requireSHA256(h, "handoff_packet_digest"); err != nil {
			return nil, errors.New("submission-bundle-handoff-invalid")
		}
	}
	a2Attached := body["external_a2_docker_evidence"] != nil
	if a2Attached {
		a2, ok := body["external_a2_docker_evidence"].(map[string]any)
		if !ok {
			return nil, errors.New("submission-bundle-a2-docker-shape")
		}
		if err := validateEmbeddedA2Docker(a2); err != nil {
			return nil, err
		}
	}
	if a3Attached {
		a3, ok := body["external_a3_container_evidence"].(map[string]any)
		if !ok {
			return nil, errors.New("submission-bundle-a3-container-shape")
		}
		a3Res, err := verifyA3ContainerStackReport(a3)
		if err != nil {
			return nil, fmt.Errorf("submission-bundle-a3-container-invalid:%w", err)
		}
		if a3Res["mode"] != "live_a3_container_stack" {
			return nil, errors.New("submission-bundle-a3-container-mode")
		}
	}
	cl, ok := body["signoff_checklist"].(map[string]any)
	if !ok || len(cl) != 2 {
		return nil, errors.New("submission-bundle-checklist-keys")
	}
	c7, okC7 := cl["c7_contract_artifact_gate"].(map[string]any)
	adl, okAdl := cl["application_dependency_lock_gate"].(map[string]any)
	if !okC7 || !okAdl {
		return nil, errors.New("submission-bundle-checklist-keys")
	}
	c7Status, _ := c7["status"].(string)
	c7Passed, ok1 := c7["formal_gate_passed"].(bool)
	c7Issued, ok2 := c7["contract_issued"].(bool)
	c7Handoff, ok3 := c7["external_handoff_attached"].(bool)
	c7BlockersRaw, ok4 := c7["explicit_blockers"].([]any)
	expectedBlockers := []string{
		"original_parents_open:8600",
		"r36_new_architecture_requirements_unexecuted:49",
		"target_environment_evidence_missing",
	}
	blockersMatch := ok4 && len(c7BlockersRaw) == len(expectedBlockers)
	if blockersMatch {
		for i, want := range expectedBlockers {
			if s, ok := c7BlockersRaw[i].(string); !ok || s != want {
				blockersMatch = false
				break
			}
		}
	}
	if c7Status != "pending_independent_signoff" || !ok1 || c7Passed || !ok2 || c7Issued || !ok3 || c7Handoff != handoffAttached || !blockersMatch {
		return nil, errors.New("submission-bundle-c7-checklist-violation")
	}
	adlStatus, _ := adl["status"].(string)
	adlPassed, ok5 := adl["application_dependency_lock_passed"].(bool)
	adlA2, ok6 := adl["external_a2_docker_attached"].(bool)
	adlA3Val, hasAdlA3 := adl["external_a3_container_attached"]
	adlA3OK := false
	if a3Attached {
		v, ok := adlA3Val.(bool)
		adlA3OK = hasAdlA3 && ok && v
	} else {
		adlA3OK = !hasAdlA3
	}
	if adlStatus != "pending_independent_signoff" || !ok5 || adlPassed || !ok6 || adlA2 != a2Attached || !adlA3OK {
		return nil, errors.New("submission-bundle-adl-checklist-violation")
	}
	if err := verifyHonestMaturity(body, true); err != nil {
		return nil, err
	}
	recomputed, err := canonicalDigest(body)
	if err != nil {
		return nil, err
	}
	if recomputed != declared {
		return nil, errors.New("submission-bundle-digest-tampered")
	}
	out := map[string]any{
		"verified":                    true,
		"witness_language":            "go",
		"format":                      formatGateSubmission,
		"submission_bundle_digest":    declared,
		"manifest_digest":             manifestDigest,
		"external_handoff_attached":   handoffAttached,
		"external_a2_docker_attached": a2Attached,
	}
	if a3Attached {
		out["external_a3_container_attached"] = true
	}
	return out, nil
}

func verifyA3ContainerStackReport(report map[string]any) (map[string]any, error) {
	declared, err := requireSHA256(report, "a3_container_stack_digest")
	if err != nil {
		return nil, errors.New("a3-container-stack-digest-missing")
	}
	body := bodyWithoutKey(report, "a3_container_stack_digest")

	fmtVal, err := requireString(body, "format")
	if err != nil || fmtVal != formatA3ContainerStack {
		return nil, errors.New("a3-container-stack-format-invalid")
	}
	bpRev, err := requireString(body, "blueprint_revision")
	if err != nil || bpRev != "veronica-blueprint-kernel-v1-revision-0036" {
		return nil, errors.New("a3-container-stack-blueprint-invalid")
	}
	mode, err := requireString(body, "mode")
	if err != nil || (mode != "contracts_only" && mode != "live_a3_container_stack") {
		return nil, errors.New("a3-container-stack-mode-invalid")
	}

	expectedKeys := map[string]bool{
		"format": true, "blueprint_revision": true, "mode": true,
		"verified": true, "contracts_verified": true, "lock_package_count": true,
		"contract_digests": true, "maturity": true,
	}
	liveBoolFlags := []string{
		"postgres_backend_verified",
		"ed25519_auth_verified",
		"unsigned_rejected_401",
		"cross_tenant_rejected_403",
		"read_only_rootfs_verified",
		"sigkill_cold_recovery_verified",
	}
	if mode == "live_a3_container_stack" {
		for _, f := range liveBoolFlags {
			expectedKeys[f] = true
		}
		expectedKeys["agent_audit_snapshot_digest"] = true
	}
	if len(body) != len(expectedKeys) {
		return nil, errors.New("a3-container-stack-keys-invalid")
	}
	for k := range body {
		if !expectedKeys[k] {
			return nil, errors.New("a3-container-stack-keys-invalid")
		}
	}

	for _, f := range []string{"verified", "contracts_verified"} {
		v, ok := body[f].(bool)
		if !ok || !v {
			return nil, fmt.Errorf("a3-container-stack-flag-invalid:%s", f)
		}
	}
	pkgCount, err := requireExactInt(body, "lock_package_count")
	if err != nil || pkgCount != 14 {
		return nil, errors.New("a3-container-stack-lock-count-invalid")
	}

	cd, ok := body["contract_digests"].(map[string]any)
	if !ok {
		return nil, errors.New("a3-container-stack-contract-digests-invalid")
	}
	expectedCDKeys := []string{
		"compose_a3_sha256",
		"dockerfile_a3_sha256",
		"dockerignore_a3_sha256",
		"requirements_a3_lock_sha256",
		"runtime_lock_summary_digest",
	}
	if len(cd) != len(expectedCDKeys) {
		return nil, errors.New("a3-container-stack-contract-digests-invalid")
	}
	for _, k := range expectedCDKeys {
		if _, err := requireSHA256(cd, k); err != nil {
			return nil, fmt.Errorf("a3-container-stack-contract-digest-invalid:%s", k)
		}
	}

	if mode == "live_a3_container_stack" {
		for _, f := range liveBoolFlags {
			v, ok := body[f].(bool)
			if !ok || !v {
				return nil, fmt.Errorf("a3-container-stack-flag-invalid:%s", f)
			}
		}
		if _, err := requireSHA256(body, "agent_audit_snapshot_digest"); err != nil {
			return nil, errors.New("a3-container-stack-agent-audit-digest-invalid")
		}
	}

	if err := verifyHonestMaturity(body, false); err != nil {
		return nil, err
	}
	recomputed, err := canonicalDigest(body)
	if err != nil {
		return nil, err
	}
	if recomputed != declared {
		return nil, errors.New("a3-container-stack-digest-tampered")
	}
	return map[string]any{
		"verified":                  true,
		"witness_language":          "go",
		"format":                    formatA3ContainerStack,
		"mode":                      mode,
		"lock_package_count":        pkgCount,
		"a3_container_stack_digest": declared,
	}, nil
}

func hasExactKeys(m map[string]any, keys []string) bool {
	if len(m) != len(keys) {
		return false
	}
	for _, k := range keys {
		if _, ok := m[k]; !ok {
			return false
		}
	}
	return true
}

func verifyC7BlockerClosureDossier(doc map[string]any) (map[string]any, error) {
	declared, err := requireSHA256(doc, "c7_blocker_dossier_digest")
	if err != nil {
		return nil, errors.New("c7-dossier-digest-format")
	}
	body := bodyWithoutKey(doc, "c7_blocker_dossier_digest")
	if !hasExactKeys(body, []string{
		"format", "decision_sequence", "target_environment_scope",
		"blueprint_revision", "blueprint_digest", "manifest_digest",
		"canonical_package_count",
		"blocker_b1_original_parents",
		"blocker_b2_r36_49_requirements",
		"blocker_b3_target_environment",
		"maturity",
	}) {
		return nil, errors.New("c7-dossier-keys")
	}
	if fmtVal, err := requireString(body, "format"); err != nil || fmtVal != formatC7BlockerDossier {
		return nil, errors.New("c7-dossier-format")
	}
	decSeq, err := requireString(body, "decision_sequence")
	if err != nil || decSeq != "G1-A+G2-A" {
		return nil, errors.New("c7-dossier-decision-sequence")
	}
	if scope, err := requireString(body, "target_environment_scope"); err != nil || scope != targetEnvScopeA2 {
		return nil, errors.New("c7-dossier-target-scope")
	}
	if bpRev, err := requireString(body, "blueprint_revision"); err != nil || bpRev == "" {
		return nil, errors.New("c7-dossier-blueprint")
	}
	if _, err := requireSHA256(body, "blueprint_digest"); err != nil {
		return nil, errors.New("c7-dossier-blueprint_digest")
	}
	manDig, err := requireSHA256(body, "manifest_digest")
	if err != nil {
		return nil, errors.New("c7-dossier-manifest_digest")
	}
	if pkgCount, err := requireExactInt(body, "canonical_package_count"); err != nil || pkgCount != 31 {
		return nil, errors.New("c7-dossier-pkg-count")
	}

	b1, ok := body["blocker_b1_original_parents"].(map[string]any)
	if !ok || !hasExactKeys(b1, []string{
		"blocker_id", "inventory_sha256", "table_count",
		"unique_parents_total", "r36_named_parents_total", "unmapped_parents_total",
		"formal_status", "ready_for_independent_c7_signoff",
	}) {
		return nil, errors.New("c7-dossier-b1-invalid")
	}
	b1ID, err1 := requireString(b1, "blocker_id")
	_, err2 := requireSHA256(b1, "inventory_sha256")
	b1Tables, err3 := requireExactInt(b1, "table_count")
	b1Orig, err4 := requireExactInt(b1, "unique_parents_total")
	b1Named, err5 := requireExactInt(b1, "r36_named_parents_total")
	b1Unmap, err6 := requireExactInt(b1, "unmapped_parents_total")
	b1Status, err7 := requireString(b1, "formal_status")
	b1Ready, okB1Ready := b1["ready_for_independent_c7_signoff"].(bool)
	if err1 != nil || err2 != nil || err3 != nil || err4 != nil || err5 != nil || err6 != nil || err7 != nil ||
		b1ID != "original_parents_open:8600" ||
		b1Tables != 13 || b1Orig != 8600 || b1Named != 8600 || b1Unmap != 0 ||
		b1Status != "open" || !okB1Ready || !b1Ready {
		return nil, errors.New("c7-dossier-b1-invalid")
	}

	b2, ok := body["blocker_b2_r36_49_requirements"].(map[string]any)
	if !ok || !hasExactKeys(b2, []string{
		"blocker_id", "coverage_map_sha256", "requirement_count",
		"total_mapped_path_refs", "unique_mapped_test_file_count",
		"formal_status", "ready_for_independent_c7_signoff",
	}) {
		return nil, errors.New("c7-dossier-b2-invalid")
	}
	b2ID, err1 := requireString(b2, "blocker_id")
	_, err2 = requireSHA256(b2, "coverage_map_sha256")
	b2Count, err3 := requireExactInt(b2, "requirement_count")
	b2Refs, err4 := requireExactInt(b2, "total_mapped_path_refs")
	b2Tests, err5 := requireExactInt(b2, "unique_mapped_test_file_count")
	b2Status, err6 := requireString(b2, "formal_status")
	b2Ready, okB2Ready := b2["ready_for_independent_c7_signoff"].(bool)
	if err1 != nil || err2 != nil || err3 != nil || err4 != nil || err5 != nil || err6 != nil ||
		b2ID != "r36_new_architecture_requirements_unexecuted:49" ||
		b2Count != 49 || b2Refs <= 0 || b2Tests <= 0 ||
		b2Status != "not_executed" || !okB2Ready || !b2Ready {
		return nil, errors.New("c7-dossier-b2-invalid")
	}

	b3, ok := body["blocker_b3_target_environment"].(map[string]any)
	if !ok || !hasExactKeys(b3, []string{
		"blocker_id", "external_handoff_attached", "target_env_evidence_attached",
		"handoff_packet_digest", "formal_status", "ready_for_independent_c7_signoff",
	}) {
		return nil, errors.New("c7-dossier-b3-invalid")
	}
	b3ID, err1 := requireString(b3, "blocker_id")
	extAtt, okExt := b3["external_handoff_attached"].(bool)
	tEnvAtt, okTEnv := b3["target_env_evidence_attached"].(bool)
	b3Ready, okB3Ready := b3["ready_for_independent_c7_signoff"].(bool)
	b3Status, err2 := requireString(b3, "formal_status")
	if err1 != nil || err2 != nil || !okExt || !okTEnv || !okB3Ready ||
		b3ID != "target_environment_evidence_missing" || b3Status != "not_executed" {
		return nil, errors.New("c7-dossier-b3-invalid")
	}
	if extAtt {
		if _, err := requireSHA256(b3, "handoff_packet_digest"); err != nil || b3Ready != tEnvAtt {
			return nil, errors.New("c7-dossier-b3-handoff-invalid")
		}
	} else {
		if b3["handoff_packet_digest"] != nil || tEnvAtt || b3Ready {
			return nil, errors.New("c7-dossier-b3-handoff-invalid")
		}
	}

	if err := verifyHonestMaturity(body, true); err != nil {
		return nil, err
	}
	recomputed, err := canonicalDigest(body)
	if err != nil {
		return nil, err
	}
	if recomputed != declared {
		return nil, errors.New("c7-dossier-digest-tampered")
	}
	return map[string]any{
		"verified":                             true,
		"witness_language":                     "go",
		"format":                               formatC7BlockerDossier,
		"decision_sequence":                    decSeq,
		"c7_blocker_dossier_digest":            declared,
		"manifest_digest":                      manDig,
		"external_handoff_attached":            extAtt,
		"target_env_evidence_attached":         tEnvAtt,
		"all_three_blockers_ready_for_signoff": b1Ready && b2Ready && b3Ready,
	}, nil
}

func runCLI(args []string, stdout, stderr io.Writer) int {
	if len(args) != 2 {
		fmt.Fprintln(stderr, "usage: veronica-witness-go <verify-agent-audit|verify-module-audit|verify-workorder-audit|verify-gate-submission|verify-handoff-packet|verify-a3-container-stack|verify-c7-blockers> <file>")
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
	case "verify-gate-submission":
		res, err = verifyGateSubmissionBundle(obj)
	case "verify-handoff-packet":
		res, err = verifyHandoffPacket(obj)
	case "verify-a3-container-stack":
		res, err = verifyA3ContainerStackReport(obj)
	case "verify-c7-blockers":
		res, err = verifyC7BlockerClosureDossier(obj)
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
