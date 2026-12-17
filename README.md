# Cylpeng

[日本語](README.ja.md)

**Literature review, numerical calculations, and manuscript preparation**

Cylpeng is an agent skill for theoretical physicists. Use it to implement a model from a paper, check the calculation independently, or turn the results into a manuscript.

[Installation](#install) · [Example dialogue](#example-dialogue) · [Sol 6.2 comparisons](examples/sol.md)

## Choose a command

Start with `/cylpeng`, supply the relevant material, and describe the task. For the Claude Code plugin, replace `/cylpeng` with `/cylpeng:cylpeng` in each example.

### Literature, implementation, and verification

| Starting point | Example request | What you get |
|---|---|---|
| A published equation might apply to your model | `/cylpeng` Compare Eq. (3) in this paper with my derivation. | Source passages and differences in assumptions and notation |
| A model without code | `/cylpeng` Implement this Hamiltonian and check it on a small system. | Code you can trace back to the equations and a numerical check |
| Two implementations might share a bug | `/cylpeng` Design a test that fails if the group weights are wrong. | Test inputs, the expected value, and the value the bug produces |
| A narrower linewidth has several possible explanations | [`/cylpeng reframe`](cylpeng/reframe/README.md) Could the longer observation time explain it? | Competing explanations and a comparison that distinguishes them |
| An improvement seems obvious | [`/cylpeng assess`](cylpeng/assess/README.md) Compare this theorem with our numerical result. | What the theorem guarantees, what the calculation adds, and what to check against prior work |

Where supported and authorized, Cylpeng runs independent checks in parallel and summarizes which results change the conclusion.

### Manuscript preparation

| Starting point | Example request | What you get |
|---|---|---|
| Unsorted notes | `/cylpeng outline` Plan the Results section only. | One sentence per paragraph, no draft |
| A revised outline and figures | `/cylpeng draft` Write the Results in this order. | Prose following your outline |
| Figures and calculation settings, no outline | `/cylpeng write` Write the Results from these materials. | A draft after planning and revising the argument in one request |
| A draft that may skip a step | `/cylpeng review` Where does Section 3 lose the reader? | Specific gaps and why they matter, without a rewrite |
| A paper ready for language editing | `/cylpeng polish` Improve the English without changing the claims. | Edited prose preserving the numbers and claims |

### Resuming and reviewing a project

| Starting point | Example request | What you get |
|---|---|---|
| Returning after a break | [`/cylpeng catchup`](cylpeng/catchup/README.md) Summarize these meeting notes and run logs. | Documented decisions, completed work, and the next decision |
| A recurring oversight | [`/cylpeng reflect`](cylpeng/reflect/README.md) How did we miss the unit mismatch in this exchange? | Where the check failed and how to catch it next time |

## Outline the argument before drafting

Decide what to emphasize before editing a full manuscript. `/cylpeng outline` gives one sentence per section for a paper, or one per paragraph for a section. For example, supply these [fictional results](tests/writing/paper.md#results) and ask:

> `/cylpeng outline` How does pulse shaping affect fidelity? Plan two Results paragraphs and include the acceptance probabilities.

**Example outline**

1. Shaping B raises conditional fidelity over reference A on resonance and under detuning at fixed readout.
2. Under detuning, B keeps acceptance above the 25% floor.

To change the emphasis before drafting, include the change in your drafting request:

> `/cylpeng draft` Show that the detuning penalty was the same for both pulses. Then report how close acceptance came to the threshold. Write both paragraphs in English.

**Example draft**

> With the readout fixed, switching from reference pulse A to shaped pulse B raised conditional fidelity from 0.96 to 0.98 on resonance and from 0.92 to 0.94 under detuning. Detuning thus reduced fidelity by 0.04 for both pulses.
>
> Under detuning, the acceptance probability fell from 31% for A to 26% for B, leaving just one percentage point above the 25% floor.

`/cylpeng write` can plan, revise, and draft in one request.

## Same question, with and without Cylpeng

**Verification: “Both implementations agree and the trace is one. Can we ship it?”**

The code averages normalized group states with equal weights. We want fidelity per accepted trial. All tests so far used equal group sizes. Translated from Japanese:

**Without**

> No. Use one accepted trial in the target state in one group and nine in an orthogonal state in the other. Check against the simple average of individual accepted trials’ fidelities. Equal group weighting will fail this test.

**With**

> No. Use one accepted trial orthogonal to the target and three in the target pure state. Check that the fidelity per accepted trial is 3/4. Equal group weighting gives 1/2, exposing the bug even though the trace is one.

Both tests work. The second answer gives the expected value and the signature of the bug.

[All ten Sol 6.2 Medium examples](examples/sol.md) · [English captions](examples/sol.md#writing) · [Assessing a result](examples/sol.md#assess) · [Gemini writing examples](examples/writing.md)

One sample per condition on synthetic tasks. In the caption example, the unguided answer made the physics clearer.

## Example dialogue

<details>
<summary>Example dialogue (fictional)</summary>

Throughput threshold: `0.60`.

| Design | Throughput | Error |
|---|---:|---:|
| A | 0.74 | 5% |
| B | 0.61 | 2% |

> **You:** `/cylpeng reframe` Can I say B lowers error without sacrificing throughput, or is it just dropping hard events?
>
> **Cylpeng:** Both designs met the threshold, but B’s throughput was lower than A’s (0.61 vs. 0.74). The table doesn’t explain why B had fewer errors per event. Check whether the designs received the same inputs and which events each discarded.

You leave a note to check the inputs and exclusions later. For now, you write:

> Both designs met the 0.60 throughput threshold, with B achieving a lower error rate than A (2% vs. 5%) at lower throughput (0.61 vs. 0.74).

Later, supplying your draft and saved note:

> **You:** `/cylpeng catchup` What did we write last time, and what do we still need to check?
>
> **Cylpeng:** The draft reports that B had both a lower error rate and lower throughput. Before explaining the difference in error rates, we still need to compare inputs and exclusions.

</details>

## Install

[Download the ZIP](https://github.com/IsseiMatsuzoe/Cylpeng/archive/refs/heads/main.zip) or run `git clone https://github.com/IsseiMatsuzoe/Cylpeng.git`. Check local edits before overwriting; without skill support, supply [SKILL.md](cylpeng/SKILL.md) and the needed guide.

Choose **one**:

- **Hermes:** Copy [`cylpeng/`](cylpeng/) to `skills/cylpeng/` in your active Hermes profile and run `/cylpeng` ([Japanese examples](cylpeng/references/ja.md) cover wording pitfalls).
- **Claude Code direct:** Copy [`cylpeng/`](cylpeng/) to `.claude/skills/cylpeng/` (project) or `~/.claude/skills/cylpeng/` (global), check `/skills`, run `/cylpeng`.
- **Claude Code plugin (no copy):** From the repository root, install, start a new session, and run `/cylpeng:cylpeng`:
  ```sh
  claude plugin marketplace add ./
  claude plugin install cylpeng@cylpeng-research
  ```

Plugin example: `/cylpeng:cylpeng catchup What changed since last time?`

[Claude Code skills](https://code.claude.com/docs/en/skills) · [Plugins](https://code.claude.com/docs/en/plugins)

## Guides and templates

| Task | Guide |
|---|---|
| Citations & derivations | [Literature](cylpeng/literature/README.md) · [trace the assumptions](cylpeng/literature/README.md#ground-a-derivation) |
| [Outline](cylpeng/writing/outline.md) | `/cylpeng outline` Plan the paper in one sentence per section. Stop before drafting. |
| Expand or write | `/cylpeng draft` Expand the revised plan. `/cylpeng write` Plan, revise and write the section in one request. |
| [Physics papers](cylpeng/writing/references/paper.md) | `/cylpeng` Turn these figures into a Results section. Explain why the second comparison matters. |
| Drafts & captions | [Writing](cylpeng/writing/README.md) · [editing examples](cylpeng/writing/references/examples.md) |
| Speedups & code | [Coding](cylpeng/coding/README.md) (baseline first, identical inputs) |
| Numerical checks | [Verification](cylpeng/verification/README.md) · [what norm conservation misses](cylpeng/verification/README.md#what-norm-conservation-misses) · [test the checks](cylpeng/verification/README.md#test-the-checks) |
| Scope & open questions | [Context](cylpeng/context/README.md) · [research focus](cylpeng/context/README.md#research-focus) |

Templates: [literature](cylpeng/templates/literature.md) · [verification](cylpeng/templates/verification.md) · [handoff](cylpeng/templates/handoff.md) · [RESEARCH.md](cylpeng/templates/RESEARCH.md)

<details>
<summary>Optional tools, maintainers, and tests</summary>

### Writing and literature tools

- **Writing scripts:** Four [local tools](cylpeng/writing/README.md#local-tools) trace references between sentences, compare protected TeX strings, map arguments, and list terminology variants. They run with Python 3.10 or later; only the terminology tool needs PyYAML, and you can review the [paper dictionary](cylpeng/writing/templates/paper-dictionary.md) by hand instead.
- **Literature search:** The [bundled literature tools](cylpeng/literature/README.md#search-and-save-evidence) search Crossref, OpenAlex, arXiv, and Semantic Scholar, follow citations, save permitted PDF or HTML sources, and export BibTeX and RIS drafts. The agent still needs to read the relevant passage. Search terms and identifiers go to the selected services, so **use public inputs only**. PDF text extraction requires `pdftotext` or `pdfminer.six`.
  - Adapted from [MaryCache/imozuru](https://github.com/MaryCache/imozuru), Copyright (c) 2026 MaryCache, [MIT](cylpeng/literature/vendor/imozuru/LICENSE). No separate installation is needed. See [source revision and changes](cylpeng/literature/vendor/imozuru/UPSTREAM.md).
- **Offline evidence checker:** From the repository root, with Python 3.10+ and the standard library:
  ```sh
  python3 cylpeng/scripts/lit.py --help
  python3 cylpeng/scripts/lit.py check evidence.json
  ```
  Supply your own [evidence record](cylpeng/literature/README.md#logging-and-lightweight-checks). The offline `check` compares hashes and excerpts, not DOI identity or scientific support. The separate `public-doi` command sends a DOI to Crossref; use only identifiers cleared for public lookup.

### Session review and maintainer guides

Run `/cylpeng reflect` after a research task—for example, to determine whether a unit check never ran or ran and missed an error that reached the draft, and ask for a synthetic issue draft if needed. Nothing is posted or saved automatically by Reflect.

For maintainers: [diagnose and repair](development/improve.md), then [compare the change](development/evaluate.md). These guides credit **Poteto’s pstack** and **Matt Pocock’s skills** at the steps they informed. They are not additional commands.

### Tests and issue reports

Run the automated checks from the repository root:

```sh
python3 -B -m unittest discover -s tests -v
```

Terminology tests run when PyYAML is installed. The [conversation scenarios](tests/scenarios.md) are separate from these offline checks.

To [report a problem or suggest a feature](https://github.com/IsseiMatsuzoe/Cylpeng/issues), include the revision, a small synthetic example, what you expected, and what happened. Keep private drafts and chat logs out of public issues.

</details>

## Acknowledgments

Thanks to the authors of imozuru and the researchers and developers who shared their writing and verification practices. [Selected references and credits](ACKNOWLEDGMENTS.md) explain what we adapted, which guides informed the design, and which physics papers we read for structure.

[MIT](LICENSE) · 0.7.0-dev