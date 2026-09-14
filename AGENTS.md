## Skill evals

Each skill's test set lives in `skills/<skill>/evals/`:
- `evals.json` holds the prompts and assertions.
- `api-ground-truth.md` holds the verified API facts that graders score against.

Generated runs go in `<skill>-workspace/` at the repo root. That folder is gitignored.

When running skill evals:
- Executor runs must be allowed WebSearch, WebFetch and MCP tools (including yapily-docs). Never
  instruct them to work from memory only.
- Executor runs must not read anything under `skills/<skill>/evals/`. It contains the assertions
  and the answer key. With-skill runs may read `SKILL.md` and any files it references. Baseline
  runs may read neither. Graders read `evals/` and the run outputs.
- Grade against `api-ground-truth.md` (the real API), never against `SKILL.md` text.
