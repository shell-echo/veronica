#!/usr/bin/env bash

set -euo pipefail

usage() {
  printf 'usage: %s staged | revision <commit>\n' "$0" >&2
  exit 2
}

test "$#" -ge 1 || usage

mode=$1
subject_ref=
case "$mode" in
  staged)
    test "$#" -eq 1 || usage
    ;;
  revision)
    test "$#" -eq 2 || usage
    subject_ref=$(git rev-parse --verify "$2^{commit}")
    ;;
  *)
    usage
    ;;
esac

repository_root=$(git rev-parse --show-toplevel)
cd "$repository_root"

required_paths=(
  AGENTS.md
  README.md
  REFERENCES.md
  ROADMAP.md
  STATUS.md
  TERMINOLOGY.md
  plans/README.md
  plans/PC00_GIT_NATIVE_PROJECT_CONTROL_BOOTSTRAP.md
  plans/BP00_MINIMUM_ARCHITECTURE_BASELINE.md
  plans/BP01_AGENT_EXECUTION_CONTEXT_AND_MULTI_AGENT.md
  plans/BP02_EXTENSION_PROVIDER_MODULE_AND_MODEL.md
  plans/BP03_SECURITY_TENANCY_AND_DATA_GOVERNANCE.md
  plans/BP04_CONTROL_PLANE_RELIABILITY_AND_OPERABILITY.md
  plans/BP05_KERNEL_WITNESS_EVALUATION_AND_FREEZE.md
  scripts/validate-project-control.sh
)

deprecated_pattern='ProjectControlBootstrapDecision|ProjectControlSourceRebindResult|ProjectControlPostCommitAuditResult|ProjectControlRevisionConsumptionDecision|ProjectControlLedgerRecord|PENDING_INITIAL_COMMIT|PENDING_BOOTSTRAP_DECISION|PENDING_BOOTSTRAP_DECISION_LEDGER'

if test "$mode" = staged
then
  git diff --cached --check
  test -z "$(git ls-files --unmerged)"
  test -z "$(git diff --name-only)"
  test -z "$(git ls-files --others --exclude-standard)"

  for required_path in "${required_paths[@]}"
  do
    git cat-file -e ":$required_path"
  done

  deprecated_output=$(git grep --cached -n -E "$deprecated_pattern" -- '*.md' || true)
  test -z "$deprecated_output" || {
    printf '%s\n' "$deprecated_output" >&2
    exit 1
  }
else
  for required_path in "${required_paths[@]}"
  do
    git cat-file -e "$subject_ref:$required_path"
  done

  deprecated_output=$(git grep -n -E "$deprecated_pattern" "$subject_ref" -- '*.md' || true)
  test -z "$deprecated_output" || {
    printf '%s\n' "$deprecated_output" >&2
    exit 1
  }
fi

manifest_rows=$(mktemp)
manifest_file=$(mktemp)
trap 'rm -f "$manifest_rows" "$manifest_file"' EXIT

if test "$mode" = staged
then
  while IFS= read -r -d '' index_entry
  do
    metadata=${index_entry%%$'\t'*}
    path=${index_entry#*$'\t'}
    file_mode=${metadata%% *}
    content_digest=$(git show ":$path" | shasum -a 256 | awk '{print $1}')
    printf '%s\t%s\t%s\n' "$path" "$file_mode" "$content_digest" >> "$manifest_rows"
  done < <(git ls-files -s -z)
  validation_subject=staged
  validator_digest=$(git show ':scripts/validate-project-control.sh' | shasum -a 256 | awk '{print $1}')
else
  while IFS= read -r -d '' tree_entry
  do
    metadata=${tree_entry%%$'\t'*}
    path=${tree_entry#*$'\t'}
    file_mode=${metadata%% *}
    content_digest=$(git show "$subject_ref:$path" | shasum -a 256 | awk '{print $1}')
    printf '%s\t%s\t%s\n' "$path" "$file_mode" "$content_digest" >> "$manifest_rows"
  done < <(git ls-tree -r -z "$subject_ref")
  validation_subject=$subject_ref
  validator_digest=$(git show "$subject_ref:scripts/validate-project-control.sh" | shasum -a 256 | awk '{print $1}')
fi

LC_ALL=C sort "$manifest_rows" | awk -F '\t' '{print $2 "  " $3 "  " $1}' > "$manifest_file"
manifest_digest=$(shasum -a 256 "$manifest_file" | awk '{print $1}')

printf 'validation_subject=%s\n' "$validation_subject"
printf 'validator_sha256=%s\n' "$validator_digest"
printf 'manifest_sha256=%s\n' "$manifest_digest"
printf 'manifest_begin\n'
sed 's/^/  /' "$manifest_file"
printf 'manifest_end\n'
