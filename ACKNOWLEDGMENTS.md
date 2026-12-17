# Acknowledgments and selected references / 謝辞と主な参考資料

[English README](README.md) · [日本語 README](README.ja.md)

## Adapted materials / 改変して取り込んだもの

- [MaryCache — imozuru](https://github.com/MaryCache/imozuru/tree/e9088064ea1ad4bd714d65791c9619a1a856e14b/skills/imozuru): literature search, citation tracing, retrieval, and bibliography tools. 文献の検索・引用追跡・取得・書誌作成に使用しています。[Changes / 変更点](cylpeng/literature/vendor/imozuru/UPSTREAM.md) · [MIT](cylpeng/literature/vendor/imozuru/LICENSE)
- [scientific-writing 0.6.0](cylpeng/writing/README.md) — Issei Matsuzoe and Hermes Agent. The writing guides, templates, and local checks build on this earlier skill. 執筆ガイド、ひな形、原稿を点検するツールの基になったスキルです。[MIT](LICENSE)

## Design references / 設計で参考にした資料

### From figures to prose / 図表から論文へ

- [Joe Wolfe](https://www.phys.unsw.edu.au/~jw/paper.html) · [Mensh & Kording, rules 4 and 7](https://doi.org/10.1371/journal.pcbi.1005619) — Start with figures and connect the findings into an argument. 図表を起点に、各結果が次の問いにどうつながるかを考えます。
- [Elliott, physics writing lecture](https://courses.physics.illinois.edu/phys598PEN/sp2016/lectures/GettingStarted_Spring2016_wSLC.pdf) · [Purdue OWL, reverse outlining](https://owl.purdue.edu/owl/general_writing/the_writing_process/reverse_outlining.html) — Plan in full sentences and check what each paragraph actually does. [構成案](cylpeng/writing/outline.md)を一文ずつ作り、執筆後も段落ごとの役割を確認します。
- [Claus Wilke](https://clauswilke.com/blog/2013/09/26/writing-paragraphs-that-make-sensethe-topic-and-the-stress-position/) — Where emphasis falls in a sentence. 読者に何を印象づけたいかを考え、文末に置く情報を選びます。
- [K-Dense](https://github.com/K-Dense-AI/scientific-agent-skills/blob/157fc7be3a4b6784821be0b58fa19d69b26990e0/skills/scientific-writing/SKILL.md) · [Orchestra Research](https://github.com/Orchestra-Research/AI-Research-SKILLs/blob/773a52944ba4747a18bd4ae9ade53fff041adcbc/20-ml-paper-writing/ml-paper-writing/SKILL.md) · [Hoemr](https://github.com/Hoemr/ml-paper-writing/blob/c7fb983706c84a78fff48fe2c624b6aa14f17e54/references/writing-principles.md) — We compared how writing skills organize evidence, frame a contribution, and handle defensive prose. 根拠の整理、研究の貢献の伝え方、過剰な留保の扱いを比較しました。[Paper guide / 執筆ガイド](cylpeng/writing/references/paper.md)

### Physics papers read for structure / 本文・手法・付録の書き分けを調べた例

- [Jandura & Pupillo](https://arxiv.org/abs/2202.00903), §3.2 and Appendix B · [Goerz et al.](https://arxiv.org/abs/1103.6050), §II.2 and Appendix A — Compare the main result with the numerical detail behind it. 最適制御の結果と、その裏付けとなる計算の詳細を読み比べました。
- [Evered et al.](https://arxiv.org/abs/2304.05420), Fig. 1c and Methods · [van Leent et al.](https://arxiv.org/abs/2111.15526), long-distance measurements and Methods — How the main text reports performance while Methods explains calibration or modelling. 性能を伝える本文と、校正やモデルを説明する手法の節を比較しました。

### Checking the checks / 検証方法とスキル改善

- [SymPy assumptions](https://docs.sympy.org/latest/guides/assumptions.html) · [NumPy allclose](https://numpy.org/doc/stable/reference/generated/numpy.allclose.html) — When symbolic or numerical agreement can mislead. 式変形の前提と数値の許容誤差を[検証](cylpeng/verification/README.md)する際の参照先です。
- [Poteto — pstack](https://github.com/cursor/plugins/blob/f99500fad55ea7f3fd1e54fc392364c0762321bc/pstack/skills/correct/SKILL.md#L17-L26) · [Matt Pocock — retro](https://github.com/mattpocock/skills/blob/665a2d04a818b88e57e5f535f958794134857c25/skills/engineering/retro/SKILL.md#L13-L25) — Diagnose recurring errors and test a fix against the original failure. 規則を増やす前に、失敗が起きた条件を特定して[修正を検証](development/improve.md)します。
- [Anthropic — skill-creator](https://github.com/anthropics/skills/blob/c82f95bc9d46711013adb11f692bcd915f559ce0/skills/skill-creator/SKILL.md#L169-L186) — Compare against a frozen earlier version. [変更前後を比較](development/evaluate.md)するために旧版を固定します。

## Related research / 関連研究

[Scientific Agent Skills](https://arxiv.org/abs/2609.00065) describes a research skill library. [SkillsBench](https://arxiv.org/abs/2602.12670) evaluates agents with and without skills. These papers provide context, not evidence of Cylpeng’s performance. Cylpeng 自体の比較例は [Sol 6.2](examples/sol.md) と [Physics manuscript drafting](tests/writing/paper.md) に、試験条件やうまくいかなかった例とともに掲載しています。
