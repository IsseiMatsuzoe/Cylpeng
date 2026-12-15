# Argument Cards in Text Order

Check whether readers already have the premises needed for a conclusion at the point they read the text from the start. An agent tasked with logic review creates cards from the manuscript and checks them. Do not ask the author to write JSON. This is unnecessary for paragraph formatting checks, progress inquiries, or simple proofreading alone.

## 1 Read While Hiding Later Paragraphs

- Fix the target version/section and intended audience. In text order, put each independently verifiable item on one card. Verify each position and content against the source text. Do not reorder by justification afterward. Mark materials outside the excerpt as "unverified" and do not fill in premises needed by the reader by guessing.
- Separate questions raised up to that point, known definitions/assumptions, observations/citations, and what can be concluded from them. A question that can be read uniquely from a heading or comparison goal may be placed at that position. If no motivation is found, do not invent a question; record the problem at the first point where the reader stumbles.
- For each claim, check "which premises, under what conditions, and how they were used" against the manuscript. For equations, verify the mathematical property or physical assumption supporting each step; for figures, verify the relevant panel, series, and comparison conditions. Assumptions are not observed facts. Think of one example where all premises are true yet the conclusion is false, and write any remaining leap in `gap`. Simply writing “therefore” is not a reason.

## 2 Create Cards

Following the [fictional example](../templates/argument-cards.json), put the target version and scope in `title` and a text-order array in `cards`. Each card has `id` (alphanumeric characters, hyphens, and underscores starting with a letter), `at` (section, sentence, or equation number), `kind`, and `text`.

| kind | Content | Additional fields |
| --- | --- | --- |
| question | A question answered later | Linked from the answer side. There is no need to add interrogative sentences to the main text. |
| preview | Advance notice in an abstract, section opening, etc. | Subsequent claim ID in `target`. Do not use a preview as grounds. |
| definition / assumption | Definition / assumption | Include applicability conditions. |
| evidence | Observations, known facts, or literature grounds | Source and exact location in `source`. Do not count a table with the same data as a figure as independent evidence. |
| claim | Derivation, interpretation, or conclusion | Array of required premise IDs in `needs`, and one step of inference in `why`. For an answer to a question, specify the preceding question's ID in `answers`. Omit for intermediate results. |

- `needs` lists all required premises. Put alternative derivations on separate cards, and do not treat inspiration-only `related` entries as required. Both fields are ID arrays. Leave the field empty if the basis for an inference cannot be found. Record card-to-card links faithful to the source text.
- `gap` is a semantic issue found by the reader, and `repair` is its minimal fix. From the example's pass/fail column alone, one cannot say "B did not increase error." Even when both are within the upper bound, B's error may be larger. A suggested fix is "B met the error tolerance." Return any proposal that changes the meaning of a comparison to the author before adopting it. Do not mask insufficient evidence with "may" or "might."

### Read Relationships Around Claims

1. Without reordering the text-order cards, choose the `claim` that answers the central question via `answers` as the trunk. Trace the trunk's `needs` backward to verify the roots, then reread from the roots to the trunk to verify whether `why` holds. Do not treat abstract previews or research motivation as roots.
2. Read "how it differs from prior work" and "what the reader can choose" as separate leaves. Make only claims actually present in the manuscript into `claim` cards at their actual positions, and put only the premises required for each leaf into `needs`. For example, `answer` in the [fictional example](../templates/argument-cards.json) only goes as far as time reduction within the error tolerance. "The speedup was not obtained under a looser error condition than prior work" requires comparing prior work's error tolerance with the current `limit`. "Between the two methods that meet the same accuracy requirement, only B meets the deadline" requires pass/fail `error`, both runtimes `time`, and the definition of the deadline. The trunk stating merely that B is faster is not enough. Do not add a dependency on the trunk just for appearance when a leaf merely shares roots with the trunk. Separate application ideas not in the manuscript from the review findings.
3. In the HTML, trace in both directions from the trunk's "premises" and "used by" links. If adding a relationship diagram, use the same card IDs and draw it in the direction roots → trunk → leaves, branching shared roots from a single node. Do not drop premises to make it look like a single tree, or duplicate the same measurement as independent evidence. Unlike a text-order check, a relationship diagram alone misses places where a premise appears too late.

## 3 Generate and Trace Again

Requires only the Python 3.10+ standard library. Run the [generator](../scripts/argument_cards.py) from `cylpeng/writing/`. Example:

```sh
python3 scripts/argument_cards.py templates/argument-cards.json example.html
python3 scripts/argument_cards.py templates/argument-cards.json changed.html --changed error
```

In actual work, place the input and new HTML in an authorized private location. Do not put files containing manuscripts into a public skill. The HTML requires no external network access. Exit code 0 means no warnings in the registered structure, 1 means items need review (HTML is still generated), and 2 means an input or runtime error. Existing files are not overwritten.

1. From the top of the HTML, check what is available before each card. Trace premise links backward from the first stumble. Even without warnings, compare against the main text to check for unregistered premises, citation conditions, mismatches between questions and answers, and the strength of previews versus actual conclusions. Append issues to `gap` and regenerate under a different filename. Automated checks cover references and order, not formal proofs in Lean.
2. If the grounds appear later, propose an explanation order or cross-reference; if the grounds are missing altogether, state what is lacking. When a premise changes, use `--changed ID` (repeatable) to extract dependent claims, and also reread the corresponding abstract and figure captions. After verification, remove the change flag and regenerate to check that unrelated parts have not changed.
3. Prioritize returning to the author the first point where the text stops making sense, the missing step, and the minimal fix. Do not paste card warnings or lists of possible objections into the main text; pass them through the [caveat check](llm-review.md#whether-to-keep-caveats).
