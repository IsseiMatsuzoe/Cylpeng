# Scientific writing and review

Use this guide for a paper, research note, figure or scientific review. For a one-line status request, give the status. For a README, apply the reader and wording checks to the user's task, not the structure of a physics paper. The guides, templates and four local tools here adapt **scientific-writing 0.6.0** by Issei Matsuzoe and Hermes Agent under the [MIT license](https://github.com/IsseiMatsuzoe/Cylpeng/blob/main/LICENSE). No separate writing skill is needed.

## Choose the check that fits the request

| Task | What to read and return |
|---|---|
| Assess a claim, a proposed comparison or a reviewer's objection | [Research questions](references/research-questions.md): identify the closest precedent, alternatives and evidence that could change the decision. |
| Draft or revise prose | [First-reader review](references/llm-review.md) and [paired examples](references/examples.md): check referents, reasoning and qualifications separately. |
| Review a section, a manuscript or a multistep derivation for logic | [Argument cards](references/argument-cards.md): trace the claims in reading order and render the annotated review. |
| Explain equations or prepare figures and captions | [Equations and figures](references/equations-and-figures.md) and [physics papers](references/physics-prose.md): check transformations, comparisons, panel labels and final size. |
| Check names, symbols or definitions across a draft | [Paper dictionary](templates/paper-dictionary.md): distinguish spelling variants from different quantities. |
| Polish English | [English prose](references/english-polish.md): refine rhythm and emphasis after checking meaning. |
| Evaluate changes to the skill itself | [Evaluation cases](references/evaluation.md): keep these out of routine drafting and out of the test agent's prompt. |

## Match the document to its reader

- **Direct report:** lead with the decision and the condition that changes it. Keep shorthand the reader can resolve from the conversation.
- **Standalone explanation:** name the physical object or operation at first use. Explain why the comparison matters. Omit internal field names unless the reader needs them to do the task.
- **Manuscript:** follow established notation and give the evidence and conditions needed to check the claim. Keep editorial instructions outside the prose.
- **Agent handoff:** preserve exact run IDs, field names, definitions, evidence locations and unresolved decisions. Use the [handoff guide](../context/README.md); do not invent next steps or permissions.

For mixed use, separate the readable explanation from the reproducibility record. Clarifying a label in a report does not authorize renaming code.

## Before writing

Identify the reader, the question, the evidence and the permitted edit. For revisions, confirm the manuscript version and protected notation. Read the preceding and following paragraphs, definitions, equations and figures needed to understand the requested passage. Edit only the requested span. Distinguish venue requirements, notation approved by the author and optional style advice. If the [dictionary](templates/paper-dictionary.yml) and manuscript disagree, identify both locations rather than silently standardizing them.

For a study design, name the output to control, adjustable inputs, available information and operations, constraints and selection objective. Distinguish diagnostic measures from objectives. Ask which explanations a comparison can separate and what a null result would teach. Completion, convergence, feasibility and physical validity are different claims. Equal lower bounds do not imply equal achieved values.

For a paper outline, connect observations, controls and assumptions to one central claim. Support novelty with the closest prior result and practical implications with the reader's operating conditions. If either is missing, keep the supported central claim. Separate what is needed to publish the current result from a further test that would extend it. Give stopping conditions even for a negative result. Timing a preprint and judging journal fit are distinct decisions. For mock reviews match the version and article type. When independent opinions are requested, record your assessment before seeing others; use only authorized channels, disclose prior exposure and check favorable advice as carefully as objections.

## Draft around the comparison

For a short overview, give the physical question, the system and metric, what was fixed or changed relative to a tuned control, then the observed difference and its meaning. Write in the order the reader needs the information, not the order the project was developed. For notes, record reasons and open questions too.

- Give each paragraph one job. If two explanations fit the last observation, say what the next comparison can distinguish. A transition word alone cannot supply that reason. Define how controls were chosen once; then refer to them by name.
- Establish the target quantity before the equation. Explain a cancellation, approximation or domain restriction at the step where it matters. Skip routine substitutions. Preserve component indices and operator and time ordering.
- Map each result figure to a question, saved values and controls. Check captions against the actual plots before polishing the prose. Keep the figure and caption together, including in a Japanese draft. Compare bilingual captions panel by panel after translation and typesetting. Distinguish proposed captions from approved text.
- Read each figure without the main text. Identify the denominator, candidate set, fixed and adjustable parameters and direction of the difference. Distinguish an allowed operation from one actually performed. Do not infer a trend from a schematic. Label mock data in the figure and remove numerical ticks from placeholders. Check that series remain identifiable without color at publication width.

## Review in separate passes

1. **What do the words refer to?** Check short names, implied objects and pronouns against the nearest explicit definition and competing meanings. Use the shortest specific name the evidence supports. Leave clear text alone.
2. **What can a first-time reader infer?** Read forward without borrowing facts from later paragraphs. Locate each supporting equation, panel or primary citation. Track unresolved promises. For a full logic review use the [card template](templates/argument-cards.json) and the card tool, not for a spelling check.
3. **Which qualifications change the answer?** Remove each closing disclaimer provisionally. Restore it only if a specific misreading would result. Preserve uncertainty about causes, negative results and exceptions. Do not copy editorial notes into the draft.
4. **What changed?** Reconcile numbers, units, formulas, definitions, indices, order, denominators, attribution, citations and strength against the sources. Recheck affected passages only when evidence changes. Check for one name used in two ways and two names for one thing, including labels, abstract and appendices when in scope.
5. **Does it read smoothly?** Only when English editing is requested, polish sentences that force rereading. Reverse edits that change meaning. Reread the revised passage with its neighbors.

For a clean draft, return reader-facing prose with unresolved author decisions separate. For a review, pair each location with a possible misreading or missing premise and the smallest repair. Identify what an excerpt lets you assess. Use readable prose in chat unless raw TeX is requested. A proposal is not permission to change approved text or submit a manuscript.

## Example: a claim and its caption

Suppose you want to write, "B is optimal, and interference improved the success rate." Assume the only material is a table of candidates compared in the same detection window, and what was examined is the success rate upon detection.

- **Caption**: "Among the candidates compared in the same detection window, B had the highest success rate upon detection." Retain the scope and denominator. Do not add mechanisms not shown in the figure.
- **Discussion**: When asked about the mechanism, put hypotheses and observations in separate sentences. Do not identify a cause without a [control](../verification/README.md#indicators-and-controls-for-distinguishing-physical-mechanisms) whose predictions diverge between competing explanations.
- **Manuscript check**: If the table contains only a subset of candidates, narrow it to "among the candidates shown in the table." If the comparison conditions cannot be read from the material, do not write that the conditions were the same.

Explain which claims you qualified and why. If only an English draft was requested, do not mix explanations into the body text.

## Local tools

Run these from `cylpeng/writing/` with Python 3.10 or later. Only `term_audit.py` requires PyYAML. Use new paths for HTML reports. The templates are synthetic; keep real manuscripts and generated reports private.

| Tool | Input and output |
|---|---|
| [reference_distance.py](scripts/reference_distance.py) | One sentence per line; locate possible vague references or measure a reader-specified pair. |
| [check_protected.py](scripts/check_protected.py) | Two TeX excerpts and unique literals; compare presence and order, not meaning. |
| [argument_cards.py](scripts/argument_cards.py) | A JSON argument map; render dependencies and review flags in local HTML. |
| [term_audit.py](scripts/term_audit.py) | A YAML dictionary and draft files; list matching terms in HTML for review, without replacing them. |

```sh
python3 scripts/argument_cards.py templates/argument-cards.json example.html
```
