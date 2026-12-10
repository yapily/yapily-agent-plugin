#!/usr/bin/env bash
# Run every CI check locally and print a pass/fail summary.
#
#   scripts/check-all.sh            run all checks
#   scripts/check-all.sh --offline  skip checks that need the internet
#
# Tools (macOS): brew install uv gitleaks lychee
#                npm install -g @anthropic-ai/claude-code
# A missing tool is reported as SKIP, not FAIL. CI runs every check.
# Keep these commands in step with .harness/ci.yaml.

set -uo pipefail

cd "$(dirname "$0")/.."

PLUGIN=plugins/yapily-agent-plugin
SKILLS_REF='git+https://github.com/agentskills/agentskills@69ef37e9424c#subdirectory=skills-ref'

offline=false
[[ "${1:-}" == "--offline" ]] && offline=true

results=()
failed=0

has() { command -v "$1" >/dev/null 2>&1; }

# run <name> <needs-network: yes|no> <required tool> <command...>
run() {
  local name=$1 network=$2 tool=$3
  shift 3
  if [[ "$network" == yes && "$offline" == true ]]; then
    results+=("SKIP  $name (offline)")
    return
  fi
  if ! has "$tool"; then
    results+=("SKIP  $name ($tool not installed)")
    return
  fi
  printf '\n==> %s\n' "$name"
  if "$@"; then
    results+=("PASS  $name")
  else
    results+=("FAIL  $name")
    failed=1
  fi
}

claude_validate() {
  claude plugin validate --strict . &&
    claude plugin validate --strict "./$PLUGIN"
}

skills_ref() {
  local rc=0
  for s in "$PLUGIN"/skills/*/; do
    uvx --quiet --from "$SKILLS_REF" skills-ref validate "$s" || rc=1
  done
  return $rc
}

run "Claude Code plugin and marketplace" no  claude   claude_validate
run "Skills follow the Agent Skills spec" yes uvx     skills_ref
run "Manifests stay in sync"             no  python3 python3 scripts/check_manifests.py --offline
run "Manifests match their schemas"      yes uv      uv run --quiet --no-project --with jsonschema scripts/check_manifests.py
run "Eval sets are well formed"          no  python3 python3 scripts/check_evals.py
run "Skills send the plugin User-Agent"  no  python3 python3 scripts/check_user_agent.py
run "Skill endpoints exist in OpenAPI"   yes python3 python3 scripts/check_api_endpoints.py
run "Links resolve"                      yes lychee  lychee --config lychee.toml --no-progress README.md "$PLUGIN/README.md" "$PLUGIN/skills/**/SKILL.md"
run "No secrets in git history"          no  gitleaks gitleaks git --redact --config .gitleaks.toml .
run "No secrets in uncommitted files"    no  gitleaks gitleaks dir --redact --config .gitleaks.toml .

printf '\n==> Summary\n'
printf '  %s\n' "${results[@]}"

if [[ $failed -ne 0 ]]; then
  printf '\nSome checks failed.\n'
  exit 1
fi
printf '\nNo failures.\n'
