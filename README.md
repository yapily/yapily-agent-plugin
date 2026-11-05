# Yapily Agent Plugin

Official Yapily plugin for AI coding assistants: Claude Code, Cursor and Codex. It gives your agent
skills for building Yapily integrations with Hosted Pages: pay-by-bank payments, account data (AIS) and
commercial variable recurring payments (cVRP). It also connects your agent to the Yapily Docs MCP server,
so the agent can check the live API reference while it works.

> ⚠️ **Evaluation notice**: This project is in an evaluation phase. It isn't covered by standard support and
> may change without notice. Features may be incomplete or missing. Use at your own risk.

## Contents

- [What's included](#whats-included)
- [Before you start](#before-you-start)
- [Installation](#installation)
- [Skills](#skills)
- [Yapily Docs MCP server](#yapily-docs-mcp-server)
- [How the skills are evaluated](#how-the-skills-are-evaluated)
- [Repository layout](#repository-layout)
- [Static checks](#static-checks)
- [Feedback](#feedback)
- [License](#license)

## What's included

| Component                | What it does                                                                                     |
|--------------------------|--------------------------------------------------------------------------------------------------|
| **3 skills**             | Step-by-step guidance, verified request bodies and known pitfalls for each Hosted Pages product. |
| **Yapily Docs MCP server** | Live search over Yapily's documentation and OpenAPI spec.                                      |

## Before you start

The skills help your agent write integration code. To run that code against Yapily you need:

- **A Yapily account.** Create an application in the [Yapily Console](https://console.yapily.com/) to get an
  **Application ID** and **Application Secret**.
- **Hosted Pages access.** Hosted Pages is in beta. Contact your Customer Success Manager to enable it.
- **cVRP and webhooks access, if you need them.** Both are in private beta, also arranged through your
  Customer Success Manager.

> 🔒 Keep your Application Secret, consent tokens and webhook secrets out of chat, code and git. The skills
> read them from environment variables, and so should your app.

## Installation

### Claude Code

Add the Yapily marketplace and install the plugin:

```
/plugin marketplace add yapily/yapily-skills-plugin
/plugin install yapily-agent-plugin@yapily
```

You get all three skills and the Yapily Docs MCP server. Check what loaded with
`claude plugin details yapily-agent-plugin`.

### Cursor, Codex and other agents

Install the skills with [`npx skills`](https://github.com/vercel-labs/skills#supported-agents):

```bash
npx skills add yapily/yapily-skills-plugin -a claude-code -a cursor -a codex
```

Add `--skill <name>` to install one skill, or `-g` to install for every project.
`npx skills` installs the skills only. Add the [Yapily Docs MCP server](#yapily-docs-mcp-server) separately.

### Manual installation

Copy the folders under [`skills/`](skills/) into your agent's skills directory. For example, use
`~/.claude/skills/` for Claude Code, or `.agents/skills/` in your project for Cursor and Codex.

### Local development

To try changes from a clone of this repository in Claude Code:

```bash
claude --plugin-dir .
```

## Skills

Your agent picks the right skill automatically from what you ask. You don't need to name it.

| Skill | Use it for | Example prompt |
|-------|------------|----------------|
| [`yapily-single-payments-hosted`](skills/yapily-single-payments-hosted/SKILL.md) | One-off pay-by-bank payments: creating the payment request, redirecting the payer, payment status and phases, webhooks. | "Add Yapily pay-by-bank checkout to my app using Hosted Pages" |
| [`yapily-data-hosted`](skills/yapily-data-hosted/SKILL.md) | Reading accounts, balances and transactions (AIS): consent requests, the consent token, consent health, reconfirmation and revocation. | "Connect a user's bank with Yapily and fetch their balances and transactions" |
| [`yapily-cvrp-hosted`](skills/yapily-cvrp-hosted/SKILL.md) | Commercial VRP mandates: setting limits, executing repeat payments, funds checks, dormancy and revocation. | "Set up a Yapily commercial VRP mandate and charge customers monthly" |

These skills cover **Hosted Pages** only. Each skill says what it doesn't cover:

- Yapily's Direct API, where you build your own bank-selection and consent screens
- sweeping VRP
- bulk, scheduled and periodic payments
- card payments

## Yapily Docs MCP server

The [Yapily Docs MCP server](https://docs.yapily.com/resources/ai-agents#connect-over-mcp) gives your agent
search over Yapily's documentation and API description. It runs at `https://docs.yapily.com/mcp`.

The Claude Code plugin adds it automatically. To add it on its own in Claude Code:

```bash
claude mcp add --transport http yapily-docs https://docs.yapily.com/mcp
```

For other agents, see their MCP setup guide and use the URL above with the streamable HTTP transport.

| Tool | What it does |
|------|--------------|
| `search_yapily_api_documentation` | Searches the docs for guides, API references and code examples. |
| `query_docs_filesystem_yapily_api_documentation` | Runs read-only shell queries (`rg`, `cat`, `jq`) over the docs pages and OpenAPI specs, for exact keyword matches. |
| `submit_feedback` | Reports an incorrect, outdated or broken docs page to the Yapily docs team. |

## How the skills are evaluated

Each skill has a test set in `skills/<skill>/evals/`:

- `evals.json` holds realistic prompts and the assertions that check each output.
- `api-ground-truth.md` holds the API facts the assertions are graded against, checked against the OpenAPI
  spec and docs.

Every prompt runs twice, once with the skill and once without it. Both runs can search the docs. Graders score
each output against `api-ground-truth.md`, never against the skill's own text. For the full rules, see
[`AGENTS.md`](AGENTS.md).

Latest results (one run per configuration):

| Skill | With skill | Without skill |
|-------|-----------:|--------------:|
| `yapily-single-payments-hosted` | 100% | 86% |
| `yapily-data-hosted` | 100% | 88% |
| `yapily-cvrp-hosted` | 100% | 94% |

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
your browser. If the pass rates change, update the results table above by hand. For the full rules the
command follows, see [`.claude/commands/run-evals.md`](.claude/commands/run-evals.md).

## Repository layout

```
skills/<skill>/SKILL.md          The skill itself
skills/<skill>/evals/            Test set and API ground truth (not loaded by agents)
.claude-plugin/plugin.json       Claude Code plugin manifest
.claude-plugin/marketplace.json  Claude Code marketplace listing
.mcp.json                        Yapily Docs MCP server (Claude Code format)
plugin.json                      Agent Plugins manifest, with Codex listing details
mcp.json                         Yapily Docs MCP server (Agent Plugins format)
AGENTS.md                        Rules for agents working in this repo, including how to run evals
.claude/commands/run-evals.md    The /run-evals command for Claude Code
scripts/                         CI checks (manifests, eval sets, API endpoints)
.harness/ci.yaml                 Harness CI pipeline
.harness/triggers/               Harness trigger definitions (pull request, push to main, nightly)
lychee.toml, .gitleaks.toml      Link-checker and secret-scanner config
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
| `scripts/check_evals.py` | Malformed eval sets |
| `scripts/check_api_endpoints.py` | Skills that mention an endpoint missing from Yapily's OpenAPI spec |
| lychee | Broken links in the README and skills |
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

Licensed under the [Apache License, Version 2.0](LICENSE). See [NOTICE](NOTICE) for attribution.

"Yapily" is a trademark of Yapily Ltd. The license doesn't grant permission to use Yapily's trade names,
trademarks or product names (see section 6 of the License).
