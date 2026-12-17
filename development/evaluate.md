# Evaluate a proposed change

Use after [diagnosis](improve.md). Decide the required outcomes before editing. The candidate must resolve the target failure without breaking an accepted behavior. Do not count a passing distribution test as evidence of a better scientific answer.

1. **Freeze a comparison.** Record revision, model, available files, permissions and inputs. Collect baseline outputs first. Use isolated contexts with the same questions and resources, except for the change. Do not give the grading notes to either run. Reject contaminated comparisons. Only synthetic or explicitly authorized inputs may leave the machine.
2. **Separate routes and answers.** For routing, start with only the entry guide and record the first selection. For behavior, give each run its version's relevant guide. Record actual file reads separately from a declared selection. Neither proves automatic discovery by the host. Include a natural request without the feature name and a near miss.
3. **Challenge the check.** Include a reproduction, a countercase where the opposite action is right, a previously unused transfer task and a neighboring workflow. A known bad output must fail the check and a valid alternative must pass. For science use an independent derivation, a primary source or saved evidence, not agreement with the proposing model. Repeat variable runs and retain failures. Report a single run as an example only.
4. **Inspect the artifacts.** Run `python3 -B -m unittest discover -s tests -v` from a clean distribution. For manual cases use [practice prompts](../tests/reflect.md) and compare against the stated evidence. Keep held-out cases separate from published practice prompts. Recheck all affected tasks after the last edit.
5. **Record the decision.** For each case keep ID, evidence, expected behavior, baseline and candidate outcomes, and remaining uncertainty. A new mandatory failure blocks adoption regardless of other improvements. Missing evidence means inconclusive. No observed gain means do not claim improvement. A corrected target with all required controls passing supports only the tested scope. Never publish or install automatically.

## Show the difference before release

For each user-facing feature, add a matched **no skill vs released candidate** example alongside the **old vs new** regression. Use the same synthetic request, model, effort, tools and fresh contexts. Record the exact guide inputs, revision, repeat count and unedited answers as in [Writing](../examples/writing.md). Check against the evidence, not fluency. Keep ties and regressions. For the caption, check both denominators, the floor and whether a guess became part of the caption. For the manuscript, check whether either answer confuses meeting the floor with preserving yield.

For main, feature a short pair in both READMEs only when a reader can see a meaningful difference. Explain it in one sentence, label translations and link all trials. If none stands out, report that in the evaluation instead. Never rewrite the baseline or present a draft-to-revision example as a no-skill comparison.

## Offline decision check

Run `python3 development/compare.py tests/fixtures/reflect-example.json` for a synthetic demonstration, not an actual experiment. Replace the example with independently graded outcomes. Use distinct case IDs and exactly one role per case: `target`, `countercase`, `transfer` or `neighbor`. Each row needs `before`, `after` (`pass`, `fail`, `unknown`) and an evidence note. The tool accepts multiple cases per role. Use `unknown` for unverified evidence. It checks the decision from those labels, not the labels themselves. Exit 0 means supported for this matrix, 1 means blocked, 2 means invalid input, 3 means inconclusive or no demonstrated gain.

## Design references

[Anthropic skill-creator](https://github.com/anthropics/skills/blob/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/skill-creator/SKILL.md#L169-L186) compares against a snapshot of the previous skill. [Matt Pocock's retro](https://github.com/mattpocock/skills/blob/665a2d04a818b88e57e5f535f958794134857c25/skills/engineering/retro/SKILL.md#L29-L44) separates implementation work from reviewing standards. See also Cylpeng's [writing evaluation](../tests/writing/evaluation.md) for evidence-based grading.
## Contribution assessment regression

Use [assessment cases](../tests/assessment/cases.json). Give the participant only one prompt per fresh session, never the criterion. Compare matched versions and tools; grade routing from actual reads separately from output. For output-only batch screening do not infer per-case routing. Cite evidence for each grade. Withhold a different task for transfer. Run `python3 development/compare.py grades.json --suite tests/assessment/cases.json` to reject missing, extra or relabeled cases even if every role occurs. A green unit test exercises the grader, not the assistant. No numeric merit scores.
