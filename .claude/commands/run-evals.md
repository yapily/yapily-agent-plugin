---
description: Run the eval suite for one or more Yapily skills (with skill vs without), grade the results and open the review viewer. Use when the user wants to evaluate, benchmark or re-test a skill under plugins/yapily-agent-plugin/skills/.
argument-hint: "<skill-name|all> [--baseline previous] [--runs N] [--cases 1,3]"
disable-model-invocation: true
---

Run the skill evals for: $ARGUMENTS

Use the `skill-creator:skill-creator` skill to drive the workflow: runs, grading, benchmark and viewer.
This repo's rules in `AGENTS.md` take precedence over skill-creator's defaults where they differ.

## What to evaluate

Read the arguments:

- **Skill:** a folder name under `plugins/yapily-agent-plugin/skills/`, such as `yapily-data-hosted`, or
  `all` for every skill that has `evals/<skill>/evals.json`. If none is given, list the skills and ask which one.
- **`--baseline previous`:** compare against the previous version instead of no skill. Snapshot the
  current `SKILL.md` into `<skill>-workspace/skill-snapshot-<date>/` before running, and point the baseline
  runs at the snapshot. Otherwise the baseline is **no skill**.
- **`--runs N`:** runs per configuration. Default 1. Use 3 or more for variance.
- **`--cases 1,3`:** run only those eval IDs. Default: all.

Before starting, tell the user what you'll run and roughly what it costs: about 8 runs and 4 graders per
skill, about 1M tokens and 15–30 minutes. Then go ahead.

## Inputs

- Skill: `plugins/yapily-agent-plugin/skills/<skill>/SKILL.md`
- Test set: `evals/<skill>/evals.json`
- Answer key: `evals/<skill>/api-ground-truth.md`
- Workspace: `<skill>-workspace/` at the repo root (gitignored). Use the next unused `iteration-<N>/`.
  Lay it out as `iteration-<N>/eval-<id>-<name>/{with_skill,without_skill}/run-<k>/`, the structure
  skill-creator's `aggregate_benchmark` expects. Write `eval_metadata.json` for each eval.

## Rules for executor runs

- Use model `sonnet` for every subagent. 
- **Allow docs access through the web only:** WebSearch and WebFetch. Tell runs not to use any MCP tools,
  including yapily-docs if the session has it connected. The plugin doesn't ship it, so users won't have it.
  Never tell runs to work from memory.
- **Never let executors read `evals/`.** It holds the assertions and the answer key.
  - With-skill runs read `plugins/yapily-agent-plugin/skills/<skill>/SKILL.md` and any files it
    references. Nothing else in the repo.
  - Baseline runs read nothing in the repo.
  - Both write only to their own `outputs/` folder.
- For negative test cases, those that shouldn't trigger the skill, give the with-skill run only the skill's
  path. Let it decide from the description whether the skill applies.
- Ask each run to write `NOTES.md` in its outputs, listing the docs and tools it used.
- Launch all with-skill and baseline runs together, in the background.
- When each run finishes, save `timing.json` (`total_tokens`, `duration_ms`, `total_duration_seconds`)
  from the task notification right away. It isn't stored anywhere else.

## Grading

- Script the `[regex]` assertions. Use Sonnet graders, one per eval, for the rest, following
  skill-creator's `agents/grader.md`.
- Grade against `api-ground-truth.md`, never against `SKILL.md`. Judge each assertion **strictly by its
  own wording**. Put real defects that no assertion covers in `eval_feedback`, not in a FAIL.
- Write `grading.json` to each `run-<k>/` folder. Use the fields `text`, `passed` and `evidence`.
- Check surprising verdicts yourself against the code and the docs before accepting them. If the answer
  key turns out to be wrong, fix `api-ground-truth.md`, note it, and regrade.

## Report

1. Run `python -m scripts.aggregate_benchmark <workspace>/iteration-<N> --skill-name <skill>` from the
   skill-creator directory. Fix the metadata it writes (models, runs per configuration). Add analyst notes:
   - assertions that don't tell the configurations apart
   - failures with the skill
   - defects the assertions missed
   - cost
2. Open the viewer with `eval-viewer/generate_review.py`. Use Python 3.10 or later (`uv run --python 3.12`).
   Pass `--previous-workspace` when there's an earlier iteration. Stop any viewer already running on port
   3117 first.
3. Give the user a summary:
   - a per-eval table: with skill vs without, tokens and time
   - what the skill fixed, and what still fails
   - suggested next steps
4. Don't edit `SKILL.md` or `evals.json` unless the user asks. Propose changes instead.
