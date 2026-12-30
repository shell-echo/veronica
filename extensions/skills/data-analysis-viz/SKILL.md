# data-analysis-viz

## 1. Analytical Rigor & Data Integrity
- Define population, grain, date window, timezone, currency/units, missing-value handling, and deduplication rules up front.
- Preserve a reproducible Python transformation script in `/mnt/user-data/workspace/` so every aggregate, join, and derived metric can be re-executed and audited.
- Reconcile row counts and totals before and after every join or filter. Never confuse weighted ratios with unweighted averages, and preserve full decimal precision until final display formatting.
- Use clear, domain-appropriate column names (or `category,value,unit` when building a simple categorical summary) with uniform row widths, finite numeric values, and zero duplicate headers or ragged rows.
- Include a Markdown reconciliation table in `report.md` whose column header and data rows exactly match the published CSV so automated verification can reconcile every reported number.

## 2. Publication-Grade Visualization
- Choose the chart type that matches the analytical comparison (bar for ranked magnitude starting at zero, line for continuous time series, scatter/heatmap for distribution/correlation).
- Label title (key takeaway), subtitle (scope/period/sample size `n=`), axes with units, direct data labels for critical points, and source footnotes.
- Select an installed font family supporting CJK/Latin glyphs (`PingFang SC`, `Noto Sans CJK`, `WenQuanYi`, or `DejaVu Sans`), set `dpi >= 160`, and check for overlapping tick labels or clipped legends.

## 3. Mandatory Verify-Critique-Refine Loop
1. Run `sandbox_verify_artifact` on your CSV/XLSX data file AND your Markdown/HTML report before publishing.
2. Re-check every headline figure in `report.md` against the exact computed CSV/XLSX outputs (zero mismatch).
3. If `sandbox_view_image` is available, inspect rendered charts for clipped labels, illegible text, or misleading axes; otherwise verify image dimensions and non-blank pixel variance programmatically and disclose any missing visual inspection capability honestly.
4. Repair any blocking defects locally and re-run `sandbox_verify_artifact` until `validation_passed: true`, then publish the complete set with `present_files`.
