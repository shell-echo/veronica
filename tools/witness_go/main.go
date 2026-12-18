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
//   - verify-kernel-freeze-chain       (veronica-r36-kernel-freeze-chain-v1)
//   - verify-gate-evidence             (veronica-r36-gate-evidence-v1)
//   - verify-freeze-readiness-dossier  (veronica-r36-freeze-readiness-dossier-v1)
//   - verify-signed-gate-bundle        (veronica-r36-signed-gate-bundle-v1, Ed25519)
//   - verify-deployment-qualification  (veronica-r36-deployment-qualification-v1)
//   - verify-production-readiness      (veronica-r36-production-readiness-v1)
//
// Honesty boundary: local AP00 cross-language witness; does NOT alter formal Gate status.
package main

import (
	"bytes"
	"crypto/ed25519"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"math"
	"os"
	"regexp"
	"sort"
	"strconv"
	"strings"
	"time"
	"unicode/utf8"
)

const (
	formatAgentAudit             = "veronica-governed-agent-audit-snapshot-v1"
	formatModuleAudit            = "veronica-ap00-module-audit-snapshot-v1"
	formatWorkOrderAudit         = "veronica-ap00-workorder-audit-snapshot-v1"
	formatGateSubmission         = "veronica-c7-and-lock-gate-submission-v1"
	formatHandoffPacket          = "veronica-handoff-packet-v1"
	formatA3ContainerStack       = "veronica-ap00-a3-container-stack-v1"
	formatC7BlockerDossier       = "veronica-c7-blocker-closure-dossier-v1"
	formatKernelBaseline         = "veronica-r36-kernel-baseline-revision-v1"
	formatKernelFreezeChain      = "veronica-r36-kernel-freeze-chain-v1"
	formatGateEvidence           = "veronica-r36-gate-evidence-v1"
	formatFreezeReadinessDossier = "veronica-r36-freeze-readiness-dossier-v1"
	formatGateKeyring            = "veronica-r36-gate-keyring-v1"
	formatGateResult             = "veronica-r36-gate-result-v1"
	formatSignedGateResult       = "veronica-r36-signed-gate-result-v1"
	formatSignedGateBundle       = "veronica-r36-signed-gate-bundle-v1"
	formatDeploymentQual         = "veronica-r36-deployment-qualification-v1"
	dqSubjectBranch              = "DeploymentQualificationSubjectRevision"
	formatProductionReadiness    = "veronica-r36-production-readiness-v1"
	prSubjectBranch              = "ProductionReadinessSubjectRevision"
	gateSigDomainPrefix          = "veronica-r36-gate-result-sig-v1"
	gateSigAlgorithm             = "ed25519"
	gateEvidenceSubjectBranch    = "KernelBaselineRevision"
	targetEnvScopeA2             = "option-a2-readonly-container-linux-arm64-amd64"
	maxWitnessFileBytes          = 16 * 1024 * 1024
	maxWitnessJSONDepth          = 64
	maxWitnessJSONIntDigits      = 4300
)

var (
	sha256Re    = regexp.MustCompile(`^sha256:[0-9a-f]{64}$`)
	safeIDRe    = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$`)
	utcISORe    = regexp.MustCompile(`^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z$`)
	targetIDRe  = regexp.MustCompile(`^[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}$`)
	platformRe  = regexp.MustCompile(`^[a-z0-9_]+/[a-z0-9_]+$`)
	checkIDRe   = regexp.MustCompile(`^[A-Z]{2,8}-[0-9]{2,3}$`)
	pubKeyHexRe = regexp.MustCompile(`^[0-9a-f]{64}$`)
	sigHexRe    = regexp.MustCompile(`^[0-9a-f]{128}$`)

	supportedEvidenceGates = map[string]bool{
		"SecurityGate":               true,
		"ReliabilityGate":            true,
		"CompatibilityEvolutionGate": true,
	}
	orderedEvidenceGates = []string{
		"SecurityGate",
		"ReliabilityGate",
		"CompatibilityEvolutionGate",
	}

	r36GateCatalog = []struct {
		name   string
		branch string
		preds  []string
	}{
		{"ContractArtifactGate", "ContractRevision", nil},
		{"ApplicationDependencyLockGate", "ApplicationDependencyLockRevision", []string{"ContractArtifactGate"}},
		{"ApplicationBaselineGate", "ApplicationBaselineRevision", []string{"ContractArtifactGate", "ApplicationDependencyLockGate"}},
		{"PlatformIntegrationGate", "PlatformIntegrationRevision", []string{"ContractArtifactGate", "ApplicationDependencyLockGate", "ApplicationBaselineGate"}},
		{"ExtensionFreezeGate", "ExtensionQualificationSubjectRevision", []string{"ApplicationBaselineGate", "PlatformIntegrationGate"}},
		{"ReliabilityGate", "KernelBaselineRevision", []string{"PlatformIntegrationGate"}},
		{"SecurityGate", "KernelBaselineRevision", []string{"PlatformIntegrationGate"}},
		{"CompatibilityEvolutionGate", "KernelBaselineRevision", []string{"PlatformIntegrationGate"}},
		{"KernelFreezeGate", "KernelBaselineRevision", []string{
			"ContractArtifactGate", "ApplicationDependencyLockGate", "ApplicationBaselineGate",
			"PlatformIntegrationGate", "ExtensionFreezeGate", "ReliabilityGate",
			"SecurityGate", "CompatibilityEvolutionGate",
		}},
	}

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

func canonicalizeJSONFloat(f float64) (string, error) {
	if math.IsNaN(f) || math.IsInf(f, 0) {
		return "", errors.New("witness-non-finite-float")
	}
	abs := math.Abs(f)
	if abs != 0 && (abs < 1e-4 || abs >= 1e16) {
		return strconv.FormatFloat(f, 'e', -1, 64), nil
	}
	s := strconv.FormatFloat(f, 'f', -1, 64)
	if !strings.Contains(s, ".") {
		s += ".0"
	}
	return s, nil
}

func canonicalizeJSONNumber(raw string) (string, error) {
	if raw == "" {
		return "", errors.New("witness-invalid-json-number")
	}
	if !strings.ContainsAny(raw, ".eE") {
		digits := strings.TrimPrefix(raw, "-")
		if len(digits) > maxWitnessJSONIntDigits {
			return "", errors.New("witness-json-integer-digits-exceeded")
		}
		if raw == "-0" {
			return "0", nil
		}
		return raw, nil
	}
	f, err := strconv.ParseFloat(raw, 64)
	if err != nil {
		return "", fmt.Errorf("witness-invalid-json-number:%w", err)
	}
	return canonicalizeJSONFloat(f)
}

func parseHex4(b []byte) (uint16, bool) {
	if len(b) < 4 {
		return 0, false
	}
	var out uint16
	for i := 0; i < 4; i++ {
		c := b[i]
		var v uint16
		switch {
		case c >= '0' && c <= '9':
			v = uint16(c - '0')
		case c >= 'a' && c <= 'f':
			v = uint16(c - 'a' + 10)
		case c >= 'A' && c <= 'F':
			v = uint16(c - 'A' + 10)
		default:
			return 0, false
		}
		out = (out << 4) | v
	}
	return out, true
}

func validateNoUnpairedSurrogates(raw []byte) error {
	inString := false
	for i := 0; i < len(raw); i++ {
		ch := raw[i]
		if !inString {
			if ch == '"' {
				inString = true
			}
			continue
		}
		if ch == '"' {
			inString = false
			continue
		}
		if ch != '\\' {
			continue
		}
		if i+1 >= len(raw) {
			return errors.New("witness-invalid-json:unterminated-escape")
		}
		esc := raw[i+1]
		if esc != 'u' {
			i++
			continue
		}
		if i+6 > len(raw) {
			return errors.New("witness-invalid-json:truncated-unicode-escape")
		}
		code, ok := parseHex4(raw[i+2 : i+6])
		if !ok {
			return errors.New("witness-invalid-json:invalid-unicode-escape")
		}
		if code >= 0xDC00 && code <= 0xDFFF {
			return errors.New("witness-invalid-unicode-surrogate")
		}
		if code >= 0xD800 && code <= 0xDBFF {
			if i+12 > len(raw) || raw[i+6] != '\\' || raw[i+7] != 'u' {
				return errors.New("witness-invalid-unicode-surrogate")
			}
			low, okLow := parseHex4(raw[i+8 : i+12])
			if !okLow || low < 0xDC00 || low > 0xDFFF {
				return errors.New("witness-invalid-unicode-surrogate")
			}
			i += 11
			continue
		}
		i += 5
	}
	return nil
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
		norm, err := canonicalizeJSONNumber(val.String())
		if err != nil {
			return err
		}
		buf.WriteString(norm)
		return nil
	case int:
		buf.WriteString(strconv.Itoa(val))
		return nil
	case int64:
		buf.WriteString(strconv.FormatInt(val, 10))
		return nil
	case float64:
		norm, err := canonicalizeJSONFloat(val)
		if err != nil {
			return err
		}
		buf.WriteString(norm)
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

func decodeStrictJSONValue(dec *json.Decoder, depth int) (any, error) {
	if depth > maxWitnessJSONDepth {
		return nil, errors.New("witness-json-depth-exceeded")
	}
	tok, err := dec.Token()
	if err != nil {
		return nil, fmt.Errorf("witness-invalid-json:%w", err)
	}
	switch t := tok.(type) {
	case json.Delim:
		switch t {
		case '{':
			obj := make(map[string]any)
			for dec.More() {
				keyTok, err := dec.Token()
				if err != nil {
					return nil, fmt.Errorf("witness-invalid-json:%w", err)
				}
				key, ok := keyTok.(string)
				if !ok {
					return nil, errors.New("witness-invalid-json:non-string-key")
				}
				if _, exists := obj[key]; exists {
					return nil, fmt.Errorf("witness-duplicate-json-key:%s", key)
				}
				val, err := decodeStrictJSONValue(dec, depth+1)
				if err != nil {
					return nil, err
				}
				obj[key] = val
			}
			endTok, err := dec.Token()
			if err != nil || endTok != json.Delim('}') {
				return nil, errors.New("witness-invalid-json:unclosed-object")
			}
			return obj, nil
		case '[':
			arr := make([]any, 0)
			for dec.More() {
				val, err := decodeStrictJSONValue(dec, depth+1)
				if err != nil {
					return nil, err
				}
				arr = append(arr, val)
			}
			endTok, err := dec.Token()
			if err != nil || endTok != json.Delim(']') {
				return nil, errors.New("witness-invalid-json:unclosed-array")
			}
			return arr, nil
		default:
			return nil, fmt.Errorf("witness-invalid-json:unexpected-delim:%v", t)
		}
	case json.Number:
		rawNum := t.String()
		if !strings.ContainsAny(rawNum, ".eE") {
			digits := strings.TrimPrefix(rawNum, "-")
			if len(digits) > maxWitnessJSONIntDigits {
				return nil, errors.New("witness-json-integer-digits-exceeded")
			}
		}
		return t, nil
	case string, bool, nil:
		return t, nil
	default:
		return nil, fmt.Errorf("witness-invalid-json:unsupported-token:%T", t)
	}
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
	if info.Size() > maxWitnessFileBytes {
		return nil, errors.New("witness-file-too-large")
	}
	f, err := os.Open(path)
	if err != nil {
		return nil, fmt.Errorf("witness-file-read-failed:%w", err)
	}
	defer f.Close()
	fInfo, err := f.Stat()
	if err != nil {
		return nil, fmt.Errorf("witness-file-stat-failed:%w", err)
	}
	if !fInfo.Mode().IsRegular() || !os.SameFile(info, fInfo) {
		return nil, errors.New("witness-not-regular-file")
	}
	if fInfo.Size() > maxWitnessFileBytes {
		return nil, errors.New("witness-file-too-large")
	}
	raw, err := io.ReadAll(io.LimitReader(f, maxWitnessFileBytes+1))
	if err != nil {
		return nil, fmt.Errorf("witness-file-read-failed:%w", err)
	}
	if len(raw) > maxWitnessFileBytes {
		return nil, errors.New("witness-file-too-large")
	}
	if !utf8.Valid(raw) {
		return nil, errors.New("witness-invalid-utf8")
	}
	if err := validateNoUnpairedSurrogates(raw); err != nil {
		return nil, err
	}
	dec := json.NewDecoder(bytes.NewReader(raw))
	dec.UseNumber()
	top, err := decodeStrictJSONValue(dec, 0)
	if err != nil {
		return nil, err
	}
	if _, err := dec.Token(); err != io.EOF {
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

func requireValidUTCISO(m map[string]any, key string) (string, error) {
	s, err := requireString(m, key)
	if err != nil || !utcISORe.MatchString(s) {
		return "", fmt.Errorf("%s-format", key)
	}
	t, err := time.Parse("2006-01-02T15:04:05Z", s)
	if err != nil || t.Year() < 1 || t.UTC().Format("2006-01-02T15:04:05Z") != s {
		return "", fmt.Errorf("%s-invalid-calendar-time", key)
	}
	return s, nil
}

func requireSortedUniqueStringList(m map[string]any, key string, pat *regexp.Regexp, allowEmpty bool) ([]string, error) {
	raw, ok := m[key].([]any)
	if !ok {
		return nil, fmt.Errorf("%s-list-type", key)
	}
	if !allowEmpty && len(raw) == 0 {
		return nil, fmt.Errorf("%s-empty", key)
	}
	out := make([]string, 0, len(raw))
	for i, item := range raw {
		s, ok := item.(string)
		if !ok || !pat.MatchString(s) {
			return nil, fmt.Errorf("%s-item-invalid", key)
		}
		if i > 0 && !(out[i-1] < s) {
			return nil, fmt.Errorf("%s-not-sorted-unique", key)
		}
		out = append(out, s)
	}
	return out, nil
}

func stringSlicesEqual(raw any, want []string) bool {
	arr, ok := raw.([]any)
	if !ok || len(arr) != len(want) {
		return false
	}
	for i, w := range want {
		s, ok := arr[i].(string)
		if !ok || s != w {
			return false
		}
	}
	return true
}

func verifyKernelBaselineRevision(doc map[string]any) (string, error) {
	declared, err := requireSHA256(doc, "kernel_baseline_digest")
	if err != nil {
		return "", errors.New("kernel-baseline-digest-format")
	}
	body := bodyWithoutKey(doc, "kernel_baseline_digest")
	if !hasExactKeys(body, []string{
		"format", "blueprint_revision", "blueprint_digest",
		"contract_manifest_digest", "canonical_package_count",
		"lock_baseline_digest", "runtime_lock_digests",
		"k8s_a3_contracts_digest", "public_extension_targets",
		"first_baseline_rule", "supported_predecessor_digests",
		"supported_platforms", "maturity",
	}) {
		return "", errors.New("kernel-baseline-keys")
	}
	if fmtVal, err := requireString(body, "format"); err != nil || fmtVal != formatKernelBaseline {
		return "", errors.New("kernel-baseline-format")
	}
	if bpRev, err := requireString(body, "blueprint_revision"); err != nil || strings.TrimSpace(bpRev) == "" {
		return "", errors.New("kernel-baseline-bp-rev")
	}
	for _, k := range []string{"blueprint_digest", "contract_manifest_digest", "lock_baseline_digest", "k8s_a3_contracts_digest"} {
		if _, err := requireSHA256(body, k); err != nil {
			return "", fmt.Errorf("kernel-baseline-%s", k)
		}
	}
	if pkgCount, err := requireExactInt(body, "canonical_package_count"); err != nil || pkgCount <= 0 {
		return "", errors.New("kernel-baseline-package-count")
	}
	rtLocks, ok := body["runtime_lock_digests"].(map[string]any)
	if !ok || !hasExactKeys(rtLocks, []string{"A2", "A3"}) {
		return "", errors.New("kernel-baseline-runtime-locks")
	}
	for _, k := range []string{"A2", "A3"} {
		if _, err := requireSHA256(rtLocks, k); err != nil {
			return "", fmt.Errorf("kernel-baseline-runtime-lock-%s", k)
		}
	}
	if _, err := requireSortedUniqueStringList(body, "public_extension_targets", targetIDRe, true); err != nil {
		return "", errors.New("kernel-baseline-targets")
	}
	firstRule, ok := body["first_baseline_rule"].(bool)
	if !ok {
		return "", errors.New("kernel-baseline-first-rule")
	}
	preds, err := requireSortedUniqueStringList(body, "supported_predecessor_digests", sha256Re, true)
	if err != nil {
		return "", errors.New("kernel-baseline-predecessors")
	}
	if firstRule && len(preds) != 0 {
		return "", errors.New("kernel-baseline-first-rule-forbids-predecessors")
	}
	if !firstRule && len(preds) == 0 {
		return "", errors.New("kernel-baseline-non-first-requires-predecessors")
	}
	for _, p := range preds {
		if p == declared {
			return "", errors.New("kernel-baseline-self-predecessor-cycle")
		}
	}
	if _, err := requireSortedUniqueStringList(body, "supported_platforms", platformRe, false); err != nil {
		return "", errors.New("kernel-baseline-platforms")
	}
	if err := verifyHonestMaturity(body, true); err != nil {
		return "", err
	}
	recomputed, err := canonicalDigest(body)
	if err != nil {
		return "", err
	}
	if recomputed != declared {
		return "", errors.New("kernel-baseline-digest-tampered")
	}
	return declared, nil
}

func verifyKernelFreezeChainReport(doc map[string]any) (map[string]any, error) {
	declared, err := requireSHA256(doc, "chain_evaluation_digest")
	if err != nil {
		return nil, errors.New("kernel-freeze-chain-digest-format")
	}
	body := bodyWithoutKey(doc, "chain_evaluation_digest")
	if !hasExactKeys(body, []string{
		"format", "as_of_utc", "kernel_baseline", "gate_evaluations",
		"passed_predecessor_count", "missing_predecessor_gates",
		"failing_or_invalid_predecessor_gates",
		"all_eight_predecessors_passed", "kernel_freeze_gate_passed",
		"eligible_for_freeze_decision", "public_activation_created",
		"production_approved", "maturity",
	}) {
		return nil, errors.New("kernel-freeze-chain-keys")
	}
	if fmtVal, err := requireString(body, "format"); err != nil || fmtVal != formatKernelFreezeChain {
		return nil, errors.New("kernel-freeze-chain-format")
	}
	if _, err := requireValidUTCISO(body, "as_of_utc"); err != nil {
		return nil, errors.New("chain-as-of-utc-invalid")
	}
	kb, ok := body["kernel_baseline"].(map[string]any)
	if !ok {
		return nil, errors.New("kernel-baseline-shape")
	}
	kbDigest, err := verifyKernelBaselineRevision(kb)
	if err != nil {
		return nil, err
	}

	catalog := r36GateCatalog
	allowedStatuses := map[string]bool{
		"passed": true, "missing": true, "invalid": true,
		"revoked": true, "expired": true, "failed": true, "unresolved": true,
	}

	evals, ok := body["gate_evaluations"].([]any)
	if !ok || len(evals) != len(catalog) {
		return nil, errors.New("kernel-freeze-chain-evals-length")
	}
	activeByGate := make(map[string]bool, len(catalog))
	seenDigests := make(map[string]bool, len(catalog))
	var passedPredCount int64
	missingPreds := []string{}
	failingPreds := []string{}
	kfPassed := false

	for idx, spec := range catalog {
		entry, ok := evals[idx].(map[string]any)
		if !ok || !hasExactKeys(entry, []string{
			"gate_name", "subject_branch", "status",
			"active_passed", "reason", "gate_result_digest",
		}) {
			return nil, fmt.Errorf("kernel-freeze-eval-keys:%d", idx)
		}
		if gname, err := requireString(entry, "gate_name"); err != nil || gname != spec.name {
			return nil, fmt.Errorf("kernel-freeze-eval-order:%d", idx)
		}
		if br, err := requireString(entry, "subject_branch"); err != nil || br != spec.branch {
			return nil, fmt.Errorf("kernel-freeze-eval-branch:%s", spec.name)
		}
		st, err := requireString(entry, "status")
		if err != nil || !allowedStatuses[st] {
			return nil, fmt.Errorf("kernel-freeze-eval-status:%s", spec.name)
		}
		act, ok := entry["active_passed"].(bool)
		if !ok {
			return nil, fmt.Errorf("kernel-freeze-eval-active-type:%s", spec.name)
		}
		reason, err := requireString(entry, "reason")
		if err != nil || strings.TrimSpace(reason) == "" {
			return nil, fmt.Errorf("kernel-freeze-eval-reason:%s", spec.name)
		}
		dig, ok := entry["gate_result_digest"].(string)
		if !ok {
			return nil, fmt.Errorf("kernel-freeze-eval-digest-type:%s", spec.name)
		}
		if st == "missing" {
			if dig != "" {
				return nil, fmt.Errorf("kernel-freeze-eval-missing-digest:%s", spec.name)
			}
			if reason != "gate-result-missing" {
				return nil, fmt.Errorf("kernel-freeze-eval-missing-reason:%s", spec.name)
			}
		} else {
			if !sha256Re.MatchString(dig) {
				return nil, fmt.Errorf("kernel-freeze-eval-present-digest:%s", spec.name)
			}
			if dig == kbDigest {
				return nil, fmt.Errorf("kernel-freeze-eval-baseline-digest-borrowed:%s", spec.name)
			}
			if seenDigests[dig] {
				return nil, fmt.Errorf("kernel-freeze-eval-duplicate-digest:%s", spec.name)
			}
			seenDigests[dig] = true
		}
		if st == "passed" {
			if reason != "ok" || !act {
				return nil, fmt.Errorf("kernel-freeze-eval-passed-consistency:%s", spec.name)
			}
		} else {
			if reason == "ok" || act {
				return nil, fmt.Errorf("kernel-freeze-eval-nonpassed-consistency:%s", spec.name)
			}
		}
		if act {
			for _, p := range spec.preds {
				if !activeByGate[p] {
					return nil, fmt.Errorf("kernel-freeze-eval-pred-order-violation:%s", spec.name)
				}
			}
		}
		activeByGate[spec.name] = act
		if idx < 8 {
			if act {
				passedPredCount++
			} else if st == "missing" {
				missingPreds = append(missingPreds, spec.name)
			} else {
				failingPreds = append(failingPreds, spec.name)
			}
		} else {
			kfPassed = act
		}
	}

	allEight := passedPredCount == 8
	eligible := allEight && kfPassed

	if gotCnt, err := requireExactInt(body, "passed_predecessor_count"); err != nil || gotCnt != passedPredCount {
		return nil, errors.New("kernel-freeze-chain-passed-count")
	}
	if !stringSlicesEqual(body["missing_predecessor_gates"], missingPreds) {
		return nil, errors.New("kernel-freeze-chain-missing-list")
	}
	if !stringSlicesEqual(body["failing_or_invalid_predecessor_gates"], failingPreds) {
		return nil, errors.New("kernel-freeze-chain-failing-list")
	}
	if gotAll8, ok := body["all_eight_predecessors_passed"].(bool); !ok || gotAll8 != allEight {
		return nil, errors.New("kernel-freeze-chain-all-eight")
	}
	if gotKF, ok := body["kernel_freeze_gate_passed"].(bool); !ok || gotKF != kfPassed {
		return nil, errors.New("kernel-freeze-chain-kf-passed")
	}
	if gotElig, ok := body["eligible_for_freeze_decision"].(bool); !ok || gotElig != eligible {
		return nil, errors.New("kernel-freeze-chain-eligible")
	}
	if pubAct, ok := body["public_activation_created"].(bool); !ok || pubAct {
		return nil, errors.New("kernel-freeze-chain-public-activation-violation")
	}
	if prodApp, ok := body["production_approved"].(bool); !ok || prodApp {
		return nil, errors.New("kernel-freeze-chain-production-approved-violation")
	}
	if err := verifyHonestMaturity(body, true); err != nil {
		return nil, err
	}
	recomputed, err := canonicalDigest(body)
	if err != nil {
		return nil, err
	}
	if recomputed != declared {
		return nil, errors.New("kernel-freeze-chain-digest-tampered")
	}
	return map[string]any{
		"verified":                      true,
		"witness_language":              "go",
		"format":                        formatKernelFreezeChain,
		"kernel_baseline_digest":        kbDigest,
		"chain_evaluation_digest":       declared,
		"passed_predecessor_count":      passedPredCount,
		"all_eight_predecessors_passed": allEight,
		"eligible_for_freeze_decision":  eligible,
		"public_activation_created":     false,
		"production_approved":           false,
	}, nil
}

func verifyGateEvidenceBundle(doc map[string]any, expectedGate string, hasExpectedGate bool) (map[string]any, error) {
	if hasExpectedGate && !supportedEvidenceGates[expectedGate] {
		return nil, errors.New("gate-evidence-unsupported-expected-gate")
	}
	declared, err := requireSHA256(doc, "evidence_digest")
	if err != nil {
		return nil, errors.New("gate-evidence-invalid-digest-format")
	}
	body := bodyWithoutKey(doc, "evidence_digest")
	if !hasExactKeys(body, []string{
		"format",
		"gate_name",
		"subject_branch",
		"kernel_baseline_digest",
		"checks",
		"check_count",
		"passed_count",
		"failed_count",
		"all_checks_passed",
		"prototype_only",
		"formal_gate_passed",
		"maturity",
	}) {
		return nil, errors.New("gate-evidence-unexpected-or-missing-keys")
	}
	if fmtVal, err := requireString(body, "format"); err != nil || fmtVal != formatGateEvidence {
		return nil, errors.New("gate-evidence-format-mismatch")
	}
	gateName, err := requireString(body, "gate_name")
	if err != nil || !supportedEvidenceGates[gateName] {
		return nil, errors.New("gate-evidence-unsupported-gate")
	}
	if hasExpectedGate && gateName != expectedGate {
		return nil, errors.New("gate-evidence-gate-name-mismatch")
	}
	if sb, err := requireString(body, "subject_branch"); err != nil || sb != gateEvidenceSubjectBranch {
		return nil, errors.New("gate-evidence-subject-branch-mismatch")
	}
	kbDigest, err := requireSHA256(body, "kernel_baseline_digest")
	if err != nil {
		return nil, errors.New("gate-evidence-invalid-baseline-digest")
	}
	protoOnly, okProto := body["prototype_only"].(bool)
	if !okProto || !protoOnly {
		return nil, errors.New("gate-evidence-prototype-only-must-be-true")
	}
	formalPassed, okFormal := body["formal_gate_passed"].(bool)
	if !okFormal || formalPassed {
		return nil, errors.New("gate-evidence-formal-gate-must-be-false")
	}
	if err := verifyHonestMaturity(body, true); err != nil {
		return nil, err
	}

	checksRaw, okChecks := body["checks"].([]any)
	if !okChecks || len(checksRaw) == 0 {
		return nil, errors.New("gate-evidence-checks-invalid")
	}
	seenIDs := make(map[string]bool, len(checksRaw))
	var calcPassed int64
	for _, rawItem := range checksRaw {
		item, ok := rawItem.(map[string]any)
		if !ok || !hasExactKeys(item, []string{"check_id", "domain", "passed", "detail"}) {
			return nil, errors.New("gate-evidence-check-entry-keys-invalid")
		}
		cid, err := requireString(item, "check_id")
		if err != nil || !checkIDRe.MatchString(cid) {
			return nil, errors.New("gate-evidence-check-id-invalid")
		}
		if seenIDs[cid] {
			return nil, fmt.Errorf("gate-evidence-duplicate-check-id:%s", cid)
		}
		seenIDs[cid] = true
		dom, err := requireString(item, "domain")
		if err != nil || strings.TrimSpace(dom) == "" {
			return nil, errors.New("gate-evidence-check-domain-invalid")
		}
		passed, okPassed := item["passed"].(bool)
		if !okPassed {
			return nil, errors.New("gate-evidence-check-passed-must-be-bool")
		}
		det, err := requireString(item, "detail")
		if err != nil || strings.TrimSpace(det) == "" {
			return nil, errors.New("gate-evidence-check-detail-invalid")
		}
		if passed {
			calcPassed++
		}
	}

	totalChecks := int64(len(checksRaw))
	calcFailed := totalChecks - calcPassed
	if cnt, err := requireExactInt(body, "check_count"); err != nil || cnt != totalChecks {
		return nil, errors.New("gate-evidence-check-count-mismatch")
	}
	if cnt, err := requireExactInt(body, "passed_count"); err != nil || cnt != calcPassed {
		return nil, errors.New("gate-evidence-passed-count-mismatch")
	}
	if cnt, err := requireExactInt(body, "failed_count"); err != nil || cnt != calcFailed {
		return nil, errors.New("gate-evidence-failed-count-mismatch")
	}
	allPassed, okAll := body["all_checks_passed"].(bool)
	if !okAll || allPassed != (calcFailed == 0) {
		return nil, errors.New("gate-evidence-all-passed-mismatch")
	}

	recomputed, err := canonicalDigest(body)
	if err != nil {
		return nil, err
	}
	if recomputed != declared {
		return nil, errors.New("gate-evidence-digest-tampered")
	}
	return map[string]any{
		"verified":               true,
		"witness_language":       "go",
		"format":                 formatGateEvidence,
		"gate_name":              gateName,
		"kernel_baseline_digest": kbDigest,
		"check_count":            totalChecks,
		"passed_count":           calcPassed,
		"failed_count":           calcFailed,
		"all_checks_passed":      allPassed,
		"evidence_digest":        declared,
		"prototype_only":         true,
		"formal_gate_passed":     false,
	}, nil
}

func expectedBoundSubjectDigest(kb map[string]any, kbDigest string, gateName string) (string, bool) {
	switch gateName {
	case "ContractArtifactGate":
		s, _ := kb["contract_manifest_digest"].(string)
		return s, true
	case "ApplicationDependencyLockGate":
		s, _ := kb["lock_baseline_digest"].(string)
		return s, true
	case "ReliabilityGate", "SecurityGate", "CompatibilityEvolutionGate", "KernelFreezeGate":
		return kbDigest, true
	default:
		return "", false
	}
}

func verifyFreezeReadinessDossier(doc map[string]any) (map[string]any, error) {
	declared, err := requireSHA256(doc, "freeze_readiness_dossier_digest")
	if err != nil {
		return nil, errors.New("freeze-dossier-invalid-digest-format")
	}
	body := bodyWithoutKey(doc, "freeze_readiness_dossier_digest")
	if !hasExactKeys(body, []string{
		"format",
		"kernel_baseline",
		"candidate_gate_evidences",
		"eight_predecessor_gates_matrix",
		"candidate_evidence_gate_count",
		"total_candidate_checks",
		"passed_candidate_checks",
		"all_candidate_evidence_passed",
		"prototype_only",
		"formal_kernel_freeze_passed",
		"public_activation_created",
		"production_approved",
		"maturity",
	}) {
		return nil, errors.New("freeze-dossier-unexpected-or-missing-keys")
	}
	if fmtVal, err := requireString(body, "format"); err != nil || fmtVal != formatFreezeReadinessDossier {
		return nil, errors.New("freeze-dossier-format-mismatch")
	}
	kb, ok := body["kernel_baseline"].(map[string]any)
	if !ok {
		return nil, errors.New("kernel-baseline-shape")
	}
	kbDigest, err := verifyKernelBaselineRevision(kb)
	if err != nil {
		return nil, err
	}

	evMap, ok := body["candidate_gate_evidences"].(map[string]any)
	if !ok || !hasExactKeys(evMap, orderedEvidenceGates) {
		return nil, errors.New("freeze-dossier-candidate-evidences-keys-invalid")
	}
	var calcTotal int64
	var calcPassed int64
	calcAllPassed := true
	seenEvDigests := make(map[string]bool, len(orderedEvidenceGates))
	evDigestsByGate := make(map[string]string, len(orderedEvidenceGates))

	for _, gateName := range orderedEvidenceGates {
		summary, ok := evMap[gateName].(map[string]any)
		if !ok || !hasExactKeys(summary, []string{
			"format",
			"gate_name",
			"kernel_baseline_digest",
			"check_count",
			"passed_count",
			"failed_count",
			"all_checks_passed",
			"evidence_digest",
			"prototype_only",
			"formal_gate_passed",
		}) {
			return nil, fmt.Errorf("freeze-dossier-summary-keys-invalid:%s", gateName)
		}
		if fVal, err := requireString(summary, "format"); err != nil || fVal != formatGateEvidence {
			return nil, fmt.Errorf("freeze-dossier-summary-format-invalid:%s", gateName)
		}
		if gVal, err := requireString(summary, "gate_name"); err != nil || gVal != gateName {
			return nil, fmt.Errorf("freeze-dossier-summary-gate-mismatch:%s", gateName)
		}
		if sKB, err := requireString(summary, "kernel_baseline_digest"); err != nil || sKB != kbDigest {
			return nil, fmt.Errorf("freeze-dossier-summary-baseline-mismatch:%s", gateName)
		}
		evDig, err := requireSHA256(summary, "evidence_digest")
		if err != nil {
			return nil, fmt.Errorf("freeze-dossier-summary-digest-invalid:%s", gateName)
		}
		if evDig == kbDigest {
			return nil, fmt.Errorf("freeze-dossier-summary-digest-self-cycle:%s", gateName)
		}
		if seenEvDigests[evDig] {
			return nil, fmt.Errorf("freeze-dossier-duplicate-evidence-digest:%s", gateName)
		}
		seenEvDigests[evDig] = true
		evDigestsByGate[gateName] = evDig

		cnt, err := requireExactInt(summary, "check_count")
		if err != nil || cnt <= 0 {
			return nil, fmt.Errorf("freeze-dossier-summary-check-count-invalid:%s", gateName)
		}
		pcnt, err := requireExactInt(summary, "passed_count")
		if err != nil || pcnt < 0 || pcnt > cnt {
			return nil, fmt.Errorf("freeze-dossier-summary-passed-count-invalid:%s", gateName)
		}
		fcnt, err := requireExactInt(summary, "failed_count")
		if err != nil || fcnt != cnt-pcnt {
			return nil, fmt.Errorf("freeze-dossier-summary-failed-count-invalid:%s", gateName)
		}
		allOK, okAll := summary["all_checks_passed"].(bool)
		if !okAll || allOK != (fcnt == 0) {
			return nil, fmt.Errorf("freeze-dossier-summary-all-passed-mismatch:%s", gateName)
		}
		protoOnly, okProto := summary["prototype_only"].(bool)
		if !okProto || !protoOnly {
			return nil, fmt.Errorf("freeze-dossier-summary-prototype-only:%s", gateName)
		}
		formalPassed, okFormal := summary["formal_gate_passed"].(bool)
		if !okFormal || formalPassed {
			return nil, fmt.Errorf("freeze-dossier-summary-formal-gate:%s", gateName)
		}
		if cnt > math.MaxInt64-calcTotal {
			return nil, errors.New("freeze-dossier-total-checks-overflow")
		}
		calcTotal += cnt
		calcPassed += pcnt
		if !allOK {
			calcAllPassed = false
		}
	}

	matrix, ok := body["eight_predecessor_gates_matrix"].([]any)
	if !ok || len(matrix) != len(r36GateCatalog) {
		return nil, errors.New("freeze-dossier-matrix-length-invalid")
	}
	for idx, spec := range r36GateCatalog {
		row, ok := matrix[idx].(map[string]any)
		if !ok || !hasExactKeys(row, []string{
			"gate_name",
			"subject_branch",
			"required_predecessors",
			"bound_subject_digest",
			"local_candidate_evidence_digest",
			"formal_gate_status",
			"requires_independent_external_signoff",
		}) {
			return nil, fmt.Errorf("freeze-dossier-matrix-keys-invalid:%s", spec.name)
		}
		if gn, err := requireString(row, "gate_name"); err != nil || gn != spec.name {
			return nil, fmt.Errorf("freeze-dossier-matrix-order-invalid:%s", spec.name)
		}
		if br, err := requireString(row, "subject_branch"); err != nil || br != spec.branch {
			return nil, fmt.Errorf("freeze-dossier-matrix-branch-invalid:%s", spec.name)
		}
		if !stringSlicesEqual(row["required_predecessors"], spec.preds) {
			return nil, fmt.Errorf("freeze-dossier-matrix-predecessors-invalid:%s", spec.name)
		}
		expBound, hasBound := expectedBoundSubjectDigest(kb, kbDigest, spec.name)
		if !hasBound {
			if row["bound_subject_digest"] != nil {
				return nil, fmt.Errorf("freeze-dossier-matrix-bound-digest-invalid:%s", spec.name)
			}
		} else {
			if gotBound, err := requireString(row, "bound_subject_digest"); err != nil || gotBound != expBound {
				return nil, fmt.Errorf("freeze-dossier-matrix-bound-digest-invalid:%s", spec.name)
			}
		}
		if expLocal, isCand := evDigestsByGate[spec.name]; isCand {
			if gotLocal, err := requireString(row, "local_candidate_evidence_digest"); err != nil || gotLocal != expLocal {
				return nil, fmt.Errorf("freeze-dossier-matrix-local-evidence-mismatch:%s", spec.name)
			}
		} else {
			if row["local_candidate_evidence_digest"] != nil {
				return nil, fmt.Errorf("freeze-dossier-matrix-unexpected-local-evidence:%s", spec.name)
			}
		}
		if fStatus, err := requireString(row, "formal_gate_status"); err != nil || fStatus != "not_issued" {
			return nil, fmt.Errorf("freeze-dossier-matrix-formal-status-invalid:%s", spec.name)
		}
		reqExt, okExt := row["requires_independent_external_signoff"].(bool)
		if !okExt || !reqExt {
			return nil, fmt.Errorf("freeze-dossier-matrix-signoff-flag-invalid:%s", spec.name)
		}
	}

	if gCnt, err := requireExactInt(body, "candidate_evidence_gate_count"); err != nil || gCnt != int64(len(orderedEvidenceGates)) {
		return nil, errors.New("freeze-dossier-gate-count-mismatch")
	}
	if tCnt, err := requireExactInt(body, "total_candidate_checks"); err != nil || tCnt != calcTotal {
		return nil, errors.New("freeze-dossier-total-checks-mismatch")
	}
	if pCnt, err := requireExactInt(body, "passed_candidate_checks"); err != nil || pCnt != calcPassed {
		return nil, errors.New("freeze-dossier-passed-checks-mismatch")
	}
	if allP, ok := body["all_candidate_evidence_passed"].(bool); !ok || allP != calcAllPassed {
		return nil, errors.New("freeze-dossier-all-passed-mismatch")
	}
	if protoOnly, ok := body["prototype_only"].(bool); !ok || !protoOnly {
		return nil, errors.New("freeze-dossier-prototype-only-must-be-true")
	}
	if fkf, ok := body["formal_kernel_freeze_passed"].(bool); !ok || fkf {
		return nil, errors.New("freeze-dossier-formal-freeze-must-be-false")
	}
	if pubAct, ok := body["public_activation_created"].(bool); !ok || pubAct {
		return nil, errors.New("freeze-dossier-public-activation-must-be-false")
	}
	if prodApp, ok := body["production_approved"].(bool); !ok || prodApp {
		return nil, errors.New("freeze-dossier-production-approved-must-be-false")
	}
	if err := verifyHonestMaturity(body, true); err != nil {
		return nil, err
	}
	recomputed, err := canonicalDigest(body)
	if err != nil {
		return nil, err
	}
	if recomputed != declared {
		return nil, errors.New("freeze-dossier-digest-tampered")
	}
	return map[string]any{
		"verified":                        true,
		"witness_language":                "go",
		"format":                          formatFreezeReadinessDossier,
		"kernel_baseline_digest":          kbDigest,
		"candidate_evidence_gate_count":   int64(len(orderedEvidenceGates)),
		"total_candidate_checks":          calcTotal,
		"passed_candidate_checks":         calcPassed,
		"all_candidate_evidence_passed":   calcAllPassed,
		"freeze_readiness_dossier_digest": declared,
		"prototype_only":                  true,
		"formal_kernel_freeze_passed":     false,
		"public_activation_created":       false,
		"production_approved":             false,
	}, nil
}

func verifyGateKeyring(kr map[string]any) (string, error) {
	declared, err := requireSHA256(kr, "keyring_digest")
	if err != nil {
		return "", errors.New("gate-keyring-invalid-digest-format")
	}
	body := bodyWithoutKey(kr, "keyring_digest")
	if !hasExactKeys(body, []string{"format", "keys"}) {
		return "", errors.New("gate-keyring-unexpected-or-missing-keys")
	}
	if fmtVal, err := requireString(body, "format"); err != nil || fmtVal != formatGateKeyring {
		return "", errors.New("gate-keyring-format-mismatch")
	}
	keys, ok := body["keys"].(map[string]any)
	if !ok || len(keys) == 0 {
		return "", errors.New("gate-keyring-keys-invalid")
	}
	allGates := make(map[string]bool, len(r36GateCatalog))
	for _, spec := range r36GateCatalog {
		allGates[spec.name] = true
	}
	for kid, rawEntry := range keys {
		if !safeIDRe.MatchString(kid) || strings.Contains(kid, "..") {
			return "", errors.New("signed-gate-invalid-key-id")
		}
		entry, ok := rawEntry.(map[string]any)
		if !ok || !hasExactKeys(entry, []string{"public_key_hex", "issuer_authority", "allowed_gates", "revoked"}) {
			return "", fmt.Errorf("gate-keyring-entry-keys-invalid:%s", kid)
		}
		pubHex, err := requireString(entry, "public_key_hex")
		if err != nil || !pubKeyHexRe.MatchString(pubHex) || pubHex == strings.Repeat("0", 64) {
			return "", fmt.Errorf("gate-keyring-pubkey-invalid:%s", kid)
		}
		auth, err := requireString(entry, "issuer_authority")
		if err != nil || strings.TrimSpace(auth) == "" || strings.ContainsAny(auth, "\r\n") {
			return "", fmt.Errorf("gate-keyring-authority-invalid:%s", kid)
		}
		rawGates, ok := entry["allowed_gates"].([]any)
		if !ok || len(rawGates) == 0 {
			return "", fmt.Errorf("gate-keyring-allowed-gates-invalid:%s", kid)
		}
		prev := ""
		for i, rg := range rawGates {
			g, ok := rg.(string)
			if !ok || !allGates[g] {
				return "", fmt.Errorf("gate-keyring-allowed-gate-unknown:%s", kid)
			}
			if i > 0 && !(prev < g) {
				return "", fmt.Errorf("gate-keyring-allowed-gates-not-sorted-unique:%s", kid)
			}
			prev = g
		}
		if _, ok := entry["revoked"].(bool); !ok {
			return "", fmt.Errorf("gate-keyring-revoked-must-be-bool:%s", kid)
		}
	}
	recomputed, err := canonicalDigest(body)
	if err != nil {
		return "", err
	}
	if recomputed != declared {
		return "", errors.New("gate-keyring-digest-tampered")
	}
	return declared, nil
}

func normalizeSoDAuthority(authority, kid string) (string, error) {
	// Zero-dependency fail-closed guard: reject control chars and non-ASCII runes so NFKC/NFC/NFD
	// or Unicode casefolding confusables can never split a single authority into distinct identities.
	for _, r := range authority {
		if r < 0x20 || r >= 0x7f {
			return "", fmt.Errorf("sod-authority-disallowed-characters:%s", kid)
		}
	}
	fields := strings.Fields(strings.ToLower(authority))
	norm := strings.Join(fields, " ")
	if norm == "" {
		return "", fmt.Errorf("sod-authority-empty-after-normalization:%s", kid)
	}
	return norm, nil
}

func validateKeyringSeparationOfDuties(kr map[string]any) (int64, error) {
	if _, err := verifyGateKeyring(kr); err != nil {
		return 0, err
	}
	keys, ok := kr["keys"].(map[string]any)
	if !ok {
		return 0, errors.New("gate-keyring-keys-invalid")
	}
	kids := make([]string, 0, len(keys))
	for k := range keys {
		kids = append(kids, k)
	}
	sort.Strings(kids)

	seenPubs := make(map[string]string, len(kids))
	authGates := make(map[string]map[string]bool)
	activeCount := 0

	for _, kid := range kids {
		entry, ok := keys[kid].(map[string]any)
		if !ok {
			return 0, fmt.Errorf("gate-keyring-entry-keys-invalid:%s", kid)
		}
		if rev, _ := entry["revoked"].(bool); rev {
			continue
		}
		activeCount++
		pubHex, _ := entry["public_key_hex"].(string)
		if _, exists := seenPubs[pubHex]; exists {
			return 0, fmt.Errorf("sod-duplicate-active-public-key:%s", kid)
		}
		seenPubs[pubHex] = kid

		rawGates, _ := entry["allowed_gates"].([]any)
		hasFreeze := false
		for _, rg := range rawGates {
			if g, ok := rg.(string); ok && g == "KernelFreezeGate" {
				hasFreeze = true
			}
		}
		if hasFreeze && len(rawGates) > 1 {
			return 0, fmt.Errorf("sod-key-cannot-combine-freeze-and-predecessor:%s", kid)
		}
		auth, _ := entry["issuer_authority"].(string)
		normAuth, err := normalizeSoDAuthority(auth, kid)
		if err != nil {
			return 0, err
		}
		gset, exists := authGates[normAuth]
		if !exists {
			gset = make(map[string]bool)
			authGates[normAuth] = gset
		}
		for _, rg := range rawGates {
			if g, ok := rg.(string); ok {
				gset[g] = true
			}
		}
	}
	if activeCount < 2 {
		return 0, errors.New("sod-insufficient-active-keys")
	}
	if len(authGates) < 2 {
		return 0, errors.New("sod-insufficient-active-authorities")
	}
	normAuths := make([]string, 0, len(authGates))
	for a := range authGates {
		normAuths = append(normAuths, a)
	}
	sort.Strings(normAuths)
	for _, a := range normAuths {
		gset := authGates[a]
		if gset["KernelFreezeGate"] && len(gset) > 1 {
			return 0, fmt.Errorf("sod-authority-cannot-combine-freeze-and-predecessor:%s", a)
		}
	}
	return int64(len(authGates)), nil
}

func verifyGateResult(gr map[string]any) (string, error) {
	declared, err := requireSHA256(gr, "gate_result_digest")
	if err != nil {
		return "", errors.New("gate-result-digest-format")
	}
	body := bodyWithoutKey(gr, "gate_result_digest")
	if !hasExactKeys(body, []string{
		"format", "gate_name", "subject_branch", "kernel_baseline_digest",
		"subject_digest", "applicability", "outcome", "issuer_authority",
		"evidence_manifest_digest", "valid_from_utc", "valid_until_utc",
		"revoked", "predecessor_result_digests", "public_extension_targets",
	}) {
		return "", errors.New("gate-result-keys")
	}
	if fmtVal, err := requireString(body, "format"); err != nil || fmtVal != formatGateResult {
		return "", errors.New("gate-result-format")
	}
	gname, err := requireString(body, "gate_name")
	if err != nil {
		return "", errors.New("gate-result-gate-name")
	}
	specIdx := -1
	for i, s := range r36GateCatalog {
		if s.name == gname {
			specIdx = i
			break
		}
	}
	if specIdx < 0 {
		return "", errors.New("gate-result-gate-name")
	}
	spec := r36GateCatalog[specIdx]
	if br, err := requireString(body, "subject_branch"); err != nil || br != spec.branch {
		return "", errors.New("gate-result-branch-mismatch")
	}
	kbDig, err := requireSHA256(body, "kernel_baseline_digest")
	if err != nil {
		return "", errors.New("gate-result-kb-digest")
	}
	subjDig, err := requireSHA256(body, "subject_digest")
	if err != nil {
		return "", errors.New("gate-result-subject-digest")
	}
	if spec.branch == "KernelBaselineRevision" {
		if subjDig != kbDig {
			return "", errors.New("gate-result-kernel-subject-mismatch")
		}
	} else {
		if subjDig == kbDig {
			return "", errors.New("gate-result-cross-branch-subject-reuse")
		}
	}
	appVal, err := requireString(body, "applicability")
	if err != nil || (appVal != "required" && appVal != "not-applicable" && appVal != "unresolved") {
		return "", errors.New("gate-result-applicability")
	}
	outVal, err := requireString(body, "outcome")
	if err != nil || (outVal != "passed" && outVal != "failed" && outVal != "unresolved") {
		return "", errors.New("gate-result-outcome")
	}
	if auth, err := requireString(body, "issuer_authority"); err != nil || strings.TrimSpace(auth) == "" {
		return "", errors.New("gate-result-issuer")
	}
	if _, err := requireSHA256(body, "evidence_manifest_digest"); err != nil {
		return "", errors.New("gate-result-evidence-digest")
	}
	vfStr, err := requireValidUTCISO(body, "valid_from_utc")
	if err != nil {
		return "", errors.New("gate-result-valid-from")
	}
	vuStr, err := requireValidUTCISO(body, "valid_until_utc")
	if err != nil {
		return "", errors.New("gate-result-valid-until")
	}
	vf, _ := time.Parse("2006-01-02T15:04:05Z", vfStr)
	vu, _ := time.Parse("2006-01-02T15:04:05Z", vuStr)
	if !vu.After(vf) {
		return "", errors.New("gate-result-validity-window-order")
	}
	if _, ok := body["revoked"].(bool); !ok {
		return "", errors.New("gate-result-revoked-type")
	}
	preds, ok := body["predecessor_result_digests"].(map[string]any)
	if !ok || !hasExactKeys(preds, spec.preds) {
		return "", errors.New("gate-result-predecessors-keys")
	}
	for _, pk := range spec.preds {
		pDig, err := requireSHA256(preds, pk)
		if err != nil {
			return "", fmt.Errorf("gate-result-predecessor-digest:%s", pk)
		}
		if pDig == declared {
			return "", errors.New("gate-result-self-cycle")
		}
	}
	if _, err := requireSortedUniqueStringList(body, "public_extension_targets", targetIDRe, true); err != nil {
		return "", errors.New("gate-result-targets")
	}
	recomputed, err := canonicalDigest(body)
	if err != nil {
		return "", err
	}
	if recomputed != declared {
		return "", errors.New("gate-result-digest-tampered")
	}
	return declared, nil
}

func evaluateKernelFreezeChainDigest(kb map[string]any, kbDigest string, gateResults []map[string]any, asOfUTC string) (string, error) {
	asOfTime, err := time.Parse("2006-01-02T15:04:05Z", asOfUTC)
	if err != nil {
		return "", errors.New("chain-as-of-utc-invalid")
	}
	byGate := make(map[string]map[string]any, len(gateResults))
	for _, gr := range gateResults {
		gname, _ := gr["gate_name"].(string)
		if _, dup := byGate[gname]; dup {
			return "", fmt.Errorf("kernel-freeze-duplicate-gate-head:%s", gname)
		}
		byGate[gname] = gr
	}
	kbTargetsRaw, _ := kb["public_extension_targets"].([]any)
	kbTargets := make([]string, 0, len(kbTargetsRaw))
	for _, t := range kbTargetsRaw {
		if s, ok := t.(string); ok {
			kbTargets = append(kbTargets, s)
		}
	}
	cmDig, _ := kb["contract_manifest_digest"].(string)
	lbDig, _ := kb["lock_baseline_digest"].(string)

	evals := make([]any, 0, len(r36GateCatalog))
	activeDigests := make(map[string]string, len(r36GateCatalog))
	var passedPredCount int64
	missingPreds := make([]any, 0)
	failingPreds := make([]any, 0)
	kfPassed := false

	for idx, spec := range r36GateCatalog {
		gr, found := byGate[spec.name]
		if !found {
			evals = append(evals, map[string]any{
				"gate_name":          spec.name,
				"subject_branch":     spec.branch,
				"status":             "missing",
				"active_passed":      false,
				"reason":             "gate-result-missing",
				"gate_result_digest": "",
			})
			if idx < 8 {
				missingPreds = append(missingPreds, spec.name)
			}
			continue
		}
		grDig, _ := gr["gate_result_digest"].(string)
		status := "passed"
		reason := "ok"
		grKB, _ := gr["kernel_baseline_digest"].(string)
		grSubj, _ := gr["subject_digest"].(string)
		grApp, _ := gr["applicability"].(string)
		grOut, _ := gr["outcome"].(string)
		grRev, _ := gr["revoked"].(bool)
		vfStr, _ := gr["valid_from_utc"].(string)
		vuStr, _ := gr["valid_until_utc"].(string)
		vf, _ := time.Parse("2006-01-02T15:04:05Z", vfStr)
		vu, _ := time.Parse("2006-01-02T15:04:05Z", vuStr)
		grPreds, _ := gr["predecessor_result_digests"].(map[string]any)

		if grKB != kbDigest {
			status, reason = "invalid", "wrong-kernel-baseline-subject"
		} else {
			expBound, hasBound := expectedBoundSubjectDigest(kb, kbDigest, spec.name)
			forbiddenOther := !hasBound && (grSubj == cmDig || grSubj == lbDig || grSubj == kbDigest)
			if (hasBound && grSubj != expBound) || forbiddenOther {
				status, reason = "invalid", "wrong-typed-subject-digest"
			} else if (spec.name == "ExtensionFreezeGate" || spec.name == "KernelFreezeGate") && !stringSlicesEqual(gr["public_extension_targets"], kbTargets) {
				status, reason = "invalid", "inconsistent-extension-target-closure"
			} else if grRev {
				status, reason = "revoked", "gate-result-revoked"
			} else if grApp != "required" {
				status, reason = "invalid", "non-required-applicability:"+grApp
			} else if asOfTime.Before(vf) || asOfTime.After(vu) {
				status, reason = "expired", "gate-result-outside-validity-window"
			} else if grOut != "passed" {
				status, reason = grOut, "gate-outcome-"+grOut
			} else {
				for _, pName := range spec.preds {
					expP, okP := activeDigests[pName]
					gotP, _ := grPreds[pName].(string)
					if !okP || gotP != expP {
						status, reason = "invalid", "predecessor-invalid:"+pName
						break
					}
				}
			}
		}
		activeOK := status == "passed" && reason == "ok"
		if activeOK {
			activeDigests[spec.name] = grDig
		}
		if idx < 8 {
			if activeOK {
				passedPredCount++
			} else if status != "missing" {
				failingPreds = append(failingPreds, spec.name)
			}
		} else {
			kfPassed = activeOK
		}
		evals = append(evals, map[string]any{
			"gate_name":          spec.name,
			"subject_branch":     spec.branch,
			"status":             status,
			"active_passed":      activeOK,
			"reason":             reason,
			"gate_result_digest": grDig,
		})
	}
	allEight := passedPredCount == 8
	eligible := allEight && kfPassed
	body := map[string]any{
		"format":                               formatKernelFreezeChain,
		"as_of_utc":                            asOfUTC,
		"kernel_baseline":                      kb,
		"gate_evaluations":                     evals,
		"passed_predecessor_count":             json.Number(strconv.FormatInt(passedPredCount, 10)),
		"missing_predecessor_gates":            missingPreds,
		"failing_or_invalid_predecessor_gates": failingPreds,
		"all_eight_predecessors_passed":        allEight,
		"kernel_freeze_gate_passed":            kfPassed,
		"eligible_for_freeze_decision":         eligible,
		"public_activation_created":            false,
		"production_approved":                  false,
		"maturity":                             kb["maturity"],
	}
	return canonicalDigest(body)
}

func verifySignedGateBundle(doc map[string]any, trustedKeyring map[string]any, enforceSoD ...bool) (map[string]any, error) {
	declared, err := requireSHA256(doc, "signed_gate_bundle_digest")
	if err != nil {
		return nil, errors.New("signed-bundle-invalid-digest-format")
	}
	body := bodyWithoutKey(doc, "signed_gate_bundle_digest")
	if !hasExactKeys(body, []string{
		"format", "as_of_utc", "kernel_baseline", "authority_keyring",
		"signed_gate_results", "chain_evaluation", "signed_result_count",
		"all_signatures_verified", "public_activation_created",
		"production_approved", "maturity",
	}) {
		return nil, errors.New("signed-bundle-unexpected-or-missing-keys")
	}
	if fmtVal, err := requireString(body, "format"); err != nil || fmtVal != formatSignedGateBundle {
		return nil, errors.New("signed-bundle-format-mismatch")
	}
	asOfUTC, err := requireValidUTCISO(body, "as_of_utc")
	if err != nil {
		return nil, errors.New("signed-bundle-as-of-utc-invalid")
	}
	kb, ok := body["kernel_baseline"].(map[string]any)
	if !ok {
		return nil, errors.New("kernel-baseline-shape")
	}
	kbDigest, err := verifyKernelBaselineRevision(kb)
	if err != nil {
		return nil, err
	}
	embKr, ok := body["authority_keyring"].(map[string]any)
	if !ok {
		return nil, errors.New("gate-keyring-must-be-object")
	}
	embKrDigest, err := verifyGateKeyring(embKr)
	if err != nil {
		return nil, err
	}
	activeKr := embKr
	activeKrDigest := embKrDigest
	if trustedKeyring != nil {
		trustedDig, err := verifyGateKeyring(trustedKeyring)
		if err != nil {
			return nil, err
		}
		if embKrDigest != trustedDig {
			return nil, errors.New("signed-bundle-keyring-mismatch")
		}
		activeKr = trustedKeyring
		activeKrDigest = trustedDig
	}
	krKeys, _ := activeKr["keys"].(map[string]any)

	rawEntries, ok := body["signed_gate_results"].([]any)
	if !ok {
		return nil, errors.New("signed-bundle-results-must-be-list")
	}
	if resCnt, err := requireExactInt(body, "signed_result_count"); err != nil || resCnt != int64(len(rawEntries)) {
		return nil, errors.New("signed-bundle-result-count-mismatch")
	}
	seenGRDigests := make(map[string]bool, len(rawEntries))
	unwrapped := make([]map[string]any, 0, len(rawEntries))

	for _, rawItem := range rawEntries {
		entry, ok := rawItem.(map[string]any)
		if !ok || !hasExactKeys(entry, []string{
			"format", "gate_result", "issuer_key_id", "signature_algorithm", "signature_hex",
		}) {
			return nil, errors.New("signed-gate-result-keys-invalid")
		}
		if fVal, err := requireString(entry, "format"); err != nil || fVal != formatSignedGateResult {
			return nil, errors.New("signed-gate-result-format-mismatch")
		}
		gr, ok := entry["gate_result"].(map[string]any)
		if !ok {
			return nil, errors.New("gate-result-shape")
		}
		grDigest, err := verifyGateResult(gr)
		if err != nil {
			return nil, err
		}
		gname, _ := gr["gate_name"].(string)
		grKB, _ := gr["kernel_baseline_digest"].(string)
		if grKB != kbDigest {
			return nil, fmt.Errorf("signed-gate-baseline-mismatch:%s", gname)
		}
		if seenGRDigests[grDigest] {
			return nil, fmt.Errorf("signed-bundle-duplicate-gate-result-digest:%s", grDigest)
		}
		seenGRDigests[grDigest] = true

		kid, err := requireValidID(entry, "issuer_key_id")
		if err != nil {
			return nil, errors.New("signed-gate-invalid-key-id")
		}
		rawKE, exists := krKeys[kid]
		if !exists {
			return nil, fmt.Errorf("signed-gate-unknown-key-id:%s", kid)
		}
		ke := rawKE.(map[string]any)
		if rev, _ := ke["revoked"].(bool); rev {
			return nil, fmt.Errorf("signed-gate-key-revoked:%s", kid)
		}
		allowedRaw, _ := ke["allowed_gates"].([]any)
		gateAllowed := false
		for _, ag := range allowedRaw {
			if s, ok := ag.(string); ok && s == gname {
				gateAllowed = true
				break
			}
		}
		if !gateAllowed {
			return nil, fmt.Errorf("signed-gate-key-not-authorized-for-gate:%s:%s", kid, gname)
		}
		grAuth, _ := gr["issuer_authority"].(string)
		keAuth, _ := ke["issuer_authority"].(string)
		if grAuth != keAuth {
			return nil, fmt.Errorf("signed-gate-issuer-authority-mismatch:%s", kid)
		}
		if alg, err := requireString(entry, "signature_algorithm"); err != nil || alg != gateSigAlgorithm {
			return nil, errors.New("signed-gate-unsupported-algorithm")
		}
		sigHex, err := requireString(entry, "signature_hex")
		if err != nil || !sigHexRe.MatchString(sigHex) {
			return nil, errors.New("signed-gate-signature-hex-invalid")
		}
		pubHex, _ := ke["public_key_hex"].(string)
		pubBytes, err := hex.DecodeString(pubHex)
		if err != nil || len(pubBytes) != ed25519.PublicKeySize {
			return nil, fmt.Errorf("gate-keyring-pubkey-invalid:%s", kid)
		}
		sigBytes, err := hex.DecodeString(sigHex)
		if err != nil || len(sigBytes) != ed25519.SignatureSize {
			return nil, errors.New("signed-gate-signature-hex-invalid")
		}
		signingMsg := strings.Join([]string{
			gateSigDomainPrefix,
			kid,
			gname,
			grKB,
			grDigest,
		}, "\n")
		if !ed25519.Verify(ed25519.PublicKey(pubBytes), []byte(signingMsg), sigBytes) {
			return nil, fmt.Errorf("ed25519-signature-invalid:%s", gname)
		}
		unwrapped = append(unwrapped, gr)
	}

	chainEval, ok := body["chain_evaluation"].(map[string]any)
	if !ok {
		return nil, errors.New("kernel-freeze-chain-shape")
	}
	chainVer, err := verifyKernelFreezeChainReport(chainEval)
	if err != nil {
		return nil, err
	}
	recomputedChainDig, err := evaluateKernelFreezeChainDigest(kb, kbDigest, unwrapped, asOfUTC)
	if err != nil {
		return nil, err
	}
	if chainVer["chain_evaluation_digest"] != recomputedChainDig {
		return nil, errors.New("signed-bundle-chain-evaluation-mismatch")
	}

	if allSig, ok := body["all_signatures_verified"].(bool); !ok || !allSig {
		return nil, errors.New("signed-bundle-signatures-flag-invalid")
	}
	if pubAct, ok := body["public_activation_created"].(bool); !ok || pubAct {
		return nil, errors.New("signed-bundle-public-activation-must-be-false")
	}
	if prodApp, ok := body["production_approved"].(bool); !ok || prodApp {
		return nil, errors.New("signed-bundle-production-approved-must-be-false")
	}
	if err := verifyHonestMaturity(body, true); err != nil {
		return nil, err
	}
	recomputed, err := canonicalDigest(body)
	if err != nil {
		return nil, err
	}
	if recomputed != declared {
		return nil, errors.New("signed-bundle-digest-tampered")
	}
	out := map[string]any{
		"verified":                     true,
		"witness_language":             "go",
		"format":                       formatSignedGateBundle,
		"kernel_baseline_digest":       kbDigest,
		"keyring_digest":               activeKrDigest,
		"signed_result_count":          int64(len(rawEntries)),
		"passed_predecessor_count":     chainVer["passed_predecessor_count"],
		"eligible_for_freeze_decision": chainVer["eligible_for_freeze_decision"],
		"all_signatures_verified":      true,
		"crypto_verified":              true,
		"signed_gate_bundle_digest":    declared,
		"public_activation_created":    false,
		"production_approved":          false,
	}
	if len(enforceSoD) > 0 && enforceSoD[0] {
		activeAuthCount, err := validateKeyringSeparationOfDuties(activeKr)
		if err != nil {
			return nil, err
		}
		out["separation_of_duties_verified"] = true
		out["active_authority_count"] = activeAuthCount
	}
	return out, nil
}

var expectedDQCheckIDs = []string{
	"DQ-01",
	"DQ-02",
	"DQ-03",
	"DQ-04",
	"DQ-05",
	"DQ-06",
	"DQ-07",
	"DQ-08",
}

func verifyDeploymentQualificationBundle(doc map[string]any) (map[string]any, error) {
	declared, err := requireSHA256(doc, "deployment_qualification_digest")
	if err != nil {
		return nil, errors.New("dq-bundle-invalid-digest-format")
	}
	body := bodyWithoutKey(doc, "deployment_qualification_digest")
	if !hasExactKeys(body, []string{
		"format",
		"subject_branch",
		"kernel_baseline_digest",
		"k8s_a3_contracts_digest",
		"archived_keyring_digest",
		"archived_signed_bundle_digest",
		"checks",
		"check_count",
		"passed_count",
		"failed_count",
		"all_checks_passed",
		"prototype_only",
		"formal_deployment_qualification_passed",
		"public_activation_created",
		"production_approved",
		"maturity",
	}) {
		return nil, errors.New("dq-bundle-unexpected-or-missing-keys")
	}
	if fmtVal, err := requireString(body, "format"); err != nil || fmtVal != formatDeploymentQual {
		return nil, errors.New("dq-bundle-format-mismatch")
	}
	if branch, err := requireString(body, "subject_branch"); err != nil || branch != dqSubjectBranch {
		return nil, errors.New("dq-bundle-subject-branch-mismatch")
	}
	kbDigest, err := requireSHA256(body, "kernel_baseline_digest")
	if err != nil {
		return nil, errors.New("dq-bundle-invalid-kernel_baseline_digest")
	}
	k8sDigest, err := requireSHA256(body, "k8s_a3_contracts_digest")
	if err != nil {
		return nil, errors.New("dq-bundle-invalid-k8s_a3_contracts_digest")
	}
	krDigest, err := requireSHA256(body, "archived_keyring_digest")
	if err != nil {
		return nil, errors.New("dq-bundle-invalid-archived_keyring_digest")
	}
	sbDigest, err := requireSHA256(body, "archived_signed_bundle_digest")
	if err != nil {
		return nil, errors.New("dq-bundle-invalid-archived_signed_bundle_digest")
	}

	if protoOnly, ok := body["prototype_only"].(bool); !ok || !protoOnly {
		return nil, errors.New("dq-bundle-prototype-only-must-be-true")
	}
	if formalDQ, ok := body["formal_deployment_qualification_passed"].(bool); !ok || formalDQ {
		return nil, errors.New("dq-bundle-formal-dq-passed-must-be-false")
	}
	if pubAct, ok := body["public_activation_created"].(bool); !ok || pubAct {
		return nil, errors.New("dq-bundle-public-activation-must-be-false")
	}
	if prodApp, ok := body["production_approved"].(bool); !ok || prodApp {
		return nil, errors.New("dq-bundle-production-approved-must-be-false")
	}
	if err := verifyHonestMaturity(body, true); err != nil {
		return nil, err
	}

	rawChecks, ok := body["checks"].([]any)
	if !ok || len(rawChecks) != len(expectedDQCheckIDs) {
		return nil, errors.New("dq-bundle-checks-count-invalid")
	}
	var calcPassed int64
	for idx, rawItem := range rawChecks {
		item, ok := rawItem.(map[string]any)
		if !ok || !hasExactKeys(item, []string{"check_id", "domain", "passed", "detail"}) {
			return nil, errors.New("dq-bundle-check-entry-keys-invalid")
		}
		cid, err := requireString(item, "check_id")
		if err != nil || cid != expectedDQCheckIDs[idx] {
			return nil, fmt.Errorf("dq-bundle-check-id-order-mismatch:%s", expectedDQCheckIDs[idx])
		}
		domain, err := requireString(item, "domain")
		if err != nil || strings.TrimSpace(domain) == "" {
			return nil, errors.New("dq-bundle-check-domain-invalid")
		}
		passed, ok := item["passed"].(bool)
		if !ok {
			return nil, errors.New("dq-bundle-check-passed-must-be-bool")
		}
		detail, err := requireString(item, "detail")
		if err != nil || strings.TrimSpace(detail) == "" {
			return nil, errors.New("dq-bundle-check-detail-invalid")
		}
		if passed {
			calcPassed++
		}
	}

	calcFailed := int64(len(rawChecks)) - calcPassed
	if cCnt, err := requireExactInt(body, "check_count"); err != nil || cCnt != int64(len(rawChecks)) {
		return nil, errors.New("dq-bundle-check-count-mismatch")
	}
	if pCnt, err := requireExactInt(body, "passed_count"); err != nil || pCnt != calcPassed {
		return nil, errors.New("dq-bundle-passed-count-mismatch")
	}
	if fCnt, err := requireExactInt(body, "failed_count"); err != nil || fCnt != calcFailed {
		return nil, errors.New("dq-bundle-failed-count-mismatch")
	}
	allPassed, ok := body["all_checks_passed"].(bool)
	if !ok || allPassed != (calcFailed == 0) {
		return nil, errors.New("dq-bundle-all-passed-mismatch")
	}

	recomputed, err := canonicalDigest(body)
	if err != nil {
		return nil, err
	}
	if recomputed != declared {
		return nil, errors.New("dq-bundle-digest-tampered")
	}
	return map[string]any{
		"verified":                               true,
		"witness_language":                       "go",
		"format":                                 formatDeploymentQual,
		"subject_branch":                         dqSubjectBranch,
		"kernel_baseline_digest":                 kbDigest,
		"k8s_a3_contracts_digest":                k8sDigest,
		"archived_keyring_digest":                krDigest,
		"archived_signed_bundle_digest":          sbDigest,
		"check_count":                            int64(len(rawChecks)),
		"passed_count":                           calcPassed,
		"failed_count":                           calcFailed,
		"all_checks_passed":                      allPassed,
		"deployment_qualification_digest":        declared,
		"prototype_only":                         true,
		"formal_deployment_qualification_passed": false,
		"public_activation_created":              false,
		"production_approved":                    false,
	}, nil
}

var expectedPRCheckIDs = []string{
	"PR-01",
	"PR-02",
	"PR-03",
	"PR-04",
	"PR-05",
	"PR-06",
	"PR-07",
	"PR-08",
}

func verifyProductionReadinessBundle(doc map[string]any) (map[string]any, error) {
	declared, err := requireSHA256(doc, "production_readiness_digest")
	if err != nil {
		return nil, errors.New("pr-bundle-invalid-digest-format")
	}
	body := bodyWithoutKey(doc, "production_readiness_digest")
	if !hasExactKeys(body, []string{
		"format",
		"subject_branch",
		"kernel_baseline_digest",
		"archived_keyring_digest",
		"archived_signed_bundle_digest",
		"deployment_qualification_digest",
		"module_catalog_digest",
		"checks",
		"check_count",
		"passed_count",
		"failed_count",
		"all_checks_passed",
		"prototype_only",
		"formal_module_admission_passed",
		"formal_scenario_evaluation_passed",
		"formal_production_readiness_passed",
		"public_activation_created",
		"production_approved",
		"maturity",
	}) {
		return nil, errors.New("pr-bundle-unexpected-or-missing-keys")
	}
	if fmtVal, err := requireString(body, "format"); err != nil || fmtVal != formatProductionReadiness {
		return nil, errors.New("pr-bundle-format-mismatch")
	}
	if branch, err := requireString(body, "subject_branch"); err != nil || branch != prSubjectBranch {
		return nil, errors.New("pr-bundle-subject-branch-mismatch")
	}
	kbDigest, err := requireSHA256(body, "kernel_baseline_digest")
	if err != nil {
		return nil, errors.New("pr-bundle-invalid-kernel_baseline_digest")
	}
	krDigest, err := requireSHA256(body, "archived_keyring_digest")
	if err != nil {
		return nil, errors.New("pr-bundle-invalid-archived_keyring_digest")
	}
	sbDigest, err := requireSHA256(body, "archived_signed_bundle_digest")
	if err != nil {
		return nil, errors.New("pr-bundle-invalid-archived_signed_bundle_digest")
	}
	dqDigest, err := requireSHA256(body, "deployment_qualification_digest")
	if err != nil {
		return nil, errors.New("pr-bundle-invalid-deployment_qualification_digest")
	}
	modDigest, err := requireSHA256(body, "module_catalog_digest")
	if err != nil {
		return nil, errors.New("pr-bundle-invalid-module_catalog_digest")
	}

	if protoOnly, ok := body["prototype_only"].(bool); !ok || !protoOnly {
		return nil, errors.New("pr-bundle-prototype-only-must-be-true")
	}
	if formalMod, ok := body["formal_module_admission_passed"].(bool); !ok || formalMod {
		return nil, errors.New("pr-bundle-formal-module-admission-must-be-false")
	}
	if formalScen, ok := body["formal_scenario_evaluation_passed"].(bool); !ok || formalScen {
		return nil, errors.New("pr-bundle-formal-scenario-eval-must-be-false")
	}
	if formalPR, ok := body["formal_production_readiness_passed"].(bool); !ok || formalPR {
		return nil, errors.New("pr-bundle-formal-pr-passed-must-be-false")
	}
	if pubAct, ok := body["public_activation_created"].(bool); !ok || pubAct {
		return nil, errors.New("pr-bundle-public-activation-must-be-false")
	}
	if prodApp, ok := body["production_approved"].(bool); !ok || prodApp {
		return nil, errors.New("pr-bundle-production-approved-must-be-false")
	}
	if err := verifyHonestMaturity(body, true); err != nil {
		return nil, err
	}

	rawChecks, ok := body["checks"].([]any)
	if !ok || len(rawChecks) != len(expectedPRCheckIDs) {
		return nil, errors.New("pr-bundle-checks-count-invalid")
	}
	var calcPassed int64
	for idx, rawItem := range rawChecks {
		item, ok := rawItem.(map[string]any)
		if !ok || !hasExactKeys(item, []string{"check_id", "domain", "passed", "detail"}) {
			return nil, errors.New("pr-bundle-check-entry-keys-invalid")
		}
		cid, err := requireString(item, "check_id")
		if err != nil || cid != expectedPRCheckIDs[idx] {
			return nil, fmt.Errorf("pr-bundle-check-id-order-mismatch:%s", expectedPRCheckIDs[idx])
		}
		domain, err := requireString(item, "domain")
		if err != nil || strings.TrimSpace(domain) == "" {
			return nil, errors.New("pr-bundle-check-domain-invalid")
		}
		passed, ok := item["passed"].(bool)
		if !ok {
			return nil, errors.New("pr-bundle-check-passed-must-be-bool")
		}
		detail, err := requireString(item, "detail")
		if err != nil || strings.TrimSpace(detail) == "" {
			return nil, errors.New("pr-bundle-check-detail-invalid")
		}
		if passed {
			calcPassed++
		}
	}

	calcFailed := int64(len(rawChecks)) - calcPassed
	if cCnt, err := requireExactInt(body, "check_count"); err != nil || cCnt != int64(len(rawChecks)) {
		return nil, errors.New("pr-bundle-check-count-mismatch")
	}
	if pCnt, err := requireExactInt(body, "passed_count"); err != nil || pCnt != calcPassed {
		return nil, errors.New("pr-bundle-passed-count-mismatch")
	}
	if fCnt, err := requireExactInt(body, "failed_count"); err != nil || fCnt != calcFailed {
		return nil, errors.New("pr-bundle-failed-count-mismatch")
	}
	allPassed, ok := body["all_checks_passed"].(bool)
	if !ok || allPassed != (calcFailed == 0) {
		return nil, errors.New("pr-bundle-all-passed-mismatch")
	}

	recomputed, err := canonicalDigest(body)
	if err != nil {
		return nil, err
	}
	if recomputed != declared {
		return nil, errors.New("pr-bundle-digest-tampered")
	}
	return map[string]any{
		"verified":                           true,
		"witness_language":                   "go",
		"format":                             formatProductionReadiness,
		"subject_branch":                     prSubjectBranch,
		"kernel_baseline_digest":             kbDigest,
		"archived_keyring_digest":            krDigest,
		"archived_signed_bundle_digest":      sbDigest,
		"deployment_qualification_digest":    dqDigest,
		"module_catalog_digest":              modDigest,
		"check_count":                        int64(len(rawChecks)),
		"passed_count":                       calcPassed,
		"failed_count":                       calcFailed,
		"all_checks_passed":                  allPassed,
		"production_readiness_digest":        declared,
		"prototype_only":                     true,
		"formal_module_admission_passed":     false,
		"formal_scenario_evaluation_passed":  false,
		"formal_production_readiness_passed": false,
		"public_activation_created":          false,
		"production_approved":                false,
	}, nil
}

func runCLI(args []string, stdout, stderr io.Writer) int {
	usage := "usage: veronica-witness-go <verify-agent-audit|verify-module-audit|verify-workorder-audit|verify-gate-submission|verify-handoff-packet|verify-a3-container-stack|verify-c7-blockers|verify-kernel-freeze-chain|verify-gate-evidence|verify-freeze-readiness-dossier|verify-signed-gate-bundle|verify-deployment-qualification|verify-production-readiness> [--expected-gate <Gate>|--keyring <file> [--enforce-separation-of-duties]] <file>"
	if len(args) < 2 {
		fmt.Fprintln(stderr, usage)
		return 2
	}
	cmd := args[0]
	expectedGate := ""
	hasExpectedGate := false
	keyringPath := ""
	hasKeyring := false
	enforceSoD := false
	var path string
	if cmd == "verify-gate-evidence" && len(args) == 4 && args[1] == "--expected-gate" {
		expectedGate = args[2]
		hasExpectedGate = true
		path = args[3]
	} else if cmd == "verify-signed-gate-bundle" {
		idx := 1
		for idx < len(args)-1 {
			if args[idx] == "--keyring" && !hasKeyring && idx+1 < len(args)-1 {
				keyringPath = args[idx+1]
				hasKeyring = true
				idx += 2
			} else if args[idx] == "--enforce-separation-of-duties" && !enforceSoD {
				enforceSoD = true
				idx++
			} else {
				fmt.Fprintln(stderr, usage)
				return 2
			}
		}
		if idx != len(args)-1 || strings.HasPrefix(args[idx], "--") {
			fmt.Fprintln(stderr, usage)
			return 2
		}
		path = args[idx]
	} else if len(args) == 2 {
		path = args[1]
	} else {
		fmt.Fprintln(stderr, usage)
		return 2
	}
	var trustedKeyring map[string]any
	if hasKeyring {
		if strings.TrimSpace(keyringPath) == "" {
			fmt.Fprintln(stderr, "signed-bundle-keyring-path-empty")
			return 1
		}
		var krErr error
		trustedKeyring, krErr = readJSONObjectNoSymlink(keyringPath)
		if krErr != nil {
			fmt.Fprintln(stderr, krErr.Error())
			return 1
		}
	}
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
	case "verify-kernel-freeze-chain":
		res, err = verifyKernelFreezeChainReport(obj)
	case "verify-gate-evidence":
		res, err = verifyGateEvidenceBundle(obj, expectedGate, hasExpectedGate)
	case "verify-freeze-readiness-dossier":
		res, err = verifyFreezeReadinessDossier(obj)
	case "verify-signed-gate-bundle":
		res, err = verifySignedGateBundle(obj, trustedKeyring, enforceSoD)
	case "verify-deployment-qualification":
		res, err = verifyDeploymentQualificationBundle(obj)
	case "verify-production-readiness":
		res, err = verifyProductionReadinessBundle(obj)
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
