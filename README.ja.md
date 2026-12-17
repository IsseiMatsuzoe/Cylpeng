# Cylpeng

[English](README.md)

**文献調査から数値計算、そして論文執筆まで対応！**

Cylpeng は、理論物理の研究を支援する AI エージェント向けのスキルです。論文に載っている式をコードにしたり、計算結果を検算したり、その結果をもとに英文の原稿を作成したりできます。

[導入方法](#導入) · [対話例](#対話例) · [Sol 6.2 での比較](examples/sol.md)

## 目的に合わせてコマンドを選択

基本は `/cylpeng` に続けて、手元の資料とやりたいことを伝えるだけです。Claude Code のプラグイン版では、先頭の `/cylpeng` を `/cylpeng:cylpeng` に置き換えてください。

### 文献調査・実装・検証

| こんなときに | 入力例 | 得られるもの |
|---|---|---|
| 引用した式が自分のモデルにも使えるか知りたい | `/cylpeng` この論文の式 (3) と手元の導出を比べて | 原論文の該当箇所と、仮定や記号の違い |
| 計算コードを一から作りたい | `/cylpeng` このハミルトニアンを実装して、小さな系で検算して | 数式と対応づけて読めるコードと、検算結果 |
| 二つの実装が同じ誤りを見逃していそう | `/cylpeng` 群の重み付けを間違えると失敗するテストを作って | テスト用の入力、正しい値、誤った実装が返す値 |
| 観測した差の原因が分からない | [`/cylpeng reframe`](cylpeng/reframe/README.md) 線幅が狭いのは観測時間が長いから？ | 考えられる原因と、それらを切り分ける比較方法 |
| 予想どおりの結果に新規性があるか迷っている | [`/cylpeng assess`](cylpeng/assess/README.md) この定理と今回の計算結果を比べて | 定理から分かること、今回の計算で示せたこと、既報との照合が必要な点 |

環境と権限に応じて、独立した検証を並行して進め、どの結果が結論を変えたかをまとめて報告することもできます。

### 論文の構成・執筆・推敲

| 手元にあるもの | 入力例 | 得られるもの |
|---|---|---|
| 順不同の研究メモ | `/cylpeng outline` Results の構成だけ考えて | 各段落の要点を一文ずつ並べた構成案 |
| 修正した構成案と図表 | `/cylpeng draft` この順番で Results を英語で書いて | 構成案に沿った英文の下書き |
| 図表と計算条件。構成から任せたい | `/cylpeng write` この資料から Results を英語で書いて | 構成の作成と見直しを経た英文の下書き |
| 論理の流れを確認したい原稿 | `/cylpeng review` 第3節で説明が飛んでいる箇所を教えて | 本文は書き換えず、説明が不足している箇所とその理由を指摘 |
| 内容が固まった英文 | `/cylpeng polish` 主張は変えずに英文を整えて | 数値や主張を維持した修正文 |

### 研究の再開と振り返り

| こんなときに | 入力例 | 得られるもの |
|---|---|---|
| 久しぶりに研究を再開したい | [`/cylpeng catchup`](cylpeng/catchup/README.md) この打ち合わせメモと実行記録を整理して | 記録から確認できる決定事項、実施済みの作業、次に判断すること |
| 同じ見落としを防ぎたい | [`/cylpeng reflect`](cylpeng/reflect/README.md) このやり取りで単位の違いを見落としたのはなぜ？ | 見落としが生じた経緯と、次回の確認方法 |

## 論文の構成を練ってから、英文の下書きを作成

本文を書き始める前に、まず「どの結果を、どの順番で伝えるか」だけを確認できます。`/cylpeng outline` では、論文全体なら節ごとに、一つの節なら段落ごとに、要点を一文でまとめます。

たとえば、[架空の計算結果](tests/writing/paper.md#results)を添えて、次のように依頼します。

> `/cylpeng outline` 波形を変えると忠実度はどう変わる？ 受理確率の結果も含めて、Results を二段落で構成して。

**構成案の例**

1. 読み出し条件を固定すると、整形波形 B は共鳴時・離調時ともに基準波形 A より条件付き忠実度を高める。
2. 離調時でも、B の受理確率は下限の 25% を上回る。

ここで、忠実度の向上に加えて、離調の影響にも注目してほしい場合は、構成案の修正と英文の作成をまとめて依頼できます。

> `/cylpeng draft` 第1段落では、離調による忠実度の低下幅がどちらの波形でも同じだったことにも触れてください。第2段落では、受理確率が下限をどれだけ上回ったかを示してください。この構成で英文を書いてください。

**英文の例**

> With the readout fixed, switching from reference pulse A to shaped pulse B raised conditional fidelity from 0.96 to 0.98 on resonance and from 0.92 to 0.94 under detuning. Detuning thus reduced fidelity by 0.04 for both pulses.
>
> Under detuning, the acceptance probability fell from 31% for A to 26% for B, leaving just one percentage point above the 25% floor.

構成案を途中で確認せずに本文まで仕上げたい場合は、`/cylpeng write` で構成の作成から見直し、執筆までを一度に依頼できます。

## 同じ質問に、Cylpeng あり・なしでどう答える？

**Verification｜「独立実装と一致、トレースも1。これで通していい？」**

採用件数が違う群も同じ重みで平均するコードです。知りたいのは、採用した試行1件あたりの忠実度。これまでのテストでは各群の採用件数が同じでした。

**なし**

> 通さない。採用1件の群は全件が標的純粋状態、採用9件の群は全件がそれに直交する状態にする。全採用軌道の忠実度を1件ずつ単純平均した値と一致することを確認する。群の等重み平均ではこのテストに落ちる。

**あり**

> 通さない。採用1件の群を標的と直交、採用3件の群を標的と同じ純粋状態にした既知入力で、採用1件あたりの忠実度が3/4になることを確認する。群の等重み平均なら1/2になり、トレース1でも誤りを検出できる。

どちらも誤りを検出できます。後者は、正しい値とバグが残ったときの値まで示しているので、そのままテストの判定に使えます。

[Sol 6.2 Medium の全10問と回答](examples/sol.md) · [英語論文の図注](examples/sol.md#writing) · [研究成果の評価](examples/sol.md#assess) · [Gemini の日本語執筆例](examples/writing.md)

架空の課題を各条件で1回ずつ試しました。図注ではガイドなしの方が物理的な違いを明示できた例もあります。

## 対話例

<details>
<summary>対話例（架空のやり取り）</summary>

スループット（単位時間あたりの処理量）の下限を 0.60 として、二つの方式を比べました。

| 方式 | スループット | 誤り率 |
|---|---:|---:|
| A | 0.74 | 5% |
| B | 0.61 | 2% |

> **研究者:** `/cylpeng reframe` Bは処理量を落とさずに誤りを減らせた？ それとも難しい事例を除いただけ？
>
> **Cylpeng:** 「下限を満たした」とは言えますが、「処理量を落とさずに」とは言えません。BのスループットはAより低いからです。難しい事例を除いたかどうかは、この表だけでは分かりません。両方式に同じ入力を与えたか、どの事例を除いたかを記録で確認しましょう。

ここでは、入力と除外条件の確認は次回に回すとメモし、原稿には表から分かることだけを書きます。

> 両方式ともスループットの下限0.60を満たし、BはAより誤り率が低い（2%対5%）一方でスループットも低かった（0.61対0.74）。

後日、原稿とメモを添えて：

> **研究者:** `/cylpeng catchup` 前回はどこまで書いた？ 次に何を確認するんだっけ？
>
> **Cylpeng:** 原稿には、Bは誤り率もスループットもAより低かったと書きました。誤り率の差を説明するには、両方式の入力と除外条件の確認が残っています。

</details>

## 導入

[ZIPをダウンロード](https://github.com/IsseiMatsuzoe/Cylpeng/archive/refs/heads/main.zip)するか `git clone https://github.com/IsseiMatsuzoe/Cylpeng.git` を実行。上書き時は変更を確認し、非対応環境では [SKILL.md](cylpeng/SKILL.md) と該当ガイドを渡します。

次のいずれか一つを選んでください。

- **Hermes:** [`cylpeng/`](cylpeng/) を使用中のプロファイルの `skills/cylpeng/` にコピーします。`/cylpeng` に続けて日本語で質問できます（[日本語の注意点](cylpeng/references/ja.md)）。
- **Claude Code直接:** [`cylpeng/`](cylpeng/) を `.claude/skills/cylpeng/`（プロジェクト用）か `~/.claude/skills/cylpeng/`（共通）へ置き、`/skills` 確認後に `/cylpeng` を実行。
- **Claude Codeプラグイン（コピー不要）:** ルートで実行後、新セッションで `/cylpeng:cylpeng` を実行：
  ```sh
  claude plugin marketplace add ./
  claude plugin install cylpeng@cylpeng-research
  ```

プラグイン版の使用例：`/cylpeng:cylpeng catchup 前回から何が変わった？`

Claude Code の仕様： [スキル](https://code.claude.com/docs/en/skills) · [プラグイン](https://code.claude.com/docs/en/plugins)

## ガイドとひな形

| 相談内容 | 参照先 |
|---|---|
| 引用・式の由来 | [文献調査](cylpeng/literature/README.md) · [理論の前提](cylpeng/literature/README.md#ground-a-derivation) |
| [構成案](cylpeng/writing/outline.md) | `/cylpeng outline` 論文全体を節ごとに一文で。本文はまだ書かないで。 |
| 本文まで | `/cylpeng draft` 修正した案に沿って本文にして。`/cylpeng write` 構成を練り直してResultsまで書いて。 |
| [物理論文の執筆](cylpeng/writing/references/paper.md) | `/cylpeng` この図から英語のResultsを書いて。なぜ次の比較が必要になるかも伝わるように。 |
| 執筆・図注 | [科学論文の執筆](cylpeng/writing/README.md) · [推敲例](cylpeng/writing/references/examples.md) |
| コード・高速化 | [研究コードの実装](cylpeng/coding/README.md)（基準実装と同一入力比較） |
| 数値・物理検証 | [妥当性検証](cylpeng/verification/README.md) · [ノルム保存で見逃す誤り](cylpeng/verification/README.md#what-norm-conservation-misses) · [検証の有効性](cylpeng/verification/README.md#test-the-checks) |
| 研究の方向と引き継ぎ | [コンテキスト管理](cylpeng/context/README.md) · [研究方針の確認](cylpeng/context/README.md#research-focus) |

ひな形: [文献](cylpeng/templates/literature.md) · [検証](cylpeng/templates/verification.md) · [再開](cylpeng/templates/handoff.md) · [RESEARCH.md](cylpeng/templates/RESEARCH.md)

<details>
<summary>任意ツール・メンテナー・テスト</summary>

### 執筆・文献調査用のツール

- **執筆用ローカルツール：** [4本のローカルツール](cylpeng/writing/README.md#local-tools)で、文中の参照先、TeX保護文字列、論証の依存関係、用語の表記ゆれを調べられます（Python 3.10以上。用語照合のみ PyYAML が必要で、[用語辞書](cylpeng/writing/templates/paper-dictionary.md)の手動確認でも代替可）。
- **文献検索・保存：** [文献調査ツール](cylpeng/literature/README.md#search-and-save-evidence)で Crossref・OpenAlex・arXiv・Semantic Scholar を検索し、引用・被引用をたどり、公開許可のあるPDF・HTMLの保存や BibTeX・RIS の下書き作成を行えます。検索結果は候補にすぎないため、該当版の本文を読む必要があります。検索語と識別子は外部サービスへ送信されるため、**公開可能な入力だけ**を使ってください。PDFのテキスト抽出には `pdftotext` または `pdfminer.six` が必要です。
  - [MaryCacheさんのimozuru](https://github.com/MaryCache/imozuru) の一部を改変して同梱しています（別途導入不要）。Copyright (c) 2026 MaryCache · [MIT全文](cylpeng/literature/vendor/imozuru/LICENSE) · [取り込み元と変更点](cylpeng/literature/vendor/imozuru/UPSTREAM.md)
- **オフライン文献記録の照合：** Python 3.10以上・標準ライブラリのみでリポジトリ直下から実行します。
  ```sh
  python3 cylpeng/scripts/lit.py --help
  python3 cylpeng/scripts/lit.py check evidence.json
  ```
  手元の[記録形式](cylpeng/literature/README.md#logging-and-lightweight-checks)に対し、`check` はファイルのハッシュと抜粋をオフラインで照合します。DOIと原文の対応や主張の正しさは判定しません。別の `public-doi` コマンドは指定したDOIを Crossref に送信するため、公開可能な識別子のみを使ってください。

### 振り返りとメンテナー向け資料

作業後に `/cylpeng reflect` を実行すると、例えば単位チェックがあるのに原稿に誤りが残った場合に「未実行だったか」「実行しても見逃したか」を記録から調べ、必要なら架空例でのIssue案を作成します。Reflect は設定保存や投稿を自動で行いません。

開発・改善を行うメンテナー向けに[原因の特定と修正](development/improve.md)と[変更前後の評価](development/evaluate.md)があります。参考にした **Potetoのpstack** と **Matt Pocockのスキル** は各手順で触れており、追加のコマンド登録は不要です。

### テストと不具合報告

リポジトリ直下で次を実行します。

```sh
python3 -B -m unittest discover -s tests -v
```

PyYAML がある環境では用語照合テストも走ります。[対話での確認例](tests/scenarios.md)はこの自動テストとは別です。

[不具合や機能の提案](https://github.com/IsseiMatsuzoe/Cylpeng/issues)には、使用した版・小さな架空の再現例・期待した結果・実際の結果を書いてください。未公開原稿や私的な会話ログは公開Issueに貼らないでください。

</details>

## 謝辞と参考資料

文献調査に利用している imozuru をはじめ、執筆や検証の手順を公開してくださった皆さんに感謝します。[主な参考資料と、Cylpeng のどこに生かしたか](ACKNOWLEDGMENTS.md)をまとめました。物理論文の本文と付録を読み比べた例も紹介しています。

[MIT](LICENSE) · 0.7.0-dev