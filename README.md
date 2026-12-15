# Cylpeng

A Japanese-language agent skill for theoretical physics research. Trace claims back to papers, code and numerical evidence before writing or handing off results.

理論物理の研究を補助するエージェント用スキルです。文献調査、研究コードの実装、数値検証、執筆、引継ぎで、**何を根拠に、どの条件で、どこまで言えるか**を追います。

## 何を相談したいですか？

| 相談例 | 使う手順 |
|---|---|
| この一文を、訂正前の論文で裏付けてよい？ | [文献調査・引用検証](cylpeng/literature/README.md) |
| 図から読み取れることだけで、図注を書きたい | [科学論文・研究ノートの執筆](cylpeng/writing/README.md) |
| 式を追えるコードを作り、高速版と比べたい | [研究コードの設計・実装](cylpeng/coding/README.md) |
| ノルムが保存されても、回転周波数が間違っていることはある？ | [数値計算・物理的妥当性の検証](cylpeng/verification/README.md) |
| 先月の議論を再開したい。どこまで決まっていた？ | [コンテキスト管理・引継ぎ](cylpeng/context/README.md) |

例えば、回転周波数が倍でもノルムは保存されます。そこで、正しい実装と誤った実装で予測が分かれる時刻と観測量を選びます。[具体例](cylpeng/verification/README.md#保存則だけでは見分けられない例)では、この検査でも見逃す誤りまで説明します。

## 使い始める

入口は一つの [SKILL.md](cylpeng/SKILL.md) です。5つの手順を個別にインストールする必要はありません。

[ZIPをダウンロード](https://github.com/IsseiMatsuzoe/Cylpeng/archive/refs/heads/main.zip)して展開するか、`git clone https://github.com/IsseiMatsuzoe/Cylpeng.git` で取得します。内側の [`cylpeng/`](cylpeng/) をフォルダごと利用環境のスキル置き場へコピーしてください。既存の同名スキルがあれば上書き前に差分を確認してください。スキル機能がない環境では [SKILL.md](cylpeng/SKILL.md) と該当する参照資料を一緒に読ませます。

Hermesでは、例えば `/cylpeng この図から言える範囲で図注を書いて` と依頼します。入口は `/cylpeng` 一つで、依頼に応じて必要な手順を参照します。

記録を残すときは、[文献](cylpeng/templates/literature.md)・[検証](cylpeng/templates/verification.md)・[再開](cylpeng/templates/handoff.md)のテンプレートから必要な項目だけを使えます。

## 任意の補助ツール

Python 3.10以上、標準ライブラリのみ。リポジトリ直下から実行します。

```sh
python3 cylpeng/scripts/lit.py --help
python3 cylpeng/scripts/lit.py check evidence.json
```

`check` は[指定形式](cylpeng/literature/README.md#記録と軽量検査)の手元の記録を使い、ファイルのハッシュと該当行の抜粋をオフラインで照合します。DOIと原文の対応や主張の正しさは判定しません。`public-doi` は指定したDOIをCrossrefに送信するため、公開可能な識別子だけを使ってください。

`imozuru` と `scientific-writing` は任意の別スキルで、同梱していません。外部検索や計算は利用環境の権限に従います。研究判断や形式証明を代行するものではありません。

## テスト

リポジトリ直下で `python3 -B -m unittest discover -s tests -v` を実行します。標準ライブラリのみで動き、外部通信は不要です。[対話での確認例](tests/scenarios.md)は自動テストとは別です。

## License

[MIT](LICENSE) · 0.7.0-dev
