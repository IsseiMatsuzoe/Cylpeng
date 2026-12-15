# Research Code Design and Implementation

## Implementation

1. Read existing conventions and tests, and verify the source and version of the formulas, input axes, types, and units, boundary conditions, output normalization, and undefined points. Do not fix result-changing ambiguities by guessing.
2. Split loading, physical transformations, observables, and aggregation into the needed units, and build a short reference function first where the formulas can be traced. Preserve the mapping between indices and array axes. Do not hide anomalies via implicit normalization, truncation, or zero-filling of invalid values.
3. Do not generate expected values in tests from the same production computation function. Choose inputs from [contrast cases](../verification/README.md) that separate the correct implementation from typical misimplementations. Also separate valid boundaries from inputs that must be rejected. Run only permitted tests in isolation, and label unexecuted results as predictions.
4. If speedup is needed, profile first to narrow the target. Compare the optimized version against the reference on identical inputs for shapes, intermediate quantities, final values, and rankings or constraint decisions that affect conclusions. Record the rationale for tolerances. Report speed and accuracy separately.
5. Record in existing logs only what is needed for reproduction: code version and uncommitted diffs, configuration, random seeds and dependency versions, execution method, output paths, predictions vs. measurements, and remaining common-mode errors. Distinguish execution status from physical validity.

## Reference Example for Pooled Success Rate

The input is a sequence of integer pairs `(successes, trials)` per block. Weight trials equally rather than weighting each block equally.

```python
def pooled_rate(blocks):
    successes = trials = 0
    for s, n in blocks:
        if type(s) is not int or type(n) is not int or not 0 <= s <= n:
            raise ValueError("invalid counts")
        successes += s
        trials += n
    if trials == 0:
        raise ValueError("no trials")
    return successes / trials
```

`[(1, 1), (0, 9)]` has 1 success out of 10 trials, so the rate is `0.1`. Simply averaging the per-block rates gives `0.5`. Examples with equal trial counts alone cannot distinguish this error. Zero total trials is distinct from a zero success rate. Also record in [verification notes](../templates/verification.md) the input definition and errors that this contrast cannot detect.
