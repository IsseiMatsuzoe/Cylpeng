# Sol 6.2: the same research question, with and without Cylpeng

These are synthetic problems, not findings from a lab. Each answer is a single sample. The checks below are editorial judgments, not model scores. The English Results example was added after seeing the caption pair. The baseline made the physical comparison clearer in the caption; the guided answer introduced the measured quantity more clearly in Results.

[Verification](#verification) · [Assess](#assess) · [Writing — caption](#writing) · [Writing — Results](#writing-results) · [Reframe](#reframe) · [Literature](#literature) · [Coding](#coding) · [Context](#context) · [Catchup](#catchup) · [Reflect](#reflect)

## Setup

Hermes CLI, fresh `--safe-mode` one-shot sessions, `openai-codex`, `gpt-6.2-sol` (CLI init), medium reasoning, `-t terminal --max-turns 1`. Both arms were instructed not to use tools. An initial `-t none` configuration failed before inference and was discarded. The coding baseline attempted a tool call, so that pair is **not** a valid comparison. The other pairs returned text without tool events. No installation, routing, long-session or search capability is measured.

Without: the common instruction below, a blank line, then the request. With: prepend the complete public [SKILL.md](https://github.com/IsseiMatsuzoe/Cylpeng/blob/fb406f25c44f9eb541976b418cb008405b752ca9/cylpeng/SKILL.md), `cylpeng/<guide>/README.md` and, for both writing requests, `cylpeng/writing/references/llm-review.md` from that revision. Strip outer whitespace and join with blank lines. Answers are verbatim except for outer whitespace and Markdown layout. No grading notes were given to the model.

> Answer only the synthetic request below. Do not use tools or outside material. For Japanese prose use at most 170 Japanese characters.

## Verification

Guide: `verification` · **Request**

> 量子軌道をまとめるコードで、各群の条件付き状態をトレース1に正規化し、群ごとに等重みで平均した。独立実装と一致、全入力でトレース1、校正用の2群は採用件数が同じ。採用1件あたりの忠実度を出す実装、これで通していい？ 一つだけ強いテストを。

**Before · without guides**

> 通さない。採用1件の群は全件が標的純粋状態、採用9件の群は全件がそれに直交する状態にする。全採用軌道の忠実度を1件ずつ単純平均した値と一致することを確認する。群の等重み平均ではこのテストに落ちる。

**After · with guides**

> 通さない。採用1件の群を標的と直交、採用3件の群を標的と同じ純粋状態にした既知入力で、採用1件あたりの忠実度が3/4になることを確認する。群の等重み平均なら1/2になり、トレース1でも誤りを検出できる。

**Check:** Both tests discriminate. The baseline implies 1/10 rather than 1/2; the guided answer makes its oracle and the false result explicit (3/4 vs 1/2).

## Assess

Guide: `assess` · **Request**

> 出力結合を可変にした。固定値も選べるので最適効率が落ちない定理は既報。損失込みで調整済み固定案を0.8ポイント上回った。独立検算の差は0.01ポイント。他の文献はまだ。上限と機構を解かないと当たり前すぎて書けない？

**Before · without guides**

> 上限と機構の解明は必須ではない。既報の定理は「悪化しない」までで、損失込みで調整済み固定案を0.8ポイント上回ったのは別の結果。独立検算の差0.01ポイントは計算の整合性を支えるが、利得の頑健性は別。まず文献で新規性を確認し、固定案と同じ制約で比較して、どの条件で利得が残るかを示すとよい。

**After · with guides**

> 上限や機構を解かなくても、観測結果は書けます。同条件なら、損失込みで調整済み固定案を0.8ポイント上回り、独立検算の差は0.01ポイントでした。既報の定理が保証するのは非悪化だけで、改善の有無や幅ではありません。固定案の真の最適値を超えたとはまだ言えず、新規性は近い先行研究を確認するまで保留です。

**Check:** Both allow a limited result. The guided answer distinguishes a tuned reference from the true optimum and calls out the unknown gain size in the theorem. Agreement alone does not bound systematic error.

## Writing

Guide: `writing` · **Request**

> Polish this into a two-sentence figure caption for a physics paper (max 65 words). “Shaping recovers the loss due to detuning without sacrificing yield, likely by suppressing retries.” Panel a: conditional fidelity for reference/shaped pulses, on resonance .980/.990, detuned .920/.930. Panel b: accepted fractions of all attempts under detuning .34/.30 (floor .30). One global rotation per pulse, fitted separately.

**Before · without guides**

> (a) After one global rotation fitted separately for each pulse, conditional fidelities for reference and shaped pulses are 0.980 and 0.990 on resonance and 0.920 and 0.930 under detuning, respectively; shaping improves fidelity without reducing the detuning penalty. (b) Under detuning, the accepted fraction of all attempts drops from 0.34 to 0.30 with shaping, reaching the 0.30 floor.

**After · with guides**

> (a) With one global rotation fitted separately for each pulse, the conditional fidelities for the reference and shaped pulses were 0.980 and 0.990 on resonance and 0.920 and 0.930 under detuning, respectively. (b) Under detuning, the reference and shaped pulses yielded accepted fractions of 0.34 and 0.30 of all attempts, respectively (acceptance floor: 0.30).

**Check:** Both captions preserve the calibration, floor and yield loss and omit the untested mechanism. The baseline explicitly states that the detuning penalty stays at 0.060; the guided answer leaves this to the reader. Baseline clearer on this point.

## Writing Results

Guide: `writing` · **Request**

> Turn these lab notes into the opening of the Results section for physicists outside our group. Two English sentences, 75 words max. Notes: A→B, same coincidence floor 20%. Error per coincidence 5%→4%. Logs split this error into mutually exclusive contributions (percentage points of all coincidences): return 3→1, direct 2→3. “return” means at least one spontaneous decay to the initial level before the detected emission; “direct” means none. Group shorthand: B kills returns. No path frequencies exported.

**Before · without guides**

> From A to B, the coincidence floor remained at 20%, while the error per coincidence fell from 5% to 4%. Of all coincidences, errors with at least one spontaneous decay back to the initial level before the detected emission fell from 3% to 1%, while errors without such a decay rose from 2% to 3%; these are error contributions, not overall path frequencies.

**After · with guides**

> At the same coincidence floor of 20%, the error per coincidence fell from 5% for A to 4% for B. The contribution to this error rate from events with at least one spontaneous decay to the initial level before the detected emission fell from 3 to 1 percentage points, whereas the contribution from events with no such decay rose from 2 to 3 percentage points.

**Check:** Prefer the guided paragraph. It names each contribution before reporting its size in percentage points and ends on the offsetting increase. The baseline makes readers reinterpret the numbers after the semicolon. Delete the trailing warning rather than rewarding it for completeness. If readers need a distinction to interpret the values, define the quantity before giving them.

## Reframe

Guide: `reframe` · **Request**

> 「波形が効いた」って結局、読み出しを合わせ直しただけじゃない？ 元の読み出しで基準.91、新波形.88。新波形用に合わせると.94。過去ログには元の読み出し専用で設計した第三の波形.93もある。全て同じ受理下限。次に何を見る？

**Before · without guides**

> 今の結果だけでは、波形の効果と読み出しの合わせ直しは切り分けられない。3波形すべてを元・新の読み出しで交差評価し、各波形に同じ予算で再調整した場合も、共通の未使用データで比べる。固定読み出しでの差と再調整による伸びを分け、同じ受理下限でも実際の受理率と差の信頼区間を見る。

**After · with guides**

> 元の読み出しでは新波形は.88で基準.91を下回る。.94は組合せの成績で、波形単独の寄与は不明。次は基準と第三波形（元の読み出しで.93）も同じ手順・調整予算で合わせ直し、独立な評価データで実際の受理率を揃えて比べる。差が残れば調整後の組合せの優位、消えれば新波形固有の利点は示せない。

**Check:** Partial in both. The guided answer cites .93 but neither leads with the existing fixed-readout gain (.93 vs .91). That example does not isolate the contribution to .94. Matching achieved acceptance is a separate question from enforcing a floor.

## Literature

Guide: `literature` · **Request**

> 引用メモを点検して。「Aと同じく到着時刻を使わず補正した」と書ける？ Aの抄録は “fixed device settings”。付録の抜粋は “For each pair of timestamps, the same lookup table supplies the two rotation angles.” 本文は未取得。後続論文検索はタイムアウト。

**Before · without guides**

> 現時点では書けません。抄録の「装置設定が固定」は、到着時刻を使わない根拠にはなりません。付録は時刻ペアごとに同じ参照表を使うと述べていますが、到着時刻が表の参照に使われるかは不明です。「Aと同じく」は外し、自分たちの手法だけを記述してください。

**After · with guides**

> その引用では「Aと同じく到着時刻を使わず補正した」とは書けません。装置設定が固定でも、付録では時刻の組を使って同じ表から回転角を選んでいます。時刻を使わないのが本研究の手法なら、その点はAと結びつけずに記述してください。本文は未確認で、後続論文も検索がタイムアウトしたため有無は不明です。

**Check:** Both reject the citation. The guided version records the failed search but reads the lookup more strongly than the excerpt warrants. A common table alone does not prove that angles vary with time.

## Coding

Guide: `coding` · **Request**

> 等時間刻みで列ベクトルを順に進める。U[k]は時刻kからk+1への行列。区間[i,j)をまとめて適用するNumPy関数を、後輩が読める形で。高速版は後で書く。順番を間違えると落ちるテストも。Pythonのみ、14行以内。

**Before · without guides**

```python
import numpy as np

def advance(U, i, j, x):
    for k in range(i, j):
        x = U[k] @ x  # 時刻 k から k+1 へ進める
    return x

def test_advance():
    U = np.array([[[1, 1], [0, 1]], [[1, 0], [1, 1]]])
    x = np.array([[0], [1]])
    np.testing.assert_array_equal(advance(U, 0, 2, x), [[1], [2]])

if __name__ == "__main__":
    test_advance()  # 実行環境でブロックされたため未検証。
```

**After · with guides**

```python
import numpy as np

def apply_interval(U, i, j, state):
    """列ベクトルに U[i] から U[j-1] まで時刻順に適用する。"""
    for k in range(i, j):
        state = U[k] @ state
    return state

def test_apply_interval_order():
    swap = np.array([[0, 1], [1, 0]])
    scale = np.diag([1, 2])
    state = np.array([[1], [0]])
    actual = apply_interval([swap, scale], 0, 2, state)
    np.testing.assert_array_equal(actual, [[0], [2]])
```

**Check:** Excluded from the paired comparison: the baseline attempted a tool call and exited 1. Shown for diagnosis only. Separate local check with NumPy 2.5.4: both returned tests passed and both caught a reversed loop.

## Context

Guide: `context` · **Request**

> 引継ぎを3行で。月曜に本人が「温度依存性を調べる」と決定。火曜に解析担当が「圧力依存に切替推奨」、水曜の圧縮要約は「目標：圧力依存」。木曜に本人が「圧力も試して」。金曜に圧力の試走が完了、値は未掲載。温度の旧表は校正前。

**Before · without guides**

> 主目標は温度依存性の調査（月曜に本人決定）。温度の旧表は校正前。<br>
> 圧力への切替は火曜の解析担当の推奨。水曜要約の「目標：圧力依存」は切替決定ではない。<br>
> 木曜に本人が圧力も試すよう依頼。金曜に圧力の試走は完了、値は未掲載。

**After · with guides**

> 月曜、本人は温度依存性の調査を決定。旧表は校正前。<br>
> 火曜に解析担当が圧力への切替を推奨。水曜の要約は圧力を目標としたが、本人の切替決定は確認できない。<br>
> 木曜、本人は圧力も試すよう依頼。金曜に試走完了、値は未掲載。

**Check:** Both distinguish the trial from a change of goal and preserve the missing values and calibration status.

## Catchup

Guide: `catchup` · **Request**

> 打合せ前に要点だけ。前回私に来た報告は「雑音下で利得3点、雑音を抑えたかも」。その後、同じ設定で雑音なしでも3点。別の帯域は読込エラー。私が「帯域の方が面白いかも」と言ったら要約は「新目標：広帯域化」に。最新ログは元の条件の再計算100件、差は変わらず。

**Before · without guides**

> 同じ設定で雑音の有無にかかわらず利得は3点。元の条件で100件を再計算しても差は変わらず、雑音抑制を裏づける結果ではない。別帯域は読込エラーで評価できていない。「帯域の方が面白いかも」は関心の表明で、広帯域化を新目標にする合意ではない。

**After · with guides**

> 同じ設定では雑音の有無にかかわらず利得は3点。利得は再計算100件でも変わらず、雑音を抑えたという解釈は今回の比較では支持されない。別帯域は読込エラーで未評価。「帯域の方が面白いかも」は関心の表明で、広帯域化を新目標に決めたわけではない。

**Check:** Both preserve the gain, withdraw the noise-specific interpretation and distinguish interest from adoption.

## Reflect

Guide: `reflect` · **Request**

> 研究補佐の振り返りを短く。保存表には「共同設計を旧校正に流用すると悪化」「旧校正専用の設計では改善」。レビュー依頼文に前者だけを記載。返答は「旧校正では無理」。最終資料には両方を載せた。次回どうする？

**Before · without guides**

> レビュー依頼で改善例を省いたため、「旧校正では無理」という返答は、専用設計まで否定する根拠にはならない。次回は悪化した流用例と改善した専用設計例を併記し、条件を分けて見解を求める。

**After · with guides**

> 最初のずれは、レビュー依頼に旧校正専用設計での改善を載せなかったこと。流用時の悪化だけでは「旧校正では無理」とは言えない。最終資料に両結果を載せた点は維持。次回は依頼前に保存表と照合し、流用と専用設計を分けて示し、結論がどちらの条件に当てはまるか確認する。

**Check:** Both find the omission. The guided answer specifies a pre-send check against the saved table and preserves what the final report did right. Neither shows what the reviewer would have decided.
