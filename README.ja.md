# Cylpeng

[English](README.md)

「AもBも基準は満たした。じゃあ、Bは処理量を落とさずに誤りを減らせた、と書いていい？」

Cylpeng は理論物理の研究を支援するAIエージェント用のスキルです。式や表、原稿、コードを添えて、気になったことをそのまま聞いてください。文献や計算結果と照らし合わせ、どこまで言えて、何がまだ分からないかを整理します。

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

## コマンド

迷ったら `/cylpeng` の後に質問を書くだけで、相談内容に合ったガイドを選びます。Claude Code のプラグイン版では `/cylpeng` を `/cylpeng:cylpeng` に読み替えてください。

| コマンド | 問いかけ例 |
|---|---|
| `/cylpeng` | 「この表をもとに図のキャプションを書いて」 |
| [`/cylpeng reframe`](cylpeng/reframe/README.md) | 「この差、フィルターのかけ方で説明できない？」 |
| [`/cylpeng assess`](cylpeng/assess/README.md) | 「これって予想どおりだから成果にならない？ 今の結果でどこまで書ける？」 |
| [`/cylpeng catchup`](cylpeng/catchup/README.md) | 「このメモを読んで、前回決めたことと未解決の点を教えて」 |
| [`/cylpeng reflect`](cylpeng/reflect/README.md) | 「単位の間違いをどの段階で見落としたんだろう？」 |

## 対話例（架空のやり取り）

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

環境と権限が許せば、独立した検証は並行して進めます。結果はまとめて、どの検証が結論を変えたかを伝えます。何を論文で主張するかは研究者が決めます。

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

[MIT](LICENSE) · 0.7.0-dev
