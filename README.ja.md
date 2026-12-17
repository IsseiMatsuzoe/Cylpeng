# Cylpeng

[English](README.md)

理論物理の研究を補助するエージェント用スキルです。文献調査、研究コードの実装、数値検証、執筆、引継ぎで、**何を根拠に、どの条件で、どこまで言えるか**を追います。

## 例えば、表からどこまで言えるか

スループットの下限を0.60とします。「Bはスループットを維持したまま誤り率を下げた」と書けるでしょうか。

| 方式 | スループット | 誤り率 |
|---|---:|---:|
| A | 0.74 | 5% |
| B | 0.61 | 2% |

両方式とも下限を満たしますが、BのスループットはAより低くなっています。例えば次のように書けば、何が改善し、何が下がったかが伝わります。

> 両方式ともスループットの下限0.60を満たした。BはAより誤り率が低く（2%と5%）、スループットも低かった（0.61と0.74）。

## 何を相談したいですか？

| 相談例 | 使う手順 |
|---|---|
| この一文を、訂正前の論文で裏付けてよい？ | [文献調査・引用検証](cylpeng/literature/README.md) |
| 図から読み取れることだけで、図注を書きたい | [科学論文・研究ノートの執筆](cylpeng/writing/README.md) |
| 式を追えるコードを作り、高速版と比べたい | [研究コードの設計・実装](cylpeng/coding/README.md) |
| ノルムが保存されても、回転周波数が間違っていることはある？ | [数値計算・物理的妥当性の検証](cylpeng/verification/README.md) |
| 気になる現象はあるけれど、問いはまだ決まっていない。 | [問いの候補を比べる](cylpeng/context/README.md#research-focus)。どの結果なら何が分かるかを整理します。 |
| テストは通った。まだ何を見逃し得る？ | [検証の有効性](cylpeng/verification/README.md#test-the-checks)と[理論の前提](cylpeng/literature/README.md#ground-a-derivation)を確認します。 |
| 面白い結果が出た。次に何を確かめる？ | [研究方針の確認](cylpeng/context/README.md#research-focus)：合意した問いに答える検証と、別の研究案を分けます。既存のノートがなければ[短い記録用のひな形](cylpeng/templates/RESEARCH.md)を使えます。 |
| 先月の議論を再開したい。どこまで決まっていた？ | [コンテキスト管理・引継ぎ](cylpeng/context/README.md) |
| 単にフィルターで多く捨てただけかも？ | [`/cylpeng reframe`](cylpeng/reframe/README.md) |
| 前回から何が分かった？ | [`/cylpeng catchup`](cylpeng/catchup/README.md) |
| 今回の作業で、次回から何を変えるとよい？ | [研究支援の振り返り](cylpeng/reflect/README.md) |

例えば、回転周波数が倍でもノルムは保存されます。そこで、正しい実装と誤った実装で予測が分かれる時刻と観測量を選びます。[具体例](cylpeng/verification/README.md#what-norm-conservation-misses)では、この検査でも見逃す誤りまで説明します。

## 使い始める

`cylpeng` を一度インストールすると、エージェントが依頼に応じて各手順から必要なものを選びます。

[ZIPをダウンロード](https://github.com/IsseiMatsuzoe/Cylpeng/archive/refs/heads/main.zip)して展開するか、`git clone https://github.com/IsseiMatsuzoe/Cylpeng.git` で取得します。内側の [`cylpeng/`](cylpeng/) をフォルダごと利用環境のスキル置き場へコピーしてください。既存の同名スキルがあれば上書き前に差分を確認してください。スキル機能がない環境では [SKILL.md](cylpeng/SKILL.md) と該当する参照資料を一緒に読ませます。

### Claude Code

研究プロジェクト内で `/cylpeng` を使うには、内側の `cylpeng/` を `.claude/skills/cylpeng/` にフォルダごとコピーします。全プロジェクトで使う場合は、代わりに `~/.claude/skills/cylpeng/` に置きます。`/skills` で確認し、`/cylpeng reframe 線幅が狭くなったのは観測時間のせい？` と試してください。

コピーせずプラグインとして導入する場合は、このリポジトリのルートで次を実行します。

```sh
claude plugin marketplace add ./
claude plugin install cylpeng@cylpeng-research
```

新しいセッションで `/cylpeng:cylpeng catchup 前回から解釈がどう変わった？` と呼び出せます。`reframe`、`catchup`、`reflect` は同じスキルへの引数です。導入方法はどれか一つで、Hermes は不要です。[スキルの仕様](https://code.claude.com/docs/en/skills)・[プラグインの仕様](https://code.claude.com/docs/en/plugins)

### Hermes

Hermesでは、例えば `/cylpeng この図から言える範囲で図注を書いて` と依頼します。

記録を残すときは、[文献](cylpeng/templates/literature.md)・[検証](cylpeng/templates/verification.md)・[再開](cylpeng/templates/handoff.md)のテンプレートから必要な項目だけを使えます。

手順の正本は英語ですが、日本語で依頼すれば日本語で回答します。「提案」と「実施の依頼」など、[日本語で意味が変わる表現](cylpeng/references/ja.md)は別にまとめています。

## 論文の執筆と推敲

[執筆ガイド](cylpeng/writing/README.md)に `scientific-writing` の手順を収録しました。「この改善」が何の改善を指すのか、導入で予告した主張を付録で示せているかなどを点検できます。[推敲例](cylpeng/writing/references/examples.md)では、重複する留保を削る場合と、削ると科学的な意味が変わる場合を比べています。

[執筆用ツール4本](cylpeng/writing/README.md#local-tools)で、文中の参照先、TeXの指定文字列、論証の依存関係、用語の表記を確認できます。Python 3.10以上を使い、用語照合だけはPyYAMLも必要です。[用語辞書](cylpeng/writing/templates/paper-dictionary.md)は手作業でも使えます。

## 文献記録の照合

Python 3.10以上、標準ライブラリのみ。リポジトリ直下から実行します。

```sh
python3 cylpeng/scripts/lit.py --help
python3 cylpeng/scripts/lit.py check evidence.json
```

`check` は[指定形式](cylpeng/literature/README.md#logging-and-lightweight-checks)の手元の記録を使い、ファイルのハッシュと該当行の抜粋をオフラインで照合します。DOIと原文の対応や主張の正しさは判定しません。`public-doi` は指定したDOIをCrossrefに送信するため、公開可能な識別子だけを使ってください。

## 文献を探して引用を確かめる

「この結果を引用した論文では、同じ仮定が使われていますか？」と依頼できます。[文献調査ツール](cylpeng/literature/README.md#search-and-save-evidence)でCrossref・OpenAlex・arXiv・Semantic Scholarを検索し、引用と被引用をたどります。公開PDF・HTMLの保存、BibTeX・RISの下書き作成にも対応します。検索結果は候補です。主張の根拠は該当する版の本文で確認します。

検索先に送る語句と識別子は公開可能なものに限ります。PDFのテキスト抽出には `pdftotext` または `pdfminer.six` が必要です。

[MaryCacheさんのimozuru](https://github.com/MaryCache/imozuru)の一部を改変して同梱しています。別途インストールする必要はありません。Copyright (c) 2026 MaryCache · [MIT全文](cylpeng/literature/vendor/imozuru/LICENSE) · [取り込み元と変更点](cylpeng/literature/vendor/imozuru/UPSTREAM.md)

## 研究支援を振り返る

研究の区切りで `/cylpeng reflect` と依頼します。例えば、単位の検査があるのに原稿に誤りが残った場合、検査を実行しなかったのか、実行しても見逃したのかを記録から調べます。個人の好みと共通の改善点を分け、必要なら架空の例を使ったIssue案を返します。自動で投稿したり、個人設定に保存したりはしません。

開発者向けに[原因の特定と修正](development/improve.md)、[変更前後の評価](development/evaluate.md)を用意しました。参考にした **Potetoのpstack** と **Matt Pocockのスキル** は各手順から参照できます。追加のコマンド登録は不要です。

## テストと改善提案

リポジトリ直下で `python3 -B -m unittest discover -s tests -v` を実行します。PyYAMLがある場合は用語照合も検査します。[対話での確認例](tests/scenarios.md)は自動テストとは別です。

[不具合や機能の提案](https://github.com/IsseiMatsuzoe/Cylpeng/issues)には、使用した版・架空の再現例・期待した結果・実際の結果を書いてください。公開のIssueに未公開原稿や私的な会話は貼らないでください。

## License

[MIT](LICENSE) · 0.7.0-dev
