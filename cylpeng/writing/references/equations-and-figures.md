# From Equations to Result Sentences and Figure Captions

The main text and figure captions may both mention the same result. Equations show relationships and basis, captions show what was compared and what was observed, and the main text shows how that comparison answers the question. The English examples below are fictional. Always prioritize the venue and manuscript style guidelines.

## 1 Making Equations Part of English Prose

- Before a key equation, state what you are solving for and what it follows from. Define symbols around their first appearance. Do not mechanically insert a colon between a verb introducing an equation and its object. Treat displayed equations as part of the English sentence, adding a comma if the sentence continues or a period if it ends.
- At any step a reader could mistake for a different operation, state the mathematical property or physical assumption used. For example, “The cross term integrates to zero because it is odd in frequency and the integration interval is symmetric about zero.” is an exact cancellation, not an approximation that drops a small term. When making an approximation, specify which term is neglected and under what condition. Do not conflate definitions, equalities, approximations, and numerical agreement.
- Place short conditions inline, and display equations that are central to the argument or referenced later. In a two-column layout, break long equations at equal signs or term boundaries before shrinking the font. With `amsmath`, match the existing style: use `aligned` inside `equation` to share a single number, or `align` when referencing individual lines. Never let line breaks alter the scope of parentheses, minus signs, indices, or the order of products.
- After an equation, highlight the consequence needed next. Do not add a sentence that merely reads the right-hand side aloud or narrates trivial substitutions step by step.

### Example Comparing Decay of Two Ensembles with Different Initial Populations

```tex
Let $N_i(t)$ denote the mean number of excited atoms in ensemble
$i=A,B$ at time $t$. To compare the two ensembles independently of
their initial populations, we divide each solution of
$\dot N_i=-\Gamma N_i$ by its own initial value:
\begin{equation}
  \frac{N_i(t)}{N_i(0)} = \exp(-\Gamma t),
  \label{eq:decay}
\end{equation}
where $\Gamma>0$ is the common decay rate and $N_i(0)>0$.
```

Here the clause before the colon is complete, and the sentence continues through `where` after the equation. Writing simply “We normalize the populations.” leaves unspecified whether each ensemble is divided by its own initial value or by a shared reference value. There is no need to repeat the same definition in a paragraph where the denominator is already explicit.

## 2 Referring to Equations and Figures in the Main Text

- Do not just pass an equation number; use a verb to show how the equation is used. For example, `Setting the left-hand side of Eq.~\eqref{eq:decay} to $1/2$ gives the same half-life, $\ln 2/\Gamma$, for both ensembles.` makes clear that this is a consequence of the model rather than a numerical readout.
- Place figure references at the exact point in the sentence that states the result: cite the figure number for overall structure, and the specific panel to support a particular trend. Do not rely on positional phrases such as "the figure above" or "the figure on the right" that break under floating placement, or on a single lumped reference after several claims.
- `Figure ... shows` is not forbidden. You may make the figure the subject when introducing its purpose. When stating results, state what differs and how, so the reader does not have to hunt for the difference after reading “Figure 1 shows the results.”

Example main text (initial conditions as stated in the caption):

```tex
At each time shown, the mean number of excited atoms in ensemble B
is twice that in ensemble A [Fig.~\ref{fig:decay}(a)].
Dividing each population by its own initial value makes the two
curves coincide [Fig.~\ref{fig:decay}(b)], as predicted by
Eq.~\eqref{eq:decay}.
```

In this example, equal decay rates are a model assumption, so do not present them as an independent measurement from the figure. When real data establish agreement only to finite precision, choose verbs and precision that match the evidence.

### Keeping Reference Notation Consistent

- In APS style, number figures in order of first mention in the main text, using `Figure~\ref{fig:decay}` at the start of a sentence and `Fig.~\ref{fig:decay}(b)` within a sentence. Follow the target journal's rules for other venues. In LaTeX, never hardcode numbers, and place the figure's `\label` immediately after `\caption`.
- Example equation references are `Equation~\eqref{eq:decay}` and `Eq.~\eqref{eq:decay}`. `\eqref` from `amsmath` already includes parentheses, and `~` prevents line breaks. If the manuscript uses macros that automatically supply the type name or panel letter, use them and do not duplicate names or parentheses. Do not add packages solely for reference formatting.

## 3 Making Figures Readable from Their Captions

In a results figure, state the central observation in about one sentence so readers do not have to search for the difference themselves. Do not add a concluding sentence if the title or panel descriptions already convey it. Only the main result and the conditions needed for the comparison should be repeated. The main text builds on that result to explain the reason, physical meaning, relation to other figures, or next question, as supported by the evidence. Do not duplicate all numbers or full discussion in both places. For a schematic of an apparatus, explaining the setup and operation is sufficient.

Match the subject of the comparison to what was actually compared. Distinguish before-and-after operations on the same input from results obtained by reselecting inputs under each condition. When a selection threshold and the achieved value of the chosen candidate used as the lower bound for subsequent tuning are different, that distinction cannot be read from the plot alone. Never invent conditions or mechanisms absent from the source material.

Identify what the figure shows at the outset, and state shared conditions only once. For multi-panel figures, describe what differs in each panel in the order of the panel labels. Do not repeat mappings already shown clearly on the axes or in the legend. Below is an example for a figure without an internal line-style legend.

```tex
\caption{Exponential decay of two atomic ensembles with the same
rate $\Gamma$ and initial populations $N_B(0)=2N_A(0)$.
Solid and dashed lines represent ensembles A and B, respectively.
(a) Mean number of excited atoms $N_i(t)$ versus time $t$.
(b) Fraction $N_i(t)/N_i(0)$ remaining in each ensemble.
In (a), B has twice as many excited atoms on average as A at each
plotted time. In (b), the normalized curves overlap.}
\label{fig:decay}
```

- Explain visual features that could be misread by sight alone, such as overlapping curves that look like one line, reference lines, and shaded regions. Verify from the source data whether points are measurements and lines are fits, or whether both are calculations. For error bars or bands, state what spread or interval they represent, along with sample size or confidence level if needed; never assume standard deviation or a confidence interval without a source.
- When the plotted quantity differs from the selection criterion, make the plotted quantity the subject of the caption and state the selection criterion separately. For horizontal bars or points, the compared quantity lies on the horizontal axis. For example, if selection minimizes loss plus a penalty while the vertical axis plots loss alone, write `Loss $L$ for the parameters obtained by minimizing $L+\lambda R$ at each $\lambda$.` rather than `Optimized objective.`
- Make the normalization, units, and any scale differences across panels readable from the figure and caption. Move tuning history and long mechanistic explanations to the main text. Do not assert an unconfirmed cause in the caption.

### Finalizing Captions for Constrained Comparisons First

1. From saved records, write a single-line summary for each panel covering the contrast, selection criterion, initial value, constraints during tuning, and plotted quantity. If a separate figure tracks only highlighted candidates from a scatter plot, map each marker to the saved candidate and its curve in the other figure. Because "each point" includes every candidate in the background, name the initial value and the selected markers explicitly.
2. When there is a two-stage lower bound, explain the reference line and the selected point separately; readers cannot tell the two bounds apart from a line and a nearby point. Example: `The dashed line marks the minimum acceptance probability for pulse selection. Among the sampled pulses meeting this threshold, we selected the one with the highest fidelity. We used that pulse as the initial drive and its acceptance probability as the lower bound for the shaped pulse.` Verify separately whether a constraint was imposed, whether the adopted solution satisfied it, and whether every intermediate iteration satisfied it. Check the adopted solution's achieved value using unrounded numbers, and place numerical precision details in Methods or a table.
3. Even under the same series name, distinguish pairs that re-evaluate the same input from pairs that reselect the input per condition. For example, `For the same input pulse in each row, open and filled symbols show the fidelity before and after correction, respectively.` and `We selected and optimized the pulses independently in each panel.` describe different comparisons. Also distinguish the physical system being manipulated from the information used to choose the setting. Example: `After detection, we rotate the spin of the second ion. We choose one rotation per pulse pair and use it for all detection times and detector pairs.` It is not the detection record that is rotated.
4. Read series labels as constraints and curves as the resulting waveforms. Under a convention where the sign of a real drive amplitude encodes phase, write for example `The real drive amplitude is nonnegative in (a) but can take either sign in (b). A sign change shifts the drive phase by $\pi$.` Verify separately which series and times actually become negative using the [nodes and interpolation rule of the saved waveform](physics-prose.md#before-reporting-drive-waveform-implementability-as-a-result). If you only observed a negative value, write `is negative at` rather than `changes sign at`.

## 4 Two Final Reading Passes

1. Hide the main text and use only each figure and its caption to answer whichever of the following apply: "what was varied, what it was compared against, what it was divided by, and what difference or agreement appeared." If answering requires unsupported guesswork, add back only the missing information. In review, pair each figure with its concrete misreading risk and minimal fix, separating optional phrasing tweaks and points better handled in the main text or Methods. Leave figures that need no changes as they are.
2. Read the main text and jump back to the referenced panel, series, or equation for every claim. Check captions against the actual figures to confirm that reordering did not swap `(a)` and `(b)`; matching reference keys alone will not catch this. When typeset output is available, also check for unresolved references, duplicate numbers, and overflowing equations.

### Delivering Bilingual Captions Together with Typesetting Files

1. For each figure, bundle the source image, panel/series/numerical provenance, and both the Japanese and English caption text together. First read "comparison target / selection scope / same input vs. reselection / denominator / direction of the difference" independently from each language and cross-check against the source data. Differences such as `at least` versus `equal to`, or values swapped between panels, cannot be caught by matching a flat list of numbers.
2. Generate both the display version and the typesetting version from the same bundle. In TeX, preserve existing reference keys and inspect every `\caption`–`\label` pairing, duplicate, and target. Check references outside the excerpt against the full manuscript. Normalize only format-driven differences such as whitespace or `\%` versus `%`, then diff the English text figure by figure. Keep pre-typesetting string verification separate from PDF inspection.
3. For self-contained HTML, parse the full saved document with `html.parser.HTMLParser`, decode each embedded image, and verify it against the source image. Also verify figure order, captions in each language, and anchor uniqueness and targets. Search for unconverted math notation only in the visible caption prose shown to readers, since scanning the entire page triggers false positives on CSS braces and raw math source. If you instruct readers to use a language toggle, switch languages and verify that the matching caption appears for the same figure. Distinguish side-by-side display from toggling.

## Sources and Scope

- The Paper section of [MIT Communication Lab, Figure Design](https://mitcommlab.mit.edu/broad/commkit/figure-design/) recommends stating the main takeaway in the title and separating the rest from interpretation. [Rougier et al., Rule 4](https://doi.org/10.1371/journal.pcbi.1003833) notes that captions may also highlight key points. Stating the main result in about one sentence is an editorial policy of this skill, not a requirement of every journal.

- Mathematics and Figures in [APS Style Basics](https://journals.aps.org/authors/style-basics): equation punctuation, numbering figures in order of first mention, single captions, and explaining panels and curves. Figure and table numbering, Equation numbering, and Figures → Captions in [APS Journals Style Guide for Authors](https://res.cloudinary.com/apsphysics/image/upload/APS_Journals_Style_Guide_Authors022326_rwlapn.pdf): position-dependent figure abbreviations, parentheses on panel letters, displayed equations, and captions readable without returning to the text. Both reflect APS style.
- [Nicole Yunger Halpern, Organization](https://quantumfrontiers.com/2026/08/26/nicoles-guide-to-writing-and-editing/): state an equation's meaning and origin before displaying it. [Dmitry Budker, §II](https://arxiv.org/html/physics/0608246v3): main versus intermediate equations and defining symbols. Both are researcher advice.
- The English examples, division of roles between main text and captions, LaTeX implementation examples, and verification procedures are editorial recommendations of this skill. For figure dimensions and typography, see [published dimensions and typography](physics-prose.md#published-dimensions-and-typefaces).
