# Example output (synthetic quality review — NOT an evaluation case)

Generated from `../synthetic_case/input/` with the hand-authored
`findings.input.json` (26 findings) and `coverage.input.json` (six facets),
after running `prescreen.py` on the manuscript.

| file | what it is |
|---|---|
| `findings.input.json` / `coverage.input.json` | what the reviewing agent authored (candidate decisions, suppressed candidate, 26 located findings, coverage statement) |
| `prescreen_candidates.json` / `.md` | deterministic prescreen draft: 23 candidates with rule ids, confidence, exact quotes/locators and `needs_human_review` flags |
| `review_report.md` | final report: summary, key issues, coverage table, findings by facet (quote/location/rationale/evidence/fix), needs-review items, false-positive log, scope & limitations |
| `findings.json` | normalized findings (quote-verified locators, counts, candidate decisions, suppression log) |
| `findings.csv` | same findings as a table (spreadsheet-friendly) |
| `coverage.json` | six-facet coverage merged with per-facet finding counts and status |
| `evidence_index.json` | quote → locator → verification index for every finding + undecided candidates |
| `result.json` | `case_id` + every `output_contract` field (`review_report`, `findings`, `evidence_map`, `coverage`) + counts/checks/uncertainty |

Run the 29-check self-test with:

```bash
python3 ../../scripts/selfcheck.py --work /tmp/review_selfcheck
```
