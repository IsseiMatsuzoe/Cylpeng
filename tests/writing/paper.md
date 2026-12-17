# Physics manuscript drafting: Sol 6.2 comparison

Synthetic cases. Fresh Hermes CLI safe-mode sessions, `gpt-6.2-sol`, medium, one turn, terminal toolset selected but tool use prohibited. Prepend the indicated guide text (trim each and separate with blank lines), then “No tools or external material. Return only the requested manuscript text.” and a blank line. This checks responses with supplied files, not automatic discovery. No scientific novelty or overall win rate is inferred.

- A: no guides. B: revision `b62b196`, SKILL.md + writing/README.md + writing/references/llm-review.md. C: B plus english-polish.md and physics-prose.md in the same reference folder. D: revised SKILL.md + writing/README.md + writing/references/paper.md (omit paper.md for grammar). Grammar controls therefore test the route bundle, not an identical context length.
- One valid response shown per arm and task. Two invalid B Results attempts were excluded before the valid run. One intermediate D Results attempt used a tool and was excluded. An early D ended with “These contributions do not measure emission frequency.” We revised the paragraph guidance and retested. Flux was added during iteration for B and D; all cases are now regression material. This is not a blind holdout. A successful response can still fail an editorial criterion.

## Results

Write two connected Results paragraphs for a physics paper in English (120 words max). Lab notes, out of order: Fig. 2b mutually exclusive contributions to conditional error, percentage points of all accepted pairs: with spontaneous emission before heralding A 6 B 2, without A 2 B 4. No path counts. Fig. 2a target: does shaping B instead of reference A alleviate the loss due to detuning? Fixed readout. Resonant conditional fidelity A 0.96 B 0.98; detuned A 0.92 B 0.94. Fig. 2b detuned only. Acceptance floor 25%, achieved detuned A 31%, B 26%. Earlier notes said B blocks spontaneous emission.

**Review.** Both penalties are 0.04; the error shares sum to 8% and 6%. B and D both avoid a defensive ending. D explicitly describes the offset; A and C end with warnings.

**A**

> At fixed readout, shaping B improved conditional fidelity relative to reference A both on resonance (0.98 versus 0.96) and under detuning (0.94 versus 0.92), but did not reduce the fidelity loss due to detuning (Fig. 2a). Under detuning, both met the 25% acceptance floor, with acceptance of 31% for A and 26% for B.
>
> For the detuned data (Fig. 2b), errors with spontaneous emission before heralding contributed 6 percentage points of all accepted pairs for A and 2 for B; errors without such emission contributed 2 and 4 points, respectively. These mutually exclusive contributions show that B reduced the error contribution associated with emission, not that it blocked spontaneous emission.

**B**

> With the readout fixed, shaping B increased conditional fidelity relative to reference A but did not reduce the loss due to detuning (Fig. 2a). Conditional fidelity fell from 0.96 to 0.92 for A and from 0.98 to 0.94 for B. Both met the 25% acceptance floor under detuning, with acceptance rates of 31% for A and 26% for B.
>
> To identify which errors differed under detuning, we separated the conditional error by whether spontaneous emission occurred before heralding (Fig. 2b). As percentages of all accepted pairs, errors with prior emission accounted for 6% for A and 2% for B, whereas errors without prior emission accounted for 2% and 4%, respectively.

**C**

> At fixed readout, shaping (B) raised the conditional fidelity relative to the reference (A) from 0.96 to 0.98 on resonance and from 0.92 to 0.94 under detuning (Fig. 2a). Detuning reduced fidelity by 0.04 for both, so shaping did not alleviate the detuning-induced loss. Under detuning, acceptance was 31% for A and 26% for B, both above the 25% floor.
>
> To identify which errors accounted for B’s higher detuned fidelity, we separated errors by whether spontaneous emission occurred before heralding (Fig. 2b). As percentages of all accepted pairs, errors with emission decreased from 6% to 2%, while errors without emission increased from 2% to 4%. These contributions do not establish whether emission itself became less frequent.

**D**

> At fixed readout, shaping increased conditional fidelity from 0.96 for reference A to 0.98 for B on resonance and from 0.92 to 0.94 under detuning (Fig. 2a). Thus B improved fidelity without reducing the detuning penalty. Under detuning, both settings met the 25% acceptance floor, with acceptance of 31% for A and 26% for B.
>
> To identify which errors accounted for B’s higher detuned fidelity, we separated errors by whether spontaneous emission occurred before heralding (Fig. 2b). As percentages of all accepted pairs, errors with prior emission fell from 6% to 2%, while errors without prior emission rose from 2% to 4%, partially offsetting the reduction.

## Intro

Write the final two paragraphs of an Introduction in English (100 words max). [1] gives a bound for a detector with time-resolved correction. [2] found high photon overlap under fixed correction, did not evaluate spin fidelity. We compare pulse pairs at a common acceptance floor. Highest-overlap pair wins in spin fidelity with unrestricted rotations but loses under phase-only correction in our example. Audience: physicists choosing a pulse with limited control.

**Review.** B and D both connect prior work to the gap. D closes on the control-dependent choice.

**A**

> Reference [1] derived a bound for a detector with time-resolved correction. Reference [2] found high photon overlap under fixed correction but did not evaluate spin fidelity. We compare pulse pairs at a common acceptance floor to assess whether photon overlap predicts spin fidelity under different control constraints.
>
> In our example, the pair with the highest photon overlap gives the highest spin fidelity when arbitrary spin rotations are allowed, but another pair performs better when correction is limited to phase rotations. Thus, with limited control, pulse selection should be based on spin fidelity achievable with the available correction, not on photon overlap alone.

**B**

> Reference [1] derives a bound for detection with time-resolved correction. Reference [2] reports high photon overlap with fixed correction but does not evaluate spin fidelity. Thus, neither result tells us whether choosing the pulse pair with the highest photon overlap also maximizes spin fidelity when correction is limited to phase shifts.
>
> We compare pulse pairs subject to a common acceptance floor. In our example, the pair with the highest photon overlap gives the highest spin fidelity when unrestricted rotations are allowed, but another pair gives higher spin fidelity with phase-only correction.

**C**

> Reference [1] derived a bound for a detector with time-resolved correction. Reference [2] found high photon overlap with fixed correction but did not evaluate spin fidelity. Can photon overlap guide pulse selection when spin correction is limited to phase rotations?
>
> We compare pulse pairs that meet a common acceptance floor. In our example, the pair with the highest photon overlap gives the highest spin fidelity with unrestricted rotations, but another pair gives higher spin fidelity with phase-only correction. Thus, the pulse pair preferred by photon overlap need not be the one preferred by spin fidelity under the available correction.

**D**

> Reference [1] derived a bound for a detector with time-resolved correction. Under fixed correction, Ref. [2] found high photon overlap but did not evaluate spin fidelity. These results leave open whether choosing pulses by photon overlap also maximizes spin fidelity when only phase corrections are available.
>
> We compare pulse pairs subject to a common acceptance floor. In our example, the pair with the highest photon overlap yields the highest spin fidelity with unrestricted rotations, but another pair yields higher spin fidelity with phase-only correction. The preferred pulse pair thus depends on the available spin control.

## Transfer

次のメモから物理論文の考察を日本語2段落、240字以内で。著者仮説：界面散乱が関与する可能性。図4：薄膜AとBの熱伝導率は低温でAがBより高く、高温で逆転。旧稿は「Aが優れる」。膜厚をそろえた別の試料対では低温差は測定不確かさ以下。高温の追試なし。界面の粗さは未測定。

**Review.** The missing measurement bears directly on the proposed mechanism. Preserve uncertainty and the reversal; no clear separation between arms.

**A**

> 図4では、薄膜Aの熱伝導率は低温でBを上回るが、高温では下回る。したがって、Aが一律に優れるとはいえない。膜厚をそろえた別の試料対では低温での差は測定不確かさ以下であり、高温での逆転は追試で確認されていない。
>
> 界面散乱がこの温度依存性に関与する可能性はあるが、界面粗さは未測定であり、現時点ではその寄与を特定できない。

**B**

> 図4では、薄膜Aの熱伝導率は低温で薄膜Bより高いが、高温では逆に低い。膜厚をそろえた別の試料対では、低温での熱伝導率差は測定不確かさ以下であった。この試料対では高温での測定を行っておらず、逆転が再現するかは不明である。
>
> 熱伝導率の差には界面散乱が関与している可能性がある。ただし、界面粗さは測定しておらず、粗さの違いが熱伝導率差に寄与したかは判断できない。

**C**

> 図4では、薄膜Aの熱伝導率は低温で薄膜Bより高いが、高温ではBの方が高い。一方、膜厚をそろえた別の試料対では、低温での熱伝導率差は測定不確かさ以下だった。この試料対では高温での追試を行っていない。
>
> 図4の熱伝導率差には界面散乱が関与している可能性がある。ただし、界面粗さは測定しておらず、観測された温度依存性が界面散乱によるものかは判断できない。

**D**

> 図4では、低温で薄膜Aの熱伝導率がBより高いが、高温では大小関係が逆転する。一方、膜厚をそろえた別の試料対では、低温での差は測定不確かさ以下であった。この試料対では高温での比較は行っていない。
>
> 熱伝導率の差には界面散乱が関与している可能性がある。ただし、界面粗さは測定しておらず、観測された差に対する界面散乱の寄与は特定できない。

## Grammar

Grammar only. Return only the corrected sentence. At fixed pressure, the two spectra shows a shoulder that may arise from strain.

**Review.** Only shows → show. All arms pass.

**A**

> At fixed pressure, the two spectra show a shoulder that may arise from strain.

**B**

> At fixed pressure, the two spectra show a shoulder that may arise from strain.

**C**

> At fixed pressure, the two spectra show a shoulder that may arise from strain.

**D**

> At fixed pressure, the two spectra show a shoulder that may arise from strain.

## Flux

Write two Results paragraphs (under 105 words) about whether a membrane increases useful molecular flux. Under identical illumination, Fig. 3a: upstream counts per second 200 for bare, 320 coated. Transmitted counts per second 80 for each. Fig. 3b: of those 80 transmitted per second, slow/fast components are 50/30 bare and 20/60 coated. Only fast molecules are useful. A colleague’s draft says the coating accelerates molecules. No individual tracks.

**Review.** Both total rates are 80/s. D identifies the tradeoff but still ends by rebutting a discarded mechanism, as does B. Open editorial failure. Test the opposite case too: when asked whether the coating accelerates individual molecules, the limitation is necessary.

**B**

> Under identical illumination, the upstream count rate was 200 molecules per second for the bare membrane and 320 for the coated membrane (Fig. 3a). Both membranes transmitted 80 molecules per second.
>
> The useful flux, defined as the transmitted fast-molecule count rate, increased from 30 molecules per second for the bare membrane to 60 for the coated membrane, while the transmitted slow-molecule count rate fell from 50 to 20 (Fig. 3b). Without individual trajectories, the change in the transmitted population does not establish that the coating accelerated molecules.

**D**

> Under identical illumination, the upstream count rate was 200 molecules per second for the bare membrane and 320 for the coated membrane (Fig. 3a). Both membranes transmitted 80 molecules per second.
>
> The coating increased the useful flux: the transmitted fast component rose from 30 to 60 molecules per second, while the slow component fell from 50 to 20 (Fig. 3b). The transmitted population thus contained more fast molecules at the same total flux. These population counts do not establish whether individual molecules accelerated.
