# Cylpeng

[日本語](README.ja.md)

Cylpeng helps theoretical physicists use AI agents to check citations, implement and test numerical models, and write papers. When you resume a project, it helps you trace a claim in the draft back to the equation, code and saved result that support it.

## From a table to a claim

Suppose two designs must achieve a throughput of at least 0.60. You want to write that B reduces the error **without sacrificing throughput**.

| Design | Throughput | Error |
|---|---:|---:|
| A | 0.74 | 5% |
| B | 0.61 | 2% |

Give the agent the table and the threshold. Ask which part of the sentence the numbers support. Both designs meet the threshold, but B has lower throughput. A caption that keeps the trade-off visible would read:

> Both designs met the throughput threshold of 0.60. B had a lower error rate than A (2% vs. 5%) and lower throughput (0.61 vs. 0.74).

## Where to start

| Ask | What to look for in the answer |
|---|---|
| Can I cite the original paper after a correction? | [Literature](cylpeng/literature/README.md): the exact version, supporting passage and conditions. |
| Can you write a caption from this figure? | [Writing](cylpeng/writing/README.md): what was compared and observed, without an untested explanation. |
| Can we speed up this calculation? | [Coding](cylpeng/coding/README.md): a readable baseline and a comparison on identical inputs. |
| Would the test catch a wrong sign? | [Verification](cylpeng/verification/README.md): an input and observable with contrasting predictions. |
| We have a puzzle but no thesis yet. | [Explore possible questions](cylpeng/context/README.md#research-focus) without treating an idea as a decision. |
| What could still be wrong if all tests passed? | [Test the checks](cylpeng/verification/README.md#test-the-checks) and [trace the assumptions](cylpeng/literature/README.md#ground-a-derivation). |
| Which check should we run next? | [Research focus](cylpeng/context/README.md#research-focus): compare the proposal with the last agreed question. Use your existing notes or this [short record](cylpeng/templates/RESEARCH.md). |
| Where did we leave off last month? | [Context](cylpeng/context/README.md): decisions, proposals and which results still apply. |
| Maybe the filter just rejects more events. | [`/cylpeng reframe`](cylpeng/reframe/README.md) |
| What changed since our last discussion? | [`/cylpeng catchup`](cylpeng/catchup/README.md) |
| What should we change after this session? | [Reflect](cylpeng/reflect/README.md): distinguish a one-off preference from a repeatable error. |

## Install and use

[Download the ZIP](https://github.com/IsseiMatsuzoe/Cylpeng/archive/refs/heads/main.zip) or run `git clone https://github.com/IsseiMatsuzoe/Cylpeng.git`. Copy the inner [`cylpeng/`](cylpeng/) directory into your agent's skills directory. Check local changes before replacing an existing installation. Install `cylpeng` once. The agent selects the guides it needs for your request. If your agent does not support skills, provide [SKILL.md](cylpeng/SKILL.md) and the relevant guide in the conversation.

In Hermes, paste the table above with `/cylpeng Can I say that B reduces error without sacrificing throughput? Draft a caption.` Ask in your preferred language or specify the language of the draft. [Japanese examples](cylpeng/references/ja.md) cover wording that can change the meaning of a request.

### Claude Code

To use `/cylpeng` in one project, copy the inner `cylpeng/` folder to `.claude/skills/cylpeng/` in that project. For all projects use `~/.claude/skills/cylpeng/` instead. Check `/skills` and try `/cylpeng reframe Could the narrower line just reflect a longer observation?`.

Alternatively, install the plugin from the root of this checkout (no copy needed):

```sh
claude plugin marketplace add ./
claude plugin install cylpeng@cylpeng-research
```

Start a new session and use `/cylpeng:cylpeng catchup What changed since our last comparison?`. `reframe`, `catchup` and `reflect` are arguments to one skill. Choose one installation method. No Hermes setup is required. [Claude Code skills](https://code.claude.com/docs/en/skills) · [Plugins](https://code.claude.com/docs/en/plugins)

## Writing a paper

The [writing guide](cylpeng/writing/README.md) includes the scientific-writing workflow. Ask the agent to read a paragraph with its neighbors, identify which measurement “this improvement” refers to, or check whether the appendix proves a claim announced in the introduction. The [editing examples](cylpeng/writing/references/examples.md) show when to cut a redundant qualification and when removing one would change the result.

Four [local tools](cylpeng/writing/README.md#local-tools) trace references between sentences, compare protected TeX strings, map arguments and list terminology variants. Run them with Python 3.10 or later. Only the terminology tool needs PyYAML. You can review the [paper dictionary](cylpeng/writing/templates/paper-dictionary.md) by hand instead.

For project records, use the [literature](cylpeng/templates/literature.md), [verification](cylpeng/templates/verification.md) or [handoff](cylpeng/templates/handoff.md) template.

## Find and check papers

Ask “Which papers cite this result, and did they keep the same assumptions?” The [bundled literature tools](cylpeng/literature/README.md#search-and-save-evidence) search Crossref, OpenAlex, arXiv and Semantic Scholar, follow citations, save permitted PDF or HTML sources, and export BibTeX and RIS drafts. The agent still needs to read the relevant passage. Search terms and identifiers go to the selected services. Use public inputs only. PDF text extraction needs `pdftotext` or `pdfminer.six`.

Adapted from [MaryCache/imozuru](https://github.com/MaryCache/imozuru), Copyright (c) 2026 MaryCache, [MIT](cylpeng/literature/vendor/imozuru/LICENSE). No separate installation is needed. See [source revision and changes](cylpeng/literature/vendor/imozuru/UPSTREAM.md).

## Optional evidence checker

From the repository root, with Python 3.10+ and the standard library:

```sh
python3 cylpeng/scripts/lit.py --help
python3 cylpeng/scripts/lit.py check evidence.json
```

Supply your own [evidence record](cylpeng/literature/README.md#logging-and-lightweight-checks). The offline check compares hashes and excerpts, not DOI identity or scientific support. The separate `public-doi` command sends a DOI to Crossref; use only identifiers cleared for public lookup.

## Review a session

Try `/cylpeng reflect` after a research task. For example, ask why a unit error reached the draft when the project already had a unit check. The review distinguishes a check that never ran from one that ran and missed the error. Ask for a fictional issue draft if needed. Nothing is posted or saved by Reflect.

For maintainers: [diagnose and repair](development/improve.md), then [compare the change](development/evaluate.md). These guides credit **Poteto’s pstack** and **Matt Pocock’s skills** at the steps they informed. They are not additional commands.

## Tests

Run `python3 -B -m unittest discover -s tests -v` from the repository root. The [conversation scenarios](tests/scenarios.md) are separate from these offline checks.

The terminology tests run when PyYAML is installed. To [report a problem or suggest a feature](https://github.com/IsseiMatsuzoe/Cylpeng/issues), include the revision, a small synthetic example, what you expected and what happened. Keep private drafts and chat logs out of public issues.

## License

[MIT](LICENSE) · 0.7.0-dev
