# deep-research

## 1. Research Framing & Evidence Hierarchy
- Explicitly define the decision question, target date range, geography, scope, and audience before synthesizing evidence.
- Separate primary records (official filings, primary benchmarks, direct specifications), independent corroborations, and analytical estimates.
- Record publication date, retrieval date, and originating entity for every key claim. Compare like periods, currencies, and definitions; when sources disagree, report both figures alongside the definitional cause of divergence.
- Trace secondary quotes back to the primary source whenever reachable. Never invent URLs, publication dates, statistics, or quotes.

## 2. Decision-First Report Structure
- Lead with an Executive Summary stating the concrete recommendation, key supporting metrics, strongest counterargument, and what new evidence would reverse the conclusion.
- Organize Evidence into scannable thematic sections with comparison tables where appropriate, followed by explicit Limitations / Unresolved Gaps and a complete Sources register.
- Cite registered identifiers in square brackets (`[s1]`, `[s2]`) immediately adjacent to factual and numerical claims, and map every cited identifier 1-to-1 in `sources.json` (`source_id`, `title`, `url`).

## 3. Mandatory Verify-Critique-Refine Loop
1. Run `sandbox_verify_artifact` on both `report.md` and `sources.json` to catch unclosed code fences, placeholder residue (`TODO`/`TBD`), malformed JSON, and unregistered citation IDs.
2. Cross-verify that every numerical claim in the Executive Summary matches the body tables and cited source records.
3. Repair every blocking defect and re-verify until `validation_passed: true` before publishing the complete set via `present_files`.
