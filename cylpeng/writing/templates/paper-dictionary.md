# Checking terms, symbols and equations across a paper

Check every time. Create a dictionary only when needed. If alternate names for the same concept accumulate in the text or you revise sections separately, maintain a single table alongside the paper. If a glossary already exists, treat it as the reference; otherwise, use either this table or the [fictitious YAML example](paper-dictionary.yml). Generated HTML is a point-in-time review snapshot; do not edit it. Do not assume that a term absent from the dictionary represents a new concept.

## Read the manuscript first

1. Across everything readable in the target version—abstract, main text, equations, figures and tables (axes, legends, captions), and appendices—collect first occurrences and recurrences. Group by physical definition first, then check both directions: alternate names for the same concept, and different meanings of the same name or symbol. Do not overlook unlisted spellings, hyphens, singular/plural forms, abbreviations, or TeX macros. Do not merge search results by stripping differences in letter case, subscripts/superscripts, or boldface.
2. Trace both sides of defining equations—signs, coefficients, denominators, what subscripts attach to, units, and operator or time ordering—all the way to how they are named in the text and evaluated in figures. If an equation difference affects meaning, do not treat it as a notational variant; return to checking the definition. Distinguish original spellings from prior papers, section-local shorthands, bound summation indices, and distinct quantities. Check separately whether meaning can be reconstructed from a figure alone.
3. Report issues as "location and original phrase ↔ definition location / same meaning? / suggestion or question." Do not alter out-of-scope passages, even for obvious typos. Do not turn unapproved candidates into rules, and recheck affected entries whenever the manuscript version or a definition changes.

## Repeated checks with YAML

`paper` records the manuscript and version, `id` is unique per concept, and `kind` is term / symbol / equation. Record the physical meaning and distinctions in `meaning`, the definition location in `source`, and the scope and exceptions in `scope`. Set `status` to proposed before author approval, and approved only once confirmed. `preferred` is the headword form, `allowed` lists permitted forms, and `review` lists strings whose occurrences you want to inspect—it is neither a synonym list nor a ban list. Wrap TeX strings in single quotes. Discard the example values.

Use the [audit helper](../scripts/term_audit.py) only when local Python 3.10+ and PyYAML are available; otherwise check manually. From `cylpeng/writing`, run `python3 scripts/term_audit.py /path/paper.yml /path/main.tex /path/appendix.tex -o /path/review-new.html`. It reads only the specified UTF-8 files and writes a new HTML report listing definitions, candidate matches, locations (line and column), and surrounding context. Because the output contains unpublished text and filenames, store it in the same location and with the same permissions as the manuscript.

When comparing old and new captions, pass excerpts of identical scope and format with the same dictionary to `python3 scripts/term_audit.py paper.yml before.md after.md -o comparison.html`. The counts at the top of the output are totals across both files, and a single location is counted once per matching entry. To report by version, check each candidate's filename, location, and entry, distinguishing terms registered under multiple entries from expressions that need verification. Where an old-draft candidate disappears, reread the paraphrase to verify that the definition and comparison conditions remain intact; plain deletion also reduces the count.

Matching operates on single-line strings, sensitive to case and whitespace. It partially excludes alphanumeric boundaries and simple .tex comments and reference keys. Registering a shared form under separate entries makes it match under both. It does not evaluate line breaks, words inside images, unregistered forms, macro expansion, scope, or equation equivalence. Do not treat zero candidates as proof of consistency, and do not skip the manual reading above.

## Using only this table for short manuscripts
The examples in this template are fictitious. Maintain the actual table alongside the manuscript. If the manuscript already has a symbol table, reference it rather than duplicating the same information. You do not need to expand the dictionary on every revision.

|Term / Symbol|Physical meaning|Where it applies|Exceptions / Distinctions|Definition source (version, section, equation, etc.)|Status|
|---|---|---|---|---|---|
|Ω(t)|Drive amplitude of resonator B|Derivations involving only B, after declaring the shorthand at the start|In sections covering both A and B, use Ω_A(t), Ω_B(t)|Fictitious manuscript v1, single-resonator section, opening|Example: author confirmed|
|fractional shift|Ratio of frequency change to the reference frequency|Results paragraphs|The denominator is not the post-comparison frequency|Fictitious manuscript v1, frequency-shift defining equation|Example: awaiting author confirmation|

Do not apply an entry based on string match alone; verify its section, definition, and status. Do not introduce unconfirmed alternate names into the manuscript. Return contradictions to the author.
