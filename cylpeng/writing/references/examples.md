# When to name the referent and when to keep the original wording

The following are fictitious passages illustrating editorial judgment. They are not records of actual manuscripts, research results, or model evaluations.

## 1. Specify the target of the operation

Premise: This section explains how the laser detuning and drive amplitude were adjusted. The source material names both explicitly.

Candidate for revision:

> We performed joint tuning.

The reader has to look back at earlier text to see what was tuned together. State the targets explicitly instead.

> We tuned both the laser detuning and the drive amplitude.

What changed here is how the targets are presented, not what was tuned or how. If the targets are not in the source material, you cannot make this change.

## 2. Keep wording that is already clear

Under the same premise, suppose the manuscript reads as follows.

> We jointly tuned the laser detuning and the drive amplitude.

The targets are already named in the sentence. There is no need to revise it just because “jointly” appears. Keep clear original wording rather than making unnecessary edits.

## 3. Distinguish a function from its value

Premise: In the text, $f$ is a defined objective function, and this passage describes the function itself.

> We define the objective function $f$ as follows.

Changing this to “objective function value” because it looks more specific conflates a function with its value. Make wording more specific only when doing so preserves the meaning.

## 4. Keep a negation when it states a result

In a fictitious measurement where a splitting could not be resolved, do not change “We did not resolve a splitting.” to “There was no splitting.” The first states whether the measurement could distinguish a splitting; the second states whether a splitting existed in the system. By contrast, in a procedure description, “The temperature was not varied.” can be written as “We held the temperature fixed.” when you want to state a fixed condition.

## 5. Choose where to justify algebraic steps

In a fictitious derivation integrating an odd-function term over an interval symmetric about the origin: “The odd term integrates to zero over the symmetric interval.” makes clear that the dropped term was not assumed to be small. If neither odd symmetry nor the integration interval is in the supporting material, you cannot add this explanation. By contrast, when merely multiplying a defined mean by the sample size, you do not need to spell out every step—such as “multiply both sides,” “cancel the denominator,” and “no approximation is used.”

## 6. When to omit and when to keep the same subscript

In a derivation dealing only with a single cavity, you can state “In this subsection we consider only cavity B and omit its label.” and write Ω(t). Once you move to a paragraph that holds A fixed while varying only the drive on B, write Ω_A(t) and Ω_B(t) explicitly. Prioritize letting the reader see at a glance which one was varied over brevity.

## 7. Trim hedging clutter while keeping causal qualification

Fictitious premise: A decrease in linewidth was observed, but whether strain caused it is unconfirmed. “The linewidth decreased. This decrease may perhaps be due to strain.” → “The linewidth decreased. Strain may account for this decrease.” The redundant hedging in the second sentence was reduced to a single qualifier. Writing “Strain narrowed the linewidth.” would turn an unconfirmed mechanism into an established result. Even if all reference keys and numbers match, this difference cannot be detected.

## 8. The same caveat depends on the preceding claim

Premise: Among the three settings tested, setting B gave the lowest noise. Continuously varying the setting was not tested.

> Of the three settings tested, B gave the lowest noise. This does not establish a global minimum.

The scope of comparison is clear from the opening phrase. If the paragraph is not discussing global limits, stop after the first sentence.

> B minimizes the noise. This does not establish a global minimum.

Here, deleting only the second sentence leaves the claim too broad. Revise the first sentence to “Of the three settings tested, B gave the lowest noise.”

## 9. Keep conditions that change what the reader concludes

> Narrowing the detection window reduced the error rate among accepted events but also halved the acceptance probability.

The drop in acceptance probability is not an afterthought; it is a result readers need when choosing a window width. Dropping the second half hides the trade-off made to lower the error rate.

## Review criteria

- Can ambiguous targets of operations be made specific?
- Are already clear sentences left alone rather than altered unnecessarily by hunting for banned words?
- Have you avoided supplying targets absent from the source material or turning a function into a value?
- Have you avoided lining up procedural warnings (in negative form) in the body text?
- Are algebraic steps presented with justification that lets the reader verify them?

These are criteria for evaluation; merely including these examples does not verify the effectiveness of the skill.
