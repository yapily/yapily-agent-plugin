# Yapily Agent Plugin

Official Yapily plugin for AI coding assistants: Claude Code, Cursor and Codex. It gives your agent
skills for building Yapily integrations with Hosted Pages: pay-by-bank payments, account data (AIS) and
commercial variable recurring payments (cVRP). It also connects your agent to the Yapily Docs MCP server,
so the agent can check the live API reference while it works.

> ⚠️ **Beta**: This plugin is in [Beta](https://docs.yapily.com/getting-started/glossary#beta). You can use it
> now, but its coverage may be limited and it may change before general release. The skills give guidance, not
> guarantees, so test the code they help you write before you use it in production. The Yapily products the
> skills cover have their own release status; see [Before you start](#before-you-start).

## Contents

- [What's included](#whats-included)
- [Before you start](#before-you-start)
- [Installation](#installation)
- [Skills](#skills)
- [Yapily Docs MCP server](#yapily-docs-mcp-server)
- [Feedback](#feedback)
- [Privacy](#privacy)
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
- **Hosted Pages access.** Hosted Pages is in [Beta](https://docs.yapily.com/getting-started/glossary#beta).
  Contact your Customer Success Manager to enable it.
- **cVRP and webhooks access, if you need them.** Both are in
  [Private Beta](https://docs.yapily.com/getting-started/glossary#private-beta), also arranged through your
  Customer Success Manager.

> 🔒 Keep your Application Secret, consent tokens and webhook secrets out of chat, code and git. The skills
> read them from environment variables, and so should your app.

## Installation

### Claude Code

Add the Yapily marketplace and install the plugin:

```
/plugin marketplace add yapily/yapily-agent-plugin
/plugin install yapily-agent-plugin@yapily
```

You get all three skills and the Yapily Docs MCP server. Check what loaded with
`claude plugin details yapily-agent-plugin`.

### Cursor, Codex and other agents

Install the skills with [`npx skills`](https://github.com/vercel-labs/skills#supported-agents):

```bash
npx skills add yapily/yapily-agent-plugin -a claude-code -a cursor -a codex
```

Add `--skill <name>` to install one skill, or `-g` to install for every project.
`npx skills` installs the skills only. Add the [Yapily Docs MCP server](#yapily-docs-mcp-server) separately.

### Manual installation

Copy the folders under [`skills/`](skills/) into your agent's skills directory. For example, use
`~/.claude/skills/` for Claude Code, or `.agents/skills/` in your project for Cursor and Codex.

## Skills

Your agent picks the right skill automatically from what you ask. You don't need to name it.

| Skill | Use it for | Example prompt |
|-------|------------|----------------|
| [`yapily-single-payments-hosted`](skills/yapily-single-payments-hosted/SKILL.md) | One-off pay-by-bank payments: creating the payment request, redirecting the payer, payment status and phases, webhooks. | "Add Yapily pay-by-bank checkout to my app using Hosted Pages" |
| [`yapily-data-hosted`](skills/yapily-data-hosted/SKILL.md) | Reading accounts, balances and transactions (AIS): consent requests, the consent token, consent health, reconfirmation and revocation. | "Connect a user's bank with Yapily and fetch their balances and transactions" |
| [`yapily-cvrp-hosted`](skills/yapily-cvrp-hosted/SKILL.md) | Commercial VRP mandates: setting limits, executing repeat payments, funds checks, dormancy and revocation. UK only, for the use cases the UKPI scheme allows. | "Set up a Yapily commercial VRP mandate and charge customers monthly" |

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

## Feedback

- **Bugs and requests:** [open an issue](https://github.com/yapily/yapily-agent-plugin/issues) or contact
  [Yapily support](https://docs.yapily.com/resources/support)

## Privacy

See Yapily's [Privacy Policy](https://www.yapily.com/legal/privacy-policy).

## License

Licensed under the [Apache License, Version 2.0](LICENSE). See [NOTICE](NOTICE) for attribution.

"Yapily" is a trademark of Yapily Ltd. The license doesn't grant permission to use Yapily's trade names,
trademarks or product names (see section 6 of the License). This plugin provides developer guidance only. Users remain 
responsible for testing their applications and for their own regulatory obligations.
