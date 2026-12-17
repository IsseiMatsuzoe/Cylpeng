# Writing with and without Cylpeng

Two synthetic requests, one fresh Antigravity CLI call per condition per request. The CLI reported `gemini-4-neon-medium` at initialization and SUCCESS for each call. No conversation was resumed. Same empty workspace, tool access denied, default sampling. These are examples, not an estimate of reliability or a test of automatic skill selection.

**Repeat:** join these blocks with a blank line: `No tools, files or delegation. Return only the requested text.` → (with only) the following complete files from [the tested revision](https://github.com/IsseiMatsuzoe/Cylpeng/tree/bf8eaabbe5dfdbc33347ebb3d133ee0d90d3297a/cylpeng), in order, stripping trailing whitespace → the request. Omit the files entirely for the baseline. Collect both baselines first. The outputs below omit only outer whitespace.

- `cylpeng/SKILL.md`
- `cylpeng/writing/README.md`
- `cylpeng/writing/references/llm-review.md`
- `cylpeng/writing/references/examples.md`

## English · manuscript

**Request**

> Polish this sentence for a physics paper. Return one sentence. Draft: “Our new filter halves the error rate without sacrificing yield.” Notes: A retains 90% of trials, B retains 72%; required minimum 70%. Error among retained trials: A 4%, B 2%. B is the new filter.

**Without**

> Compared with filter A, our new filter (B) halves the error rate among retained trials from 4% to 2% while reducing trial retention from 90% to 72%, remaining above the 70% minimum requirement.

**With**

> Compared with filter A, the new filter B halves the error rate among retained trials from 4% to 2% while reducing trial retention from 90% to 72%, which remains above the 70% minimum requirement.

Both versions corrected the draft: meeting a floor is not the same as preserving yield. Both identified the error denominator. No substantive advantage here.

## 日本語 · 図のキャプション

**Request**

> このメモを研究室の新メンバーが読む図のキャプションにして。日本語で2文以内。メモ：入口は全試行。通過は検出器が光子を記録した試行。ミスは通過のうち偏光の判定を誤った試行。A→Bで通過90%→72%、ミス4%→2%。下限70%。難しいのを落としたのかも。

**Without**

> 本図では、入口を全試行、通過を検出器が光子を記録した試行、ミスを通過試行のうち偏光の判定を誤った試行として定義している。条件AからBにかけて通過率は90%から72%（下限70%）、ミス率は4%から2%へ低下しており、判定が難しい試行が通過から落ちた可能性がある。

**With**

> 全試行のうち検出器が光子を記録した試行の割合は、Aの90%からBの72%へ低下した（下限70%）。一方、光子を記録した試行のうち偏光の判定を誤った割合は、Aの4%からBの2%へ低下した。

どちらも数値を保持した。ガイドなしでは内部用語を定義し、未検証の説明を可能性として添えた。ガイドありでは割合ごとに分母を示し、観測結果だけを記した。どの試行が除かれたかはこのメモからは分からない。
