# Cylpeng

[日本語](README.ja.md)

“Both designs met the threshold. Can I say we reduced errors without sacrificing throughput?”

Cylpeng is an agent skill for theoretical physicists. Bring a hunch, an equation, a table, a draft, or some code. Cylpeng helps you check claims against papers and numerical results and identify what remains untested.

## Writing: same notes, two captions

We asked for a figure caption for a new lab member. The notes included a guess: “Maybe we dropped the hard cases.” Here are English translations of the Japanese responses.

**Without Cylpeng**

> In this figure, “entry” means all trials, “pass” means trials in which the detector recorded a photon, and “miss” means a passed trial with an incorrect polarization assignment. From A to B, the pass rate fell from 90% to 72% (minimum 70%) and the miss rate from 4% to 2%, possibly because difficult trials were filtered out.

**With Cylpeng**

> The fraction of all trials in which the detector recorded a photon fell from 90% for A to 72% for B (minimum 70%). Among trials with a recorded photon, the fraction with an incorrect polarization assignment fell from 4% for A to 2% for B.

The second caption tells readers what each percentage counts. It leaves out a possible explanation the numbers alone cannot establish.

[Original prompts and outputs, including an English edit with little difference](examples/writing.md) · One run per condition with Gemini 4 Neon Medium, synthetic notes, with or without the writing guides.

## Commands

Start with `/cylpeng` followed by your question. Cylpeng picks the relevant guide. If you installed the Claude Code plugin, replace `/cylpeng` with `/cylpeng:cylpeng` throughout.

| Command | Sample prompt |
|---|---|
| `/cylpeng` | "Does this table support our caption?" |
| [`/cylpeng reframe`](cylpeng/reframe/README.md) | "Could filter bias explain this shift?" |
| [`/cylpeng assess`](cylpeng/assess/README.md) | “Was this improvement already predictable? What can we write now?” |
| [`/cylpeng catchup`](cylpeng/catchup/README.md) | "From these notes, what holds and what is open?" |
| [`/cylpeng reflect`](cylpeng/reflect/README.md) | "How did we miss the unit error in this draft?" |

## Example dialogue (fictional)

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

Where supported and authorized, Cylpeng runs independent checks in parallel and summarizes which results change the conclusion. You decide what to claim.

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

[MIT](LICENSE) · 0.7.0-dev
