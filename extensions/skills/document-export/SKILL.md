# document-export

## 1. Document Architecture & Typography
- Establish a clear reading hierarchy using semantic heading styles (`Heading 1`, `Heading 2`, `Heading 3`), consistent body typography, deliberate margins, and clean visual rhythm.
- Configure explicit document language and fallback fonts (including CJK fonts when non-Latin text is present), page numbers, running headers/footers, figure/table captions, and repeating header rows on multi-page tables.
- Keep headings attached to their following paragraph (`keep_with_next`) and prevent orphaned table rows or split callout boxes across page breaks.
- Write substantive, decision-ready prose—never ship placeholder sections (`TODO`, `TBD`, `Lorem ipsum`), empty table shells, or raw JSON dumps.

## 2. Structure & Visual Completeness
- Start with an Executive Summary / Purpose section, followed by well-structured Findings / Analysis with clean tables or embedded high-DPI figures, actionable Recommendations, and References.
- Preserve the editable native source (`.docx`) alongside any rendered `.pdf` export when both are requested.

## 3. Mandatory Verify-Critique-Refine Loop
1. Run `sandbox_verify_artifact` on the exported `.docx` (and `.pdf` if produced) to verify archive integrity, non-empty content, zero placeholder residue, and table completeness.
2. When the `office` slot (`soffice` + `pdftoppm`) is available, render representative pages (cover, longest table, final page) and verify page count and visual layout; if rendering or visual inspection is unavailable, disclose that boundary honestly.
3. Fix all blocking defects locally via script patch and re-verify until `validation_passed: true` before calling `present_files`.
