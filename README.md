# Cylpeng

[日本語](README.ja.md)

Your simulation conserves the norm. Would it still pass if the rotation frequency were off by a factor of two?

Cylpeng is an agent skill for theoretical physics research. Give it the equation, the check you ran and the claim you want to make. It helps you find a mistake that could still pass, choose a measurement that would reveal it, and explain what remains uncertain. In the [two-level example](cylpeng/verification/README.md#what-norm-conservation-misses), one observable catches the frequency error but misses a reversed rotation.

## Where to start

| Ask | What to look for in the answer |
|---|---|
| Can I cite the original paper after a correction? | [Literature](cylpeng/literature/README.md): the exact version, supporting passage and conditions. |
| Can you write a caption from this figure? | [Writing](cylpeng/writing/README.md): what was compared and observed, without an untested explanation. |
| Can we speed up this calculation? | [Coding](cylpeng/coding/README.md): a readable baseline and a comparison on identical inputs. |
| Would the test catch a wrong sign? | [Verification](cylpeng/verification/README.md): an input and observable with contrasting predictions. |
| Where did we leave off last month? | [Context](cylpeng/context/README.md): decisions, proposals and which results still apply. |

## Install and use

[Download the ZIP](https://github.com/IsseiMatsuzoe/Cylpeng/archive/refs/heads/main.zip) or run `git clone https://github.com/IsseiMatsuzoe/Cylpeng.git`. Copy the inner [`cylpeng/`](cylpeng/) directory into your agent's skills directory. Check local changes before replacing an existing installation. The five guides share one [entry point](cylpeng/SKILL.md). Without skill support, provide that file and the relevant guide in the conversation.

In Hermes, try `/cylpeng Draft a caption from this table. Keep the denominator explicit.` Include the table and comparison conditions. The instructions are in English; ask in your preferred language or specify the output language. [Japanese examples](cylpeng/references/ja.md) cover distinctions such as a suggestion versus an instruction.

For a record you can revisit, use the [literature](cylpeng/templates/literature.md), [verification](cylpeng/templates/verification.md) or [handoff](cylpeng/templates/handoff.md) template. `imozuru` and `scientific-writing` are optional, separate skills. The agent still needs permission for external searches and computations. Research decisions remain yours; finite tests are not proofs.

## Optional evidence checker

From the repository root, with Python 3.10+ and the standard library:

```sh
python3 cylpeng/scripts/lit.py --help
python3 cylpeng/scripts/lit.py check evidence.json
```

Supply your own [evidence record](cylpeng/literature/README.md#logging-and-lightweight-checks). The offline check compares hashes and excerpts, not DOI identity or scientific support. The separate `public-doi` command sends a DOI to Crossref; use only identifiers cleared for public lookup.

## Tests

Run `python3 -B -m unittest discover -s tests -v` from the repository root. The [conversation scenarios](tests/scenarios.md) are separate from these offline checks.

## License

[MIT](LICENSE) · 0.7.0-dev
