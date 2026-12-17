# Improve one behavior

This is a maintainer workflow, not an installed command. Start with a report or a private [retrospective](../cylpeng/reflect/README.md). A finding is not permission to edit, publish or use private records. Use only the authorized repository and scope.

## Before every feature

Name the decision that changes and find its current owner, including related guides and local overrides. Consider merging, moving or removing existing instructions before adding another route. Keep a single authoritative procedure and short links from its callers. If no refactor helps, record why in the review rather than moving files for symmetry. Keep evaluation prompts outside the installed skill. Retest affected routes, their nearest non-trigger and distribution links after each separable change.

## Decide whether to change Cylpeng

1. Identify the first divergence between the requested and actual outcome. Preserve successful controls. A valid contradiction of the researcher's prediction is not a bug. Separate an explicit instruction ignored in this task from a proposed default for everyone. Leave local preferences and project decisions out of shared rules.
2. Group reports by the same failing decision, not by wording. Check existing tests, guides and known issues when available. Keep severity (wrong conclusion, lost evidence, inconvenience) separate from readiness (needs evidence, reproducible, needs author judgment). Compare the incident revision with the current guide. Record which rule covered the case then and now, whether it was loaded, and whether the action ran. Mark gaps unknown. A pre-integration report can supply a regression case without establishing a current bug. If a clear rule was loaded but not followed, check execution before adding prose.
3. Before editing, freeze the revision, inputs and expected behavior. Reproduce with a fresh synthetic example. If it fails only intermittently, record every attempt. If evidence is insufficient, ask for the smallest missing record; do not promote a guessed cause. For a new capability, demonstrate the unmet need and a task that should stay out of scope.

## Choose the smallest effective repair

| First divergence | Repair to try | Evidence that would rule it out |
|---|---|---|
| Relevant guide never selected | Change the description or routing cue | The run already opened the right guide |
| Guide selected, wrong version used | Point to one authoritative input and identify the revision | The run used the approved input |
| A check exists but did not run | Connect it to the decision that consumes its result | The run executed it against the actual artifact |
| The check accepts the wrong answer | Introduce a known fault and change the observable or assertion | The existing check already rejects that fault |
| Two reasonable interpretations remain | Give a decision rule, paired examples and stopping condition | A deterministic check alone distinguishes them |

Prefer removing a source of inconsistency over adding instructions. Inspect repeated searches, missing access and expensive calls before adding context. Remove redundant guidance only after comparing behavior. Do not expand access to solve a missing-input problem.

For an issue draft record the kind, severity, readiness, public-safe reproduction, expected and observed outputs, and countercase. Do not publish it as part of diagnosis. After authorization change one cause at a time and [evaluate the change](evaluate.md). Keep, revise or revert the candidate, not unrelated work. Release, installation and closing issues require their own authorization.

## Design references

- [Poteto, pstack correct](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/correct/SKILL.md#L17-L26): prevent recurring mistakes structurally and prove a check on the failure.
- [Matt Pocock, retro](https://github.com/mattpocock/skills/blob/665a2d04a818b88e57e5f535f958794134857c25/skills/engineering/retro/SKILL.md#L13-L25): inspect the environment before adding a rule. [Writing for agents](https://github.com/mattpocock/skills/blob/665a2d04a818b88e57e5f535f958794134857c25/skills/productivity/writing-for-agents/SKILL.md#L76-L81): remove redundant steering. [Triage](https://github.com/mattpocock/skills/blob/665a2d04a818b88e57e5f535f958794134857c25/skills/engineering/triage/SKILL.md#L24-L37): separate issue category and state. [Diagnosing bugs](https://github.com/mattpocock/skills/blob/665a2d04a818b88e57e5f535f958794134857c25/skills/engineering/diagnosing-bugs/SKILL.md#L68-L86): minimize the reproduction.
