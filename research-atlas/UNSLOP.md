# Research Atlas refinement

Uses the Unslop workflow by [Damir Sokolovsky (@heydamir)](https://heydamir.design/unslop), licensed CC BY 4.0. The user approved this direction before visual editing.

## Direction

- **Product:** a research workspace for exploring ACSAC papers.
- **Character:** precise, quiet, scholarly.
- **World:** the portfolio's Manrope type, rose accent, and neutral light/dark palette.
- **Moments:** a leading chart in each view, with color used to distinguish data.
- **Signature:** a clear selection summary shared by charts and paper results.

## Source audit

- `pageCopy` used large promotional two-line headings for an operating tool.
- `.grid` gave every chart panel equal visual weight, obscuring the primary task.
- Cloud words used ten colors without a corresponding categorical meaning.
- Captions, legend items, and paper metadata used dense small text.
- Header links squeezed into a horizontal strip on narrow screens.
- Counts, tags, and navigation controls all competed through rounded colored surfaces.
- Spacing and type weights varied across sibling components.
- `data-theme` was shared by root color mode and semantic theme filters. Actual clicks could set the filter to `NaN`, producing no results.
- Navigation changed scope implicitly; changing focus could unexpectedly leave the current view.
- Theme representatives came from the complete corpus even when a smaller collection was selected.

The existing portfolio palette, typeface, real data, and glass navigation were worth preserving. This is a full-site refinement within that identity, not a replacement brand.

## Nine passes

1. **Spacing:** consolidated control heights, section spacing, panel padding, and list-row rhythm around a 4px scale. Related elements now share dimensions.
2. **Color:** retained the rose/plum identity and neutral surfaces. Removed decorative cloud colors; semantic-map colors still identify actual themes. Glass is confined to navigation.
3. **Icons:** retained the flat brand mark and one 18px control-icon treatment; the mobile menu uses the same stroke and text color roles.
4. **Copy:** replaced promotional headlines with names of the current research view. Shortened search labels and chart headings while retaining the analytical explanations and evidence.
5. **Type:** reduced heading weight and scale, increased caption readability, and standardized tabular counts. Existing Manrope remains the interface family.
6. **Layout:** retained views and section order; made the leading chart wider than its secondary panel. Added a collapsible menu for narrow screens and maintained readable mobile reading order.
7. **Details:** counts are plain metadata; controls use a consistent radius. The co-occurrence matrix is now a semantic HTML table with native keyboard-operable cell buttons rather than tiny SVG labels.
8. **Visuals:** the charts and actual paper content carry the visual identity. No generated or decorative hero imagery was needed, and no image-generation prompt was used.
9. **Motion:** removed repeated page-arrival animation and radius animation. Feedback uses short color/surface transitions and honors reduced motion.

## Filtering behavior

Color mode stays in `data-theme`; semantic actions use `data-theme-id` and `data-topic-id`. Selection actions validate numeric IDs, including topic zero and outlier topic minus one.

Cluster filters also validate existing state before selecting papers. Non-numeric, non-finite, and unknown theme/topic IDs are cleared automatically, preventing a `Theme NaN` chip from hiding the collection. Malformed action attributes, including empty values that JavaScript would otherwise coerce to zero, are ignored.

The light/dark control now runs independently of the analysis module. Its sun/moon icon, action label, tooltip, and browser chrome color follow the applied palette. Valid saved preferences apply before the stylesheet loads; system changes apply only without a manual choice. The report uses the same preference. A manual choice also lasts for the current page when browser storage is unavailable.

Explicit filters intersect with the current view's scope. The Agentic AI view remains within its 52-paper cohort; Agentic AI security remains within its 40-paper cohort. Changing focus does not navigate away. Opening the matching paper list carries the view cohort; selecting the Papers navigation item opens the general paper index with explicit filters retained.

Reset clears selection, context, pagination, and pending search work. Search normalizes whitespace, diacritics, and hyphens, and includes canonical keywords and concepts. Theme counts respect the selected collection. At the user’s subsequent request, the data-audit view, paper-detail controls, and source hyperlinks were removed. Later, the user requested removing Research agenda and Papers views, paper listings and titles, and tag badges. Those are removed from all views and the standalone report; applied filters use plain text clear controls.

## Verification

The reproduced color-mode regression failed before the fix and passes afterward. Simulated DOM checks cover actual click propagation, focus changes, view boundaries, same-page navigation, zero and negative topic IDs, resets, search normalization, menu state, and absence of removed agenda, paper lists, tags, and audit/detail/source controls. The checks run at both loopback and `https://sakunah.com/acsac26/` base URLs. Seven source-integrity tests continue to pass.

The browser-access host was unavailable. No new desktop/mobile screenshots or real-browser accessibility verdict is claimed. CSS structure, contrast tokens, semantic controls, and DOM behavior were checked; real-browser visual verification remains a limit.
