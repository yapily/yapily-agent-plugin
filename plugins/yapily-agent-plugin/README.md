# Yapily Agent Plugin

Yapily's plugin for AI coding assistants. It gives your agent
skills for building Yapily integrations with Hosted Pages: pay-by-bank payments, account data (AIS) and
commercial variable recurring payments (cVRP).

> ⚠️ **Beta**: This plugin is in [Beta](https://docs.yapily.com/getting-started/glossary#beta). You can use it
> now, but its coverage may be limited and it may change before general release. The skills give guidance, not
> guarantees, so test the code they help you write before you use it in production. The Yapily products the
> skills cover have their own release status; see [Before you start](#before-you-start).

## Contents

- [What's included](#whats-included)
- [Before you start](#before-you-start)
- [Installation](#installation)
- [Skills](#skills)
- [Feedback](#feedback)
- [Privacy](#privacy)
- [License](#license)

## What's included

Three skills, one for each Hosted Pages product. Each gives your agent step-by-step guidance, example request
bodies and known pitfalls. See [Skills](#skills) for what each one covers.

Code written with the skills sends a header that tells Yapily it came from the plugin. See
[Privacy](#privacy) for what it contains and how to remove it.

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

You get all three skills. Check what loaded with `claude plugin details yapily-agent-plugin`.

### Manual installation

Copy the folders under [`skills/`](skills/) into your agent's skills directory. For example, use
`~/.claude/skills/` for Claude Code.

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

## Feedback

- **Bugs and requests:** [open an issue](https://github.com/yapily/yapily-agent-plugin/issues) or contact
  [Yapily support](https://docs.yapily.com/resources/support)
- **Pull requests:** we don't accept pull requests from outside Yapily. Open an issue instead.

## Privacy

The plugin doesn't collect or send any data. It's a set of instructions your coding agent reads; it has no code
that runs on its own.

### How Yapily knows code came from the plugin

When a skill helps your agent write code that calls Yapily, it adds a `User-Agent` header to every request:

```
User-Agent: yapily-agent-plugin/{skill-version} ({skill-name})
```

For example, code written with the Data skill sends:

```
User-Agent: yapily-agent-plugin/1.0.0 (yapily-data-hosted)
```

The header names the plugin, the version of the skill that guided the code and that skill's name. It contains no
personal data, no credentials and none of your code. Yapily already knows which application sends each request,
from your Application ID. The header tells us only that the request came from code written with the plugin. We
use it to see whether the plugin helps people build working integrations and which skills need improving.

The header is part of your code, so you can see it, change it or remove it. Removing it doesn't change how the API
behaves.

For how Yapily handles data, see Yapily's [Privacy Policy](https://www.yapily.com/legal/privacy-policy).

## License

Licensed under the [Apache License, Version 2.0](LICENSE). See [NOTICE](NOTICE) for attribution.

"Yapily" is a trademark of Yapily Ltd. The license doesn't grant permission to use Yapily's trade names,
trademarks or product names (see section 6 of the License). This plugin provides developer guidance only. Users remain 
responsible for testing their applications and for their own regulatory obligations.
