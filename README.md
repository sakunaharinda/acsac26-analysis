# ACSAC 2026 Research Atlas

An interactive analysis of 213 source-checked ACSAC 2026 main-conference and workshop papers, with topic clouds, BERTopic neighborhoods, hierarchical themes, and separate agentic AI and agent-security research views.

**Website:** https://sakunah.com/acsac26/

**Standalone report:** https://sakunah.com/acsac26/report.html

The app inherits the portfolio's Manrope typography, rose/plum palette, liquid-glass navigation, and light/dark themes. Its research agenda combines the conference papers, *Agents of Chaos*, selected online primary sources, and the author's provenance-aware governance research.

## Run locally

```sh
python3 research-atlas/serve.py
```

Open http://127.0.0.1:8891. The precomputed webapp requires only Python's standard library to serve; analysis dependencies are not needed for browsing.

## Repository contents

- `ACSAC_2026_Papers.csv`: corrected source data, including keyword provenance.
- `ACSAC_2026_Papers.original.csv`: preserved input before corrections.
- `research-atlas/analysis/`: reproducible Python analysis and cited research notes.
- `research-atlas/dist/`: complete self-contained static webapp and analysis exports.
- `research-atlas/tests/`: source-integrity and simulated DOM checks.
- `scripts/deploy_portfolio.py`: deploy the static app into the portfolio's `/acsac26/` directory.

Original proceedings PDFs/assets, local dependencies, extracted text, embedding weights, and caches are excluded from Git. Hosted source links use publisher DOIs. Local PDF viewing and full re-analysis require the original proceedings files; see [the detailed project instructions](research-atlas/README.md).

## Deploy to sakunah.com/acsac26

The domain is served by `sakunaharinda/sakunaharinda.github.io` on its `master` branch. This repository retains the analysis source; deployment copies only `research-atlas/dist/` into that repository's `acsac26/` directory.

With Git authentication configured for both repositories:

```sh
python3 scripts/deploy_portfolio.py --publish
```

Without `--publish`, the script prepares an isolated checkout and commit for inspection. It does not modify the existing portfolio checkout or the domain configuration. GitHub Pages publishes the portfolio commit using the existing site settings.

## Verification

All 213 original and cleaned abstracts were checked against local PDF text. Two printed titles and two author entries were corrected. Source-integrity tests and simulated DOM tests pass. The browser-control host was unavailable, so real-browser visual/accessibility checks remain unverified. Published data reflects the supplied documents; topic labels and research priorities remain analytical interpretations.
