# ppt-generation

## 1. Narrative Arc & Executive Slide Design
- Start from the audience decision. Give every content slide an assertion headline (the takeaway, not just a topic label) so reading slide titles alone tells the full story.
- Dedicate each slide to one central idea, visual comparison, or structured framework (2–3 balanced columns, KPI callout strip, chart + synthesis, or clean table). Keep body text concise (`<= 120–150` words per slide) with generous whitespace and consistent margins.
- Use native editable shapes/text (`python-pptx`), a verifiable title element on every slide (standard title placeholder, shape named `Title`/`Heading`, or prominent top-band `>= 18pt` headline / `>= 22pt` cover title), legible typography (`>= 12pt` body, `>= 10pt` footnotes, clear title/body contrast), consistent color tokens, and source/date notes on data slides.

## 2. Zero Layout Defects & Data Integrity
- Compute explicit non-overlapping EMU coordinates for every text frame, chart, table, and callout card—never stack two text boxes on top of each other or push content past the slide canvas edge.
- Reconcile every number shown on slides against the underlying spreadsheet or source data; keep units and time periods consistent across the entire deck.

## 3. Mandatory Verify-Critique-Refine Loop
1. Run `sandbox_verify_artifact` (with `render_check: true` when the `office` slot is available) on the `.pptx` deliverable to deterministically check slide count, empty slides, placeholder residue, tiny fonts, canvas overflow, and EMU text-shape overlaps.
2. When generating `preview.png` (and optional contact sheets), render the exported PDF via `soffice` + `pdftoppm` (`1280px` long edge) in the `office` slot and inspect rendered pages via `sandbox_view_image` when available; disclose any unavailable visual inspection capability honestly.
3. Patch every blocking geometric or content defect in the generator script, regenerate, and re-run `sandbox_verify_artifact` until `validation_passed: true` before publishing via `present_files`.
