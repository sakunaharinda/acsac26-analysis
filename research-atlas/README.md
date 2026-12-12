# ACSAC Research Atlas

A static, interactive research explorer with a separate Python analysis pipeline and a standalone readable report. It inherits the portfolio's Manrope typography, rose/plum palette, light/dark themes, and liquid-glass navigation.

## Open locally

From the proceedings directory:

```sh
python3 research-atlas/serve.py
```

Visit http://127.0.0.1:8891. No analysis dependencies are needed to explore the precomputed app. The website shows aggregate analysis without paper listings or tag badges. The source CSV and analysis artifacts remain available for download.

The standalone analysis is `dist/report.html`, also linked from the app. Read `analysis/pipeline.py` for the analysis code; `analysis/audit.py` owns CSV reconciliation, `analysis/research.json` contains cited research synthesis, and `analysis/embed.py` owns cached embeddings. There is no `analysis.py`.

## Reproduce analysis

Use Python 3.12 from the original proceedings directory, retaining its `pdfs/`, `assets/data/data.js`, and preserved original CSV.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r research-atlas/requirements.txt
.venv/bin/python research-atlas/analysis/sources.py
.venv/bin/python research-atlas/analysis/extract_pdfs.py
.venv/bin/python research-atlas/analysis/pipeline.py
.venv/bin/python -m unittest discover -s research-atlas/tests -v
```

The first semantic run downloads `sentence-transformers/all-MiniLM-L6-v2`; weights and embeddings remain under `cache/`. Title/abstract chunks prevent truncating long documents. No API keys or cloud inference are required. PDF caches preserve per-page text and source hashes. Delete a specific PDF cache only when re-extraction is needed; source-content hashes invalidate changed PDFs automatically.

## Source audit

- All 213 original abstracts match the supplied PDFs after Unicode/formatting normalization.
- Two printed titles and two author entries required corrections; title-page images were visually checked.
- Conflicting publisher abstract variants were not substituted for PDF-backed content.
- Keywords come from 162 printed keyword sections and 34 labeled publisher fallbacks. Seventeen papers lack supplied keywords. Legacy inferred topic labels remain in their own field and do not enter source-keyword counts.
- The 24 remaining local PDFs are front/back matter rather than research papers.
- `../ACSAC_2026_Papers.original.csv` preserves the exact original. The corrected source CSV and `dist/data/papers-verified.csv` are identical.
- These checks establish fidelity to the supplied papers, not the truth of authors' research claims. Topic and cohort annotations remain interpretations.

## Analysis

Popularity counts distinct papers per term. Phrase-rule concepts may match background discussion and overlap; source-keyword counts use alias normalization. BERTopic compares three configurations and retains outliers. Ward clustering supplies broad semantic themes, with descriptive analyst labels reviewed from top phrases and representative papers. Original-space silhouettes and perturbation sensitivity are published; low separation cautions against treating clusters as definitive. An NMF baseline and full hierarchy are exported.

The agentic views also use the research workbook's scope, profiling basis, and enforcement/output categories. `analysis/research_taxonomy.json` records the source workbook fingerprint, inspected `Methodology & Threat Matrix!D4:F48` range, original values, normalized labels, and phrase rules. `analysis/research_categories.py` applies overlapping title/abstract coverage labels only within the existing LLM-agent cohort and retains exact matching evidence. “Both” expands to its component labels. These annotations include discussion and comparisons; they do not assert an implemented mechanism. Factual verification alone is not provenance. Only matching categories are assigned.

Research-category clouds and source-keyword clouds are separate modes, with independent filter fields and the same per-paper counting unit. Refresh only these annotations and exports without recomputing embeddings using `.venv/bin/python research-atlas/analysis/research_categories.py`. The full pipeline applies the same rules. CSV selection/topic exports include a separate Research categories column; the verified source CSV is preserved.

Agentic AI and security-of-agents are separate scopes with overlapping application/security roles. Other autonomous systems are separate from the LLM-agent cohort. The Agents of Chaos SoK's 98-source corpus and attack/safeguard counts are explicitly separate from conference statistics. Its July 2026 cutoff is retained.

The research agenda combines selected conference papers, nine primary online sources checked on 11 December 2026, and local research workbook/testbed inspection. External abstract-level checks and local limitations are explicit. No live testbed model calls or experiments were run.

## Outputs

- `dist/data/audit.json`: full before/after correction log and PDF exclusion accounting.
- `dist/data/atlas.json`: per-paper data, cluster assignments, concept matches, evidence passages, configurations, versions, and research notes.
- `dist/data/topics.csv`: paper-level topic/theme/scope export.
- `dist/data/hierarchy.json`: full Ward dendrogram.
- `dist/data/research.json`: source-linked research opportunities.
- `dist/assets/wordcloud-{all,agentic,security}.png`: deterministic source-keyword clouds generated with Python WordCloud and the inherited Manrope font.
- `dist/report.html`: readable standalone analysis with source links and a printable layout.

Browser word clouds recompute deterministic non-overlapping phrase layouts for current filters. All assets are self-hosted; the interface has no runtime CDN dependency. Native controls, keyboard-accessible charts, dialogs, empty states, responsive layouts, reduced motion, and opaque glass fallback are supported.

## Verification limits

Seven source-integrity tests and simulated DOM integration checks pass. The loopback server and PDF/source routes return HTTP 200. The browser-control host was unavailable during this session, so desktop/mobile screenshots, real-browser layout, and accessibility behavior remain unverified. DOM tests mock canvas metrics and native browser behavior and do not establish visual correctness.

## Interface regression checks

Install the development dependency with `npm install` inside `research-atlas`, then run `npm test` and `npm run test:hosted`. The simulated DOM suite covers actual click propagation (including the root color-theme collision), collection/focus intersections, view-scope boundaries, resets, numeric topic IDs, search normalization, menu state, and absence of removed paper lists, agenda views, tags, and source links. It does not replace a browser visual review. See [UNSLOP.md](UNSLOP.md) for the approved refinement and its verification limits.
