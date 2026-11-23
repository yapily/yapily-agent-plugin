## Repo layout

The plugin that ships to users is `plugins/yapily-agent-plugin/`. Everything outside it is for
contributors and doesn't ship. Keep files that users don't need (evals, scripts, CI config, docs)
out of the plugin folder.

## Skill evals

Each skill lives in `plugins/yapily-agent-plugin/skills/<skill>/`. Its test set lives in `evals/<skill>/`:
- `evals.json` holds the prompts and assertions.
- `api-ground-truth.md` holds the verified API facts that graders score against.

Generated runs go in `<skill>-workspace/` at the repo root. That folder is gitignored.

When running skill evals:
- Executor runs must be allowed WebSearch, WebFetch and MCP tools (including yapily-docs). Never
  instruct them to work from memory only.
- Executor runs must not read anything under `evals/`. It contains the assertions and the answer
  key. With-skill runs may read `SKILL.md` and any files it references. Baseline runs may read
  neither. Graders read `evals/` and the run outputs.
- Grade against `api-ground-truth.md` (the real API), never against `SKILL.md` text.
