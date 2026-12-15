# Cylpeng

A Japanese-language agent skill for theoretical physics research. Trace claims back to papers, code and numerical evidence before writing or handing off results.

理論物理の研究を補助するエージェント用スキルです。文献調査、研究コードの実装、数値検証、執筆、引継ぎで、**何を根拠に、どの条件で、どこまで言えるか**を追います。

## 使い始める

[ZIPをダウンロード](https://github.com/IsseiMatsuzoe/Cylpeng/archive/refs/heads/main.zip)して展開するか、`git clone https://github.com/IsseiMatsuzoe/Cylpeng.git` で取得します。内側の [`cylpeng/`](cylpeng/) をフォルダごと利用環境のスキル置き場へコピーしてください。既存の同名スキルがあれば上書き前に差分を確認してください。スキル機能がない環境では [SKILL.md](cylpeng/SKILL.md) と該当する参照資料を一緒に読ませます。

### 依頼例

- 「この論文をこの一文の根拠にできる？ 該当する版と式番号、必要な仮定を教えて」→ [文献調査](cylpeng/references/literature.md)・[記録テンプレート](cylpeng/templates/literature.md)
- 「ノルム保存は確認した。回転周波数の係数が違っても通ってしまわない？」→ [検証の対照例](cylpeng/references/probes.md)
- 「比較条件を変えた。前の結果が使える図と、再集計が必要な図を分けて」→ [実装・執筆・引継ぎ](cylpeng/references/work.md)

## 任意の補助ツール

Python 3.10以上、標準ライブラリのみ。リポジトリ直下から実行します。

```sh
python3 cylpeng/scripts/lit.py --help
python3 cylpeng/scripts/lit.py check evidence.json
```

`check` は[指定形式](cylpeng/references/literature.md#記録と軽量検査)の手元の記録を使い、ファイルのハッシュと該当行の抜粋をオフラインで照合します。DOIと原文の対応や主張の正しさは判定しません。`public-doi` は指定したDOIをCrossrefに送信するため、公開可能な識別子だけを使ってください。

`imozuru` と `scientific-writing` は任意の別スキルで、同梱していません。外部検索や計算は利用環境の権限に従います。研究判断や形式証明を代行するものではありません。

## License

[MIT](LICENSE) · v0.6.1
