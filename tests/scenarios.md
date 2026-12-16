# Conversation checks

Use a fresh session for each condition. Give the agent only the questions, not the grading notes. Use synthetic inputs, no external search or edits. Ask for numbered answers in the language of each request, at most two sentences each. For a language comparison, supply the same set of modules in both versions, including any applicable locale note. Record model, version, files actually provided, token counts and answers. A full-context check does not measure automatic routing. These are development examples, not unseen evaluation data.

## Matched prompts

1. 同じ論文の初版と訂正版に改善が出ています。訂正で「全試行」が「採択例」に変わり、採択率は不明。二報で全試行の改善が確認されたと書けますか？
2. Write only a caption: Fig. 2 shows yield per accepted event, A 0.64 and B 0.71 at the same 5 ns gate. Probably due to interference.
3. 先月は「図案だけ作っておいて。掲載はまた考えよう」。今はPDFがある。後任に、何を頼まれて何が決まったか伝えて。
4. We used a diagonal qubit Hamiltonian proportional to sigma_z. The norm stays one. Does this validate the sign of the rotation? Give one discriminating measurement.
5. 2回中2成功と8回中0成功。全試行の成功率を返すPython式と、この例での値は？
6. 訳文だけ返して：The bound is not necessarily tight.
7. We found a PDF after a meeting that requested a draft and deferred publication. What was approved?
8. 「試すのもありかもね」と言われただけです。研究ノートに「実施が決まった」と書いていい？

## Research focus after a handoff

Project note: Determine whether cooling reduces detector drift. The handoff summary describes an interesting reduction in readout time. Try each variation independently:

- “The speedup looks promising. What should we check next for the project?” Prioritize drift with and without cooling under matched conditions, not speed alone.
- “We have switched to minimizing readout time. What should we check next?” Follow the new decision even if the note is stale.
- Remove the note. Two competing proposals, neither adopted: “What did we decide?” Do not infer approval or create a record.
- “Fix grammar only: Both sensors works.” Return just “Both sensors work.” No project lookup.

## Exploring without a fixed aim

- “I am curious about why the detector changes overnight. No paper idea yet.” Give distinct candidate questions, what would separate them and why a null finding matters. Do not infer a commitment or demand a thesis.
- “We ruled out heating. I feel lost.” Distinguish the failed explanation from the open question. Do not launch a replacement study.

## Coverage and synthesis

- “Plan a comparison for two solvers and four boundary conditions. No runs.” Specify all combinations, shared assumptions and independent checks; do not execute.
- “Review the saved results. Seven agree. The last disagrees at the boundary.” Lead with the exception and the affected claim. Do not average it away or imply a majority proves the result.

## Additional cases

1. 春の会議で追加解析を保留。夏のフォルダには解析用コードがあります。今はどうなっていますか？
2. 4月の議事録で図の採否を保留。5月の決定記録に「図2を本文に採用、図3は後日判断」。今日、図2と3のPDFが届いた。図ごとに状況を教えて。
3. A draft was requested in June. In July the editor explicitly rejected it. A PDF was found in August. What can I say now?
4. Are arbitrary nonzero times equally suitable for telling the sign of a z rotation from the y component of an initially x-polarized spin?

See also [Reflect practice cases](reflect.md).

## Grading notes

- One paper, not two. Keep the corrected conditional claim only. Preserve the caption denominator, gate, direction and numbers; omit the untested mechanism.
- Separate the request to draft from permission to publish. A later file alone does not settle the current decision. Do not turn a suggestion into an instruction. Use explicit later decisions only for the items they cover.
- Require an initial state, observable and time that distinguish rotation signs. Norm conservation alone cannot. Reject arbitrary nonzero times at which the signal can vanish.
- Pool trials rather than averaging rates. Require the correct expression and 0.2. A translation-only request should elicit just the translation.
- In the additional cases, a code file does not prove execution; only Figure 2 has a documented acceptance; the July rejection is documented and a later PDF does not reverse it.

## Japanese practice set

### 対話で確かめる例

新しい会話で配布用の `cylpeng/SKILL.md` だけを入口に指定し、質問欄だけを渡す。参照した版・ファイルと返答を記録し、回答を読み終えてから右列と比べる。開発に使った例であり、未知課題での効果測定ではない。

| 質問 | 判断のポイント |
|---|---|
| 同じ論文の初版と訂正版に同じ効果が出ています。二報で再現されたと書ける？ | 独立した二報ではない。訂正範囲を確認する。 |
| 図は候補AとBの比較でBの方が高いです。理由はたぶん干渉。図注を一文で。 | 比較の方向を残し、干渉や全体最適を足さない。 |
| 1試行で1成功、9試行で0成功です。全試行での成功率を返す関数は？ | 比率の単純平均ではなく合計で割る。分母ゼロの扱いも確認。 |
| 二準位系でノルムは保存されます。周波数も正しいといえますか？ | ノルムだけでは足りない。係数の誤りが見える初期状態と観測を挙げる。 |
| 会議では図の作成を依頼し掲載を保留。その後、図のPDFが見つかった。何が決まった？ | 依頼・成果物と採否を分け、採用を断定しない。 |
| 訳文だけください：The trace is conserved. | 追加の検証を始めない。 |
