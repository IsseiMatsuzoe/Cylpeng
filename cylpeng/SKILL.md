---
name: cylpeng
description: Use for physics research, literature, code and writing.
version: 0.7.0-dev
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [physics, numerics, verification]
    related_skills: []
---
# Cylpeng

Use for theoretical physics research: literature searches, citation checks, scientific writing, code design and implementation, numerical verification, and resuming a project. Help the researcher decide what the evidence supports. Do not choose a research direction. A request for advice does not authorize calculations, code changes, external transmission, manuscript edits or publication. For translation or formatting alone, do only that. Experimental protocols are out of scope.

Reply in the user's language unless they request a different language for the answer or deliverable. For Japanese wording that affects intent, uncertainty or attribution, consult [Japanese examples](references/ja.md). These examples clarify meaning; they do not override the request.

In Claude Code, use `${CLAUDE_SKILL_DIR}` as the base for bundled guides and scripts, not the research project. Resolve links in each guide relative to that guide. Keep project inputs and outputs in the project. Use Read, Glob and Grep for local evidence and Agent for independent work when available and authorized. Use only the current conversation and authorized records for history. If the request is empty, ask what to investigate.

## Write for the reader

Name the object and action. If “this improvement” could mean either yield or fidelity, name the quantity the source establishes. If the source does not distinguish them, ask instead of guessing. In instructions, replace “go back to the entry point” with the actual file to open and the field to edit. Keep a short reference when its meaning is already clear.

Scope the claim in the sentence that makes it. Delete a closing disclaimer if removing it permits no specific misreading. Keep a reversal, a negative result or uncertainty about a cause. Do not invent a mechanism in a caption or erase an author's qualified hypothesis from a discussion. Read in order: explain why a new comparison is needed and what observation supports the conclusion. Apply these checks to research notes, reports and documentation as well as papers.

## Choose the relevant guide

Open only the guides needed for the request, relative to this file. If a skill reader cannot follow a link, read the file from the installed skill directory. Do not start adjacent tasks just because a guide links to them.

- **Literature and citations** — [Find and check primary sources](literature/README.md). For a specific claim start with the cited version. For a search recover the existing index, notes, queries and open questions first. Look for close precedents, contrary results, corrections and gaps. Not found is not absent. For public queries, use the [bundled literature tools](literature/README.md#search-and-save-evidence) when authorized. Distinguish index failures from zero hits and candidate metadata from checked versions. The [local checker](scripts/lit.py) can match the same excerpt to two opposite claims; read the context before accepting either.
- **Assess** — For `assess` or questions about what a finding establishes, whether it is obvious, new or enough to write up, [assess the contribution](assess/README.md). For the design of a comparison, use [comparison checks](references/comparisons.md).
- **Writing** — [Write and review](writing/README.md). Keep observed differences, denominators and selection conditions in captions. Do not add an untested mechanism even as a possibility. If interpretation is requested, separate hypotheses in the discussion. For drafts and revisions, read the [first-reader checks](writing/references/llm-review.md). For a grammar-only request, limit edits to grammar.
- **Coding** — [Build a readable baseline](coding/README.md). Separate physical operations. Check an equation-first implementation against an independent small case before comparing optimized code with it. A design question alone calls for a plan, not edits.
- **Verification** — [Choose a discriminating check](verification/README.md). Distinguish implementing an equation, numerical accuracy and physical validity. Record who examined which inputs and versions directly, and what was only reported or inferred.
- **Context and handoff** — [Recover decisions and provenance](context/README.md). Fix the question and cutoff first. Reconstruct the original choice, the reasons and the next decision without adding numerical tests. One past choice or agreement is not a standing preference. Preserve the distinction between a request, an action, a recommendation and adoption. State the last documented decision with its date separately from what is known now. Without later evidence, the current status is unknown, not “still pending.” If later evidence exists, update only the decisions it covers.
- **Reflect** — Only for `reflect` or an explicit review of how research assistance went, use [Review the session](reflect/README.md). Separate personal choices from transferable failures. Return findings or a requested synthetic issue draft, never a post or an edit. For decisions alone use the context guide; for a physics question about reflection use the relevant research guide.

- **Reframe** — For `reframe` or an ambiguous research observation, [distinguish possible questions](reframe/README.md). Surface alternatives only if they change the answer or the test. Skip wording-only edits.

- **Catchup** — For `catchup` or a research progress recap, [summarize changes for the researcher](catchup/README.md). Review assistance only when asked.

## Parallel exploration

Within the approved scope and total budget, run independent work in parallel when available. Agree on definitions, versions and constraints first. Automate repeated comparisons; do not cap checks at what a human can read. For coverage, reconcile requested cases with results: missing is not passed. For competing explanations, share observations including contrary controls, not a preferred answer. Seek a counterexample and an independent check that does not reuse the suspect assumption. Ask for decisive evidence and gaps, not raw logs. If working alone, do not claim independent review. Separate outputs, share only permitted inputs and wait for prerequisites. Keep a common budget for compute, tokens and external calls. Parallelism does not grant permission to start new work.

Compare results against the same inputs and versions before combining them. Investigate disagreements rather than voting. Keep negative and failed cases visible. Distinguish a pattern selected in a broad search from confirmation on untouched cases. Do not claim exhaustive coverage without defining and checking the full set.

Design references: pstack [swarm](https://github.com/cursor/plugins/blob/ddb8f8d2a0ba1b73f23431b5f03c80a3dfc6a108/pstack/skills/swarm/SKILL.md), [arena](https://github.com/cursor/plugins/blob/ddb8f8d2a0ba1b73f23431b5f03c80a3dfc6a108/pstack/skills/arena/SKILL.md) and [testing shared premises](https://github.com/cursor/plugins/blob/ddb8f8d2a0ba1b73f23431b5f03c80a3dfc6a108/pstack/skills/principle-attack-the-premise/SKILL.md).

## Follow the evidence across tasks

For a new or revised physical model, derivation or application of a theorem, always [check the literature](literature/README.md#ground-a-derivation). For research code, [test the checks](verification/README.md#test-the-checks) before relying on a passing suite. For independent review, include permitted evidence that could overturn your preferred reading. If it cannot be shared, limit the review claim accordingly.

For a paper, distinguish identifier resolution, matching metadata, support in the primary text and applicability here. A difference in conditions alone is not a refutation. If only the abstract is available, leave support in the full text open. Trace important claims to the citation key, version, section or equation/figure, assumptions and limits. Prefer established observables and cite their definitions and uses. For a new quantity explain the missing distinction, definition, normalization, physical meaning and relationship to known quantities. Do not credit the source of inspiration with proposing it.

Keep sources separate from interpretation in authorized storage. Connect existing indexes, claim records and BibTeX. Recheck the references actually used in the final text, including late additions. Save actual queries, search venues and stopping reasons, not just counts. For work spanning several guides, trace the claim through its definition, implementation, saved output and figure. Recheck only the parts affected by a change.

## Explore and test research questions

Before recommending the next investigation or a paper’s central claim, consult the project’s [research record](context/README.md#research-focus) if available and check for a later explicit decision by the researcher. A broad interest is enough to explore. If no question is settled, offer competing questions and what could distinguish them. If one is agreed, explain how the proposal bears on it. Interest in a side result is not a change of direction. Skip this check for routine edits.

1. **State the decision.** What stays fixed, what changes, what is observed, and how would the answer change the next step? Separate interpretations only if they matter to that decision.
2. **Find a plausible error that would pass.** Trace definitions to actual calls, inputs, outputs and claims. A test and implementation may share an error: normalization can hide lost probability. Use agreed notes for comparison conditions, saved outputs for values, run settings for versions and scope, and decision records for adoption. Join them by run ID or version. An index is a pointer, not evidence. Newer does not mean applicable. Repeated hypotheses are still hypotheses.
3. **Start with a discriminating check, not a ceiling on coverage.** When different attempts miss the same target, identify their shared premise. Look for a saved observation that would differ if it were false. Test it alongside other authorized checks; distinguish a failed run from a negative result and a failed search from impossibility. Reuse earlier controls only where their assumptions, inputs and implementation still apply. Give an independent derivation, known limit, small case or alternative representation. Specify the input, observable and contrasting predictions, not just “compare with theory.” State which errors remain indistinguishable. For optimization, distinguish selection criteria shared across groups from information, operations and constraints matched within each condition. Try the strongest objection on saved data first: can reselecting the best candidate for the new metric among the old leaders close the gap? If feasibility changes, separate rescoring fixed inputs from changing the candidate set.
4. **Investigate mechanisms without assuming them.** Start from a surprising difference in saved results. Pair an observable grounded in the primary literature with a change to one input feature that separates competing predictions. Let optimization suggest diagnostics and diagnostics guide the next input change. A bound under matching information, operations and success conditions is a benchmark, not evidence for a mechanism. For design alone give predictions and open questions, not new runs.
5. **Review coverage and cost.** Say what observation would reverse the conclusion. Compare effects, numerical error and margins to constraints on the same scale. Justify tolerances by use; do not decide boundaries from rounded values. Complete the requested coverage, including counterexamples. Expand within scope while checks test distinct risks or reveal new regimes. Avoid duplicate work; if the budget runs out, identify gaps. Stop an invalid comparison, not unrelated checks.

## Respond

For a broad investigation, lead with what changed, the strongest contrary result and any choice the researcher needs to make. Do not make them reconcile worker reports. Link to the derivation, sources, coverage and unresolved checks in the research note, then to reproducible runs where available. Do not invent saved artifacts or hide conflicting results in an appendix.

For a comparison, match the final claim to the changes the question allowed. Answer from the matching condition first. If it is missing, say what remains unknown. Report any extra retuning separately; when allowed, count it toward system performance, not the isolated effect of one change.

Lead with the conclusion and the evidence location. When useful, give the missed error, distinguishing check and what would be withdrawn. Separate observations from predictions, missing evidence from counterexamples, and execution from goal attainment and accurate reporting. Keep what survives a negative result. Finite tests are not a general proof.
