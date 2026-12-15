# Literature tools adapted from imozuru

Copyright (c) 2026 MaryCache. [MIT license](LICENSE). Distribute this notice and the complete license with copies or substantial portions, including a standalone skill installation. The Cylpeng copyright notice does not replace MaryCache's.

Source: [MaryCache/imozuru](https://github.com/MaryCache/imozuru/tree/e9088064ea1ad4bd714d65791c9619a1a856e14b/skills/imozuru), commit `e9088064ea1ad4bd714d65791c9619a1a856e14b`. The [upstream skill license](https://github.com/MaryCache/imozuru/blob/e9088064ea1ad4bd714d65791c9619a1a856e14b/skills/imozuru/LICENSE) and the repository license at this revision are identical. No upstream installation is required.

| Adapted module | Upstream SHA-256 | Retained use |
|---|---|---|
| [scholar.py](https://github.com/MaryCache/imozuru/blob/e9088064ea1ad4bd714d65791c9619a1a856e14b/skills/imozuru/scripts/scholar.py) | `c28da3608a8fbc25aba65a0487b1ef642e1120e55f14c59839484c1a1586f646` | Crossref, OpenAlex, arXiv and Semantic Scholar search, candidate clustering and storage |
| [chain.py](https://github.com/MaryCache/imozuru/blob/e9088064ea1ad4bd714d65791c9619a1a856e14b/skills/imozuru/scripts/chain.py) | `42b09caf348fea716ae750faa8fb95d680f80685b84443a310e4d3b65fad8b0a` | OpenAlex work resolution and citation metadata |
| [fetch.py](https://github.com/MaryCache/imozuru/blob/e9088064ea1ad4bd714d65791c9619a1a856e14b/skills/imozuru/scripts/fetch.py) | `8a3c8ce30fef10b410075f4562edeb0a713099aff8dc4ecc603c25008c1f0714` | Public document retrieval, content checks, PDF text and HTML extraction |
| [biblio.py](https://github.com/MaryCache/imozuru/blob/e9088064ea1ad4bd714d65791c9619a1a856e14b/skills/imozuru/scripts/biblio.py) | `8f2b7d14ee568e72d15f575b47f97f71ea30b3f218de5bbc5bc359cac7ab9ec5` | Candidate keys, BibTeX and RIS formatting |
| [_core.py](https://github.com/MaryCache/imozuru/blob/e9088064ea1ad4bd714d65791c9619a1a856e14b/skills/imozuru/scripts/_core.py) | `d8d4ff49caee47b5f5b5963429b99918a319bdb7a90ae3eb3edeef5d097153cd` | URL and identity checks, redaction, locking and local storage |

These are edited extracts, not an unmodified checkout. The package uses relative imports and [Cylpeng's CLI](../../papers.py). We removed upstream CLIs, credential and contact options, environment overrides for private addresses, mock endpoints, other databases and unrelated workflows. The local profile preserves DOI suffix punctuation, records versioned arXiv links separately, recognizes provider errors, and requires explicit journal metadata for article exports. Abstracts stay out of exports. PDF extraction runs Python in isolated mode and uses `LAParams(boxes_flow=None)` with pdfminer.six to avoid object-ID tie breaks in layout grouping. Internal comments and some diagnostic strings remain in Japanese.

For updates, check the license and source hashes at the new revision, review changes to these functions and their dependencies, and run the offline tests and a public-document smoke test. Do not overwrite the adapted modules with an upstream directory. The MIT notice covers software, not retrieved papers, database content or third-party programs. No papers, API keys or external executables are distributed here.
