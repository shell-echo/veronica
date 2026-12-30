# frontend-design

## 1. Visual Craft & Information Architecture
- Anchor the page around one clear user goal and a coherent reading order that works naturally from mobile (`390px`) to desktop (`1280px`).
- Define a purposeful visual system using CSS custom properties: clear typography scale, disciplined spacing grid, restrained high-contrast palette (`>= 4.5:1` for body text), and meaningful visual hierarchy.
- Use real domain data, authentic copy, crisp inline SVG diagrams/charts, and interactive controls with actual state transitions—never ship placeholder cards, fake lorem metrics, or dead buttons.

## 2. Self-Contained Engineering & Accessibility
- Write semantic HTML5 landmarks (`<header>`, `<main>`, `<section>`, `<nav>`, `<footer>`), descriptive `<title>`, accessible form labels, keyboard focus indicators, and clean `alt` attributes.
- Keep assets self-contained (inline CSS/JS/SVG or local sibling files) so the page renders reliably even without external CDN access; avoid unbundled external CDN dependencies that blank out offline.
- Guard all dynamic DOM state against null elements, runtime exceptions, and horizontal overflow (`scrollWidth <= clientWidth`).

## 3. Mandatory Verify-Critique-Refine Loop
1. Run `sandbox_verify_artifact` on the HTML deliverable to verify valid markup, `<title>`, non-empty content, zero placeholder residue, offline CDN independence, and clean inline JavaScript syntax (`node --check`).
2. When the `full` browser slot is available, open the page and inspect desktop (`1280px`) and narrow (`390px`) layouts plus console errors; repair any clipping, overlap, or script errors via targeted edits (`sandbox_str_replace` with `base_version`) rather than blind full rewrites.
3. Re-run `sandbox_verify_artifact` until `validation_passed: true`, then publish via `present_files`.
