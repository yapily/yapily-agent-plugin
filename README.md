# Yapily Agent Plugin

Official Yapily plugin for AI coding assistants: Claude Code, Cursor and Codex. It gives your agent
skills for building Yapily integrations with Hosted Pages: pay-by-bank payments, account data (AIS) and
commercial variable recurring payments (cVRP), plus the Yapily Docs MCP server.

> ⚠️ **Evaluation notice**: This project is in an evaluation phase. It isn't covered by standard support and
> may change without notice. Features may be incomplete or missing. Use at your own risk.

**To install and use the plugin, see the [plugin README](plugins/yapily-agent-plugin/README.md).**

This page is for contributors. The plugin that ships to users is
[`plugins/yapily-agent-plugin/`](plugins/yapily-agent-plugin/). Everything else in this repo (evals, CI checks,
agent rules) stays here and doesn't ship.

## Contents

- [Local development](#local-development)
- [How the skills are evaluated](#how-the-skills-are-evaluated)
- [Repository layout](#repository-layout)
- [Static checks](#static-checks)
- [Feedback](#feedback)
- [License](#license)

## Local development

To try changes from a clone of this repository in Claude Code:

```bash
claude --plugin-dir plugins/yapily-agent-plugin
```

Keep anything users don't need out of `plugins/yapily-agent-plugin/`. Only that folder ships.

## How the skills are evaluated

Each skill has a test set in `evals/<skill>/`:

- `evals.json` holds realistic prompts and the assertions that check each output.
- `api-ground-truth.md` holds the API facts the assertions are graded against, checked against the OpenAPI
  spec and docs.

The test sets live outside the plugin folder, so the answer keys don't ship with the skills.

Every prompt runs twice, once with the skill and once without it. Both runs can search the docs. Graders score
each output against `api-ground-truth.md`, never against the skill's own text. For the full rules, see
[`AGENTS.md`](AGENTS.md).

### Running the evals

Run the evals in Claude Code from a clone of this repo, with the
[skill-creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator) plugin installed:

```
/run-evals yapily-data-hosted                    # one skill, with skill vs without
/run-evals all                                   # every skill
/run-evals yapily-data-hosted --baseline previous  # did my SKILL.md edit help?
/run-evals yapily-data-hosted --runs 3           # repeat runs, for variance
/run-evals yapily-data-hosted --cases 1,3        # only some eval IDs
```

Each skill takes about 1M tokens and 15–30 minutes, which is why evals aren't part of CI. Run them when you
change a `SKILL.md`. Results go in the gitignored `<skill>-workspace/` folder, and a review viewer opens in
your browser. For the full rules the command follows, see [`.claude/commands/run-evals.md`](.claude/commands/run-evals.md).

The root `.mcp.json` gives Claude Code sessions in this repo the Yapily Docs MCP server, which eval runs
need. It's a copy of the plugin's `.mcp.json`; `scripts/check_manifests.py` checks they match.

## Repository layout

```
plugins/yapily-agent-plugin/          The plugin. Only this folder ships to users.
  skills/<skill>/SKILL.md             The skill itself
  .claude-plugin/plugin.json          Claude Code plugin manifest
  .mcp.json                           Yapily Docs MCP server (Claude Code format)
  plugin.json                         Agent Plugins manifest, with Codex listing details
  mcp.json                            Yapily Docs MCP server (Agent Plugins format)
  README.md                           User-facing README and directory listing text
  LICENSE, NOTICE                     Licence and attribution
.claude-plugin/marketplace.json       Claude Code marketplace listing, pointing at the plugin folder
evals/<skill>/                        Test set and API ground truth for each skill
.mcp.json                             Copy of the plugin's .mcp.json, for eval runs in this repo
AGENTS.md                             Rules for agents working in this repo, including how to run evals
.claude/commands/run-evals.md         The /run-evals command for Claude Code
scripts/                              CI checks (manifests, eval sets, API endpoints)
.harness/ci.yaml                      Harness CI pipeline
.harness/triggers/                    Harness trigger definitions (pull request, push to main, nightly)
lychee.toml, .gitleaks.toml           Link-checker and secret-scanner config
LICENSE                               Copy of the plugin's licence, so GitHub shows it
```

## Static checks

CI runs on [Harness](https://www.harness.io/), using the pipeline in [`.harness/ci.yaml`](.harness/ci.yaml).
It runs on every pull request and every push to `main`, and nightly to catch changes to Yapily's API or
docs. The triggers that start it are defined in [`.harness/triggers/`](.harness/triggers/). Harness stores
triggers outside the repo, so if you change a trigger file, update the trigger in Harness to match.

| Check | What it catches |
|-------|-----------------|
| `claude plugin validate --strict` | Invalid Claude Code plugin or marketplace manifest |
| `skills-ref validate` | Skills that break the [Agent Skills spec](https://agentskills.io/specification) |
| `scripts/check_manifests.py` | Manifests that fail their schemas, or that drift out of sync (name, version, MCP URL) |
| `scripts/check_evals.py` | Malformed eval sets, and eval sets with no matching skill |
| `scripts/check_api_endpoints.py` | Skills that mention an endpoint missing from Yapily's OpenAPI spec |
| lychee | Broken links in the READMEs and skills |
| gitleaks | Secrets committed anywhere in the git history |

To run every check locally, install the tools once, then run the script:

```bash
brew install uv gitleaks lychee            # macOS; see each tool's docs for other platforms
npm install -g @anthropic-ai/claude-code   # skip if you already have Claude Code

scripts/check-all.sh             # all checks
scripts/check-all.sh --offline   # skip checks that need the internet
```

The script prints a summary and exits non-zero if any check fails. It reports a missing tool as `SKIP`, not
`FAIL`, so you can run it before installing everything. CI runs every check.

The skill evals aren't part of CI. Run them with `/run-evals` when you change a `SKILL.md` (see
[Running the evals](#running-the-evals)).

## Feedback

- **Bugs and requests:** [open an issue](https://github.com/yapily/yapily-skills-plugin/issues)
- **Problems with Yapily's docs:** ask your agent to use the MCP server's `submit_feedback` tool, or contact
  [Yapily support](https://docs.yapily.com/resources/support)

## License

Licensed under the [Apache License, Version 2.0](LICENSE). See
[NOTICE](plugins/yapily-agent-plugin/NOTICE) for attribution.

"Yapily" is a trademark of Yapily Ltd. The license doesn't grant permission to use Yapily's trade names,
trademarks or product names (see section 6 of the License).
