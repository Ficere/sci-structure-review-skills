#!/usr/bin/env python3
"""build_report.py — validate the review and assemble deliverables:
review_report.md, findings.json, findings.csv, coverage.json,
evidence_index.json, result.json.  Prints FINALIZE PASS/FAIL.

Usage:
  python3 build_report.py --work /app/work --outdir /app/output --input /input \
      [--findings PATH] [--coverage PATH] [--case-json PATH] [--assign key=value ...]
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import doclib as dl  # noqa: E402
import validate_findings as vf  # noqa: E402

SKILL_VERSION = "manuscript-quality-review/1.0.0"
FACET_ORDER = vf.FACETS
SEV_ORDER = {"critical": 0, "major": 1, "minor": 2, "info": 3}
STATUS_ORDER = {"confirmed": 0, "needs_review": 1, "not_an_issue": 2}


def jload(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def find_case(case_json, work, inp):
    cands = [Path(case_json)] if case_json else []
    cands += [Path(inp) / "case.json", Path(inp) / "input" / "case.json"]
    for c in cands:
        if c.exists():
            try:
                obj = json.loads(c.read_text(encoding="utf-8"))
                if isinstance(obj, dict):
                    return obj, c
            except Exception:
                pass
    inv = jload(Path(work) / "case_inventory.json", {}) or {}
    if inv:
        return {"case_id": inv.get("case_id"), "output_contract": inv.get("output_contract") or {}}, Path(work) / "case_inventory.json"
    return {}, None


def map_contract_key(key, deliverables, case_id):
    k = (key or "").strip().lower()
    if k == "case_id":
        return case_id
    if any(x in k for x in ("finding", "issue", "problem", "defect", "list", "csv")):
        return deliverables.get("findings_csv") if "csv" in k else deliverables.get("findings")
    if any(x in k for x in ("evidence", "source", "quote", "locator", "trace", "anchor")):
        return deliverables.get("evidence_index")
    if any(x in k for x in ("coverage", "checklist", "facet", "matrix", "checked")):
        return deliverables.get("coverage")
    if any(x in k for x in ("report", "review", "deliverable", "output", "summary", "severity")):
        return deliverables.get("review_report")
    return deliverables.get("review_report")


def loc_text(loc):
    loc = loc or {}
    if loc.get("paragraph_id"):
        s = f"§{loc.get('section') or '?'} · {loc.get('paragraph_id')} · L{loc.get('line_start')}–{loc.get('line_end')}"
        if loc.get("sentence_id"):
            s += f" · {loc['sentence_id']}"
        return s
    if loc.get("section") or loc.get("note"):
        return f"§{loc.get('section') or '?'}" + (f" · {loc['note']}" if loc.get("note") else "")
    return "no locator"


def finding_block(f):
    loc = f.get("locator") or {}
    out = [f"### {f['id']} · {f['severity']} · {f['status']} — {f['title']}", ""]
    out.append(f"- **Facet / check:** `{f['facet']}` / `{f.get('check_item', '-')}`")
    out.append(f"- **Type:** `{f['type']}`")
    out.append(f"- **Location:** {loc_text(loc)}")
    if f.get("absent") or not dl.normalize_ws(f.get("quote", "")):
        out.append("- **Quote:** *(absence finding — no direct sentence; see location note)*")
    else:
        q = dl.normalize_ws(f["quote"])
        out.append(f"- **Quote:** > {q}")
    out.append(f"- **Why it is an issue:** {f.get('rationale', '')}")
    ev = f.get("evidence")
    out.append(f"- **Evidence / checked what:** {ev if isinstance(ev, str) else json.dumps(ev, ensure_ascii=False)}")
    if f.get("suggested_fix"):
        out.append(f"- **Suggested action:** {f['suggested_fix']}")
    meta = f"- **Meta:** confidence={f.get('confidence') or 'n/a'} · needs_human_review={bool(f.get('needs_human_review'))}"
    if f.get("source_candidate"):
        meta += f" · prescreen={f['source_candidate']}"
    out.append(meta)
    out.append("")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--outdir", default="/app/output")
    ap.add_argument("--input", default="/input")
    ap.add_argument("--findings", default=None)
    ap.add_argument("--coverage", default=None)
    ap.add_argument("--case-json", default=None)
    ap.add_argument("--assign", action="append", default=[])
    args = ap.parse_args()
    work = Path(args.work)
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    res = vf.validate(work, args.findings, args.coverage)
    errors = list(res["errors"])
    warnings = list(res["warnings"])
    findings = res.get("findings", [])
    coverage = res.get("coverage", {})
    counts = res.get("counts", {})
    prescreen = res.get("prescreen", {}) or {}
    decisions = res.get("decisions", {})
    suppressed = res.get("suppressed", [])
    index = jload(work / "manuscript_index.json", {}) or {}
    section_map = jload(work / "section_map.json", {}) or {}
    ms_file = index.get("source") or (jload(work / "case_inventory.json", {}) or {}).get("manuscript_path") or "manuscript"
    ms_sha = index.get("source_sha256") or index.get("sha256") or ""
    gen_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    # ---- findings.json / csv / evidence index / coverage ------------------
    norm_findings = res.get("findings", [])
    by_facet_counts = counts.get("by_facet", {})
    findings_doc = {
        "schema_version": "1.0",
        "skill": SKILL_VERSION,
        "manuscript": {"source": ms_file, "sha256": ms_sha, "counts": index.get("counts", {}),
                       "sections_present": sorted(set(coverage.keys())) and sorted(
                           {s.get("section") for s in index.get("sections", [])})},
        "review_scope": "Six-facet manuscript quality review: fact verification / internal consistency, citation "
                        "support, methods & design, statistical reporting, argument chain & logic, academic "
                        "compliance & publishability.",
        "counts": counts,
        "findings": norm_findings,
        "coverage": coverage,
        "candidate_decisions": decisions,
        "suppressed": suppressed,
        "prescreen_candidates": len(prescreen.get("candidates", [])),
        "generated_at": gen_at,
    }
    (outdir / "findings.json").write_text(json.dumps(findings_doc, ensure_ascii=False, indent=2), encoding="utf-8")

    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "facet", "check_item", "type", "severity", "status", "title", "paragraph_id", "section",
                "line_start", "line_end", "sentence_id", "quote", "rationale", "evidence", "suggested_fix",
                "confidence", "needs_human_review", "source_candidate", "absent"])
    for f in sorted(norm_findings, key=lambda x: (FACET_ORDER.index(x["facet"]) if x["facet"] in FACET_ORDER else 99,
                                                  SEV_ORDER.get(x["severity"], 9),
                                                  STATUS_ORDER.get(x["status"], 9), x["id"])):
        loc = f.get("locator") or {}
        w.writerow([f["id"], f["facet"], f.get("check_item", ""), f["type"], f["severity"], f["status"], f["title"],
                    loc.get("paragraph_id", ""), loc.get("section", ""), loc.get("line_start", ""), loc.get("line_end", ""),
                    loc.get("sentence_id", ""), f.get("quote", ""), f.get("rationale", ""),
                    f.get("evidence") if isinstance(f.get("evidence"), str) else json.dumps(f.get("evidence"), ensure_ascii=False),
                    f.get("suggested_fix", ""), f.get("confidence", ""), bool(f.get("needs_human_review")),
                    f.get("source_candidate", ""), bool(f.get("absent"))])
    (outdir / "findings.csv").write_text(buf.getvalue(), encoding="utf-8")

    cov_doc = {"schema_version": "1.0", "skill": SKILL_VERSION,
               "manuscript_sha256": ms_sha, "counts": counts, "facets": coverage,
               "all_facets_checked": counts.get("facets_checked") == len(FACET_ORDER),
               "generated_at": gen_at}
    (outdir / "coverage.json").write_text(json.dumps(cov_doc, ensure_ascii=False, indent=2), encoding="utf-8")

    evidence_index = {
        "manuscript": {"source": ms_file, "sha256": ms_sha, "counts": index.get("counts", {}),
                       "sections": {s.get("section"): {"line_start": s.get("line_start"), "line_end": s.get("line_end"),
                                                       "paragraphs": s.get("paragraphs")}
                                    for s in index.get("sections", [])}},
        "findings": [{"id": f["id"], "facet": f["facet"], "status": f["status"], "severity": f["severity"],
                      "quote": f.get("quote", ""), "locator": f.get("locator"),
                      "quote_verified": (f.get("locator") or {}).get("quote_verified"),
                      "evidence": f.get("evidence"), "source_candidate": f.get("source_candidate"),
                      "needs_human_review": bool(f.get("needs_human_review"))}
                     for f in norm_findings],
        "undecided_candidates": [c["id"] for c in prescreen.get("candidates", []) if c["id"] not in decisions],
        "suppressed": suppressed,
        "rule": "every finding quote must be a verbatim (whitespace-normalised) substring of the manuscript and reside "
                "in the stated paragraph/line range; absence findings have no quote and must state where content is missing",
    }
    (outdir / "evidence_index.json").write_text(json.dumps(evidence_index, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---- review_report.md -------------------------------------------------
    title = ""
    for line in (dl.read_text(work / "manuscript.md") or "").splitlines():
        if line.strip().startswith("# "):
            title = line.strip().lstrip("#").strip()
            break
    title = title or str(ms_file)
    confirmed = [f for f in norm_findings if f["status"] == "confirmed"]
    needs_review = [f for f in norm_findings if f["status"] == "needs_review"]
    not_an_issue = [f for f in norm_findings if f["status"] == "not_an_issue"]
    conf_sorted = sorted(confirmed, key=lambda x: (SEV_ORDER.get(x["severity"], 9), x["id"]))
    L = [f"# Manuscript quality review — {title}", "",
         f"- **Manuscript:** `{ms_file}` · sha256 `{ms_sha[:16]}` · {index.get('counts', {}).get('words', '?')} words · "
         f"{index.get('counts', {}).get('paragraphs', '?')} paragraphs · {index.get('counts', {}).get('sentences', '?')} sentences",
         f"- **Sections present:** {', '.join(sorted({s.get('section') for s in index.get('sections', [])})) or 'unknown'}",
         f"- **Sections missing (core):** {', '.join(section_map.get('missing_core', [])) or 'none'} · "
         f"**missing compliance sections:** {', '.join(section_map.get('missing_compliance', [])) or 'none'}",
         f"- **Scope:** {findings_doc['review_scope']}",
         f"- **Review IDs:** F-prefixed findings in `findings.json`; locators use paragraph ids (`P001`…), section, "
         f"line range and sentence id from `manuscript_index.json`.",
         "", "> Scope and honesty note: this review is based only on the supplied manuscript text and any input files. "
         "Cited works' full texts, raw data, figures and analysis code were not supplied to this run, so citation-claim "
         "mismatches and numerical discrepancies that need those sources are marked `needs_review`, not asserted as "
         "facts. Absence findings (missing statements/sections) have no quote and point to where content is missing. "
         "`not_an_issue` rows record checks that were performed and found acceptable.", "",
         "## Summary", "",
         f"- **Findings total:** {counts.get('findings_total', 0)} · **confirmed:** {counts.get('confirmed', 0)} · "
         f"**needs_review:** {counts.get('needs_review', 0)} · **not_an_issue:** {counts.get('not_an_issue', 0)}",
         f"- **By severity (all findings):** " + " · ".join(f"{k}: {v}" for k, v in counts.get("by_severity", {}).items()),
         f"- **Prescreen candidates:** {counts.get('candidates_total', 0)} · decisions recorded: "
         f"{counts.get('decisions_recorded', 0)} · " + " ".join(f"{k}={v}" for k, v in counts.get("decisions", {}).items()),
         f"- **Facets checked:** {counts.get('facets_checked', 0)}/{len(FACET_ORDER)}", ""]
    L += ["### Key confirmed issues (highest severity first)", ""]
    if conf_sorted:
        for f in conf_sorted:
            loc = f.get("locator") or {}
            L.append(f"- **{f['id']} [{f['severity']} · {f['facet']}]** {f['title']} — {loc_text(loc)}")
    else:
        L.append("- No confirmed issues were recorded.")
    L += ["", "## Coverage of required checks", "",
          "| Facet | Checked | Confirmed | Needs review | Findings | Status | Scope / notes |",
          "|---|---|---|---|---|---|---|"]
    for facet in FACET_ORDER:
        c = coverage.get(facet, {})
        sc = (c.get("scope") or "").replace("|", "/")
        if not c.get("checked") and c.get("not_checked_reason"):
            sc += f" — NOT CHECKED: {c.get('not_checked_reason')}"
        L.append(f"| {facet} | {'yes' if c.get('checked') else 'no'} | {c.get('confirmed', 0)} | "
                 f"{c.get('needs_review', 0)} | {c.get('findings_total', 0)} | {c.get('status', '-')} | {sc[:200]} |")
    L += ["", "## Findings by facet", ""]
    for facet in FACET_ORDER:
        L.append(f"### {facet} — {vf.FACET_LABEL[facet]}")
        L.append("")
        c = coverage.get(facet, {})
        L.append(f"*Checked: {'yes' if c.get('checked') else 'no'} · scope: {c.get('scope') or '—'}*")
        if not c.get("checked"):
            L.append("")
            L.append(f"**Not checked:** {c.get('not_checked_reason') or 'reason not given'}")
        L.append("")
        fs = sorted([f for f in norm_findings if f["facet"] == facet],
                    key=lambda x: (STATUS_ORDER.get(x["status"], 9), SEV_ORDER.get(x["severity"], 9), x["id"]))
        if not fs:
            L.append("- No findings recorded for this facet.")
            L.append("")
        for f in fs:
            L += finding_block(f)
    L += ["## Items marked needs_review / open questions", ""]
    if needs_review:
        for f in sorted(needs_review, key=lambda x: (SEV_ORDER.get(x["severity"], 9), x["id"])):
            L.append(f"- **{f['id']} [{f['severity']} · {f['facet']}]** {f['title']} — {loc_text(f.get('locator'))}. "
                     f"How to resolve: {f.get('suggested_fix') or 'check against the indicated source'}")
    else:
        L.append("- None.")
    L += ["", "## False-positive control", "",
          f"- Prescreen candidates reviewed: {counts.get('decisions_recorded', 0)}/{counts.get('candidates_total', 0)} "
          f"with decisions recorded (" + ", ".join(f"{k}: {v}" for k, v in counts.get("decisions", {}).items()) + ").",
          f"- Candidates rejected or suppressed: {counts.get('decisions', {}).get('rejected', 0)} rejected, "
          f"{len(suppressed)} suppressed.", ""]
    if decisions:
        L.append("| Candidate | Decision | Note |")
        L.append("|---|---|---|")
        for cid, dec in sorted(decisions.items()):
            note = ""
            for sp in suppressed:
                if isinstance(sp, dict) and sp.get("candidate_id") == cid:
                    note = str(sp.get("reason") or "")
            L.append(f"| {cid} | {dec} | {note.replace('|', '/')[:160]} |")
        L.append("")
    undecided = evidence_index["undecided_candidates"]
    if undecided:
        L.append(f"- **Undecided candidates (review before submission):** {', '.join(undecided)}")
        L.append("")
    if suppressed:
        L += ["### Suppression log", ""]
        for sp in suppressed:
            if isinstance(sp, dict):
                L.append(f"- `{sp.get('candidate_id') or sp.get('id') or '—'}`: {sp.get('reason', '')}")
        L.append("")
    L += ["## Items checked and found acceptable (not_an_issue)", ""]
    if not_an_issue:
        for f in not_an_issue:
            L.append(f"- **{f['id']} [{f['facet']}]** {f['title']} — {f.get('rationale', '')[:180]}")
    else:
        L.append("- None recorded.")
    L += ["", "## Scope, limitations and what was not checked", "",
          "- Based only on the supplied manuscript text; the checklist engine and the reviewing agent cannot verify a "
          "cited paper's actual claims, raw data, images, or analysis code unless those files are in the input.",
          "- Statistical findings check reporting completeness (test, n, effect size/CI, dispersion, multiple "
          "comparisons, significance wording vs p value); they do not recompute statistics from raw data.",
          "- Methods/design findings reflect what the text states; a method not described may still have been performed "
          "— such items are marked `needs_review` where the text is silent rather than asserting misconduct.",
          "- Journal-specific formatting rules were not applied (no target-journal guideline was supplied).",
          "- Findings with `confidence` medium/low or `needs_human_review: true` require author/reviewer confirmation."]
    for facet in FACET_ORDER:
        c = coverage.get(facet, {})
        if not c.get("checked"):
            L.append(f"- **Not checked — {facet}:** {c.get('not_checked_reason') or 'reason not given'}")
    L += ["", "## Files", "",
          "- `review_report.md` — this report (summary, coverage, findings by facet, needs-review, false-positive log)",
          "- `findings.json` — structured findings (facet/type/severity/status/quote/locator/rationale/evidence/fix)",
          "- `findings.csv` — the same findings as a spreadsheet-friendly table",
          "- `coverage.json` — six-facet coverage with scope and not-checked reasons",
          "- `evidence_index.json` — quote→locator→verification index for every finding, plus candidate decisions",
          "- `result.json` — case_id + every output_contract field + counts/checks/uncertainty", ""]
    (outdir / "review_report.md").write_text("\n".join(L) + "\n", encoding="utf-8")

    # ---- result.json ------------------------------------------------------
    case, case_path = find_case(args.case_json, work, args.input)
    contract = case.get("output_contract") if isinstance(case, dict) else {}
    if not isinstance(contract, dict):
        contract = {}
    case_id = case.get("case_id") if isinstance(case, dict) else None
    deliverables = {
        "review_report": "review_report.md",
        "findings": "findings.json",
        "findings_csv": "findings.csv",
        "coverage": "coverage.json",
        "evidence_index": "evidence_index.json",
    }
    assigns = {}
    for a in args.assign:
        if "=" in a:
            k, v = a.split("=", 1)
            assigns[k.strip()] = v.strip()
    result = {"case_id": case_id, "status": "completed" if not errors else "incomplete"}
    for key in contract.keys():
        if key == "case_id":
            result["case_id"] = case_id
            continue
        result[key] = assigns.get(key) or map_contract_key(key, deliverables, case_id)
    for key, val in assigns.items():
        result[key] = val
    result.update({
        "deliverables": deliverables,
        "absolute_paths": {k: str(outdir / v) for k, v in deliverables.items()},
        "manuscript": {"file": ms_file, "sha256": ms_sha, "counts": index.get("counts", {})},
        "counts": counts,
        "checks": {
            "all_six_facets_reported": counts.get("facets_checked", 0) == len(FACET_ORDER),
            "all_quotes_verified": all((f.get("locator") or {}).get("quote_verified") in (True, None)
                                       for f in norm_findings),
            "all_candidates_decided": not evidence_index["undecided_candidates"],
            "confirmed_have_evidence_and_fix": all(str(f.get("suggested_fix") or "").strip() and f.get("evidence")
                                                   for f in confirmed),
            "needs_review_disclosed": len(needs_review),
            "gate": "PASS" if not errors else "FAIL",
        },
        "uncertainty": [{"finding_id": f["id"], "title": f["title"], "why": f.get("rationale", "")[:200]}
                        for f in needs_review] + [f"{w}" for w in warnings],
        "warnings": warnings,
        "errors": errors,
        "contract_source": str(case_path) if case_path else None,
        "generated_at": gen_at,
    })
    (outdir / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"files written in {outdir}: review_report.md, findings.json, findings.csv, coverage.json, "
          f"evidence_index.json, result.json")
    for w in warnings:
        print("WARN:", w)
    for e in errors:
        print("ERROR:", e)
    print(f"FINALIZE {'PASS' if not errors else 'FAIL'} (findings={len(norm_findings)} confirmed={len(confirmed)} "
          f"needs_review={len(needs_review)} not_an_issue={len(not_an_issue)} facets_checked="
          f"{counts.get('facets_checked')}/6 errors={len(errors)} warnings={len(warnings)})")
    return 0 if not errors else 2


if __name__ == "__main__":
    sys.exit(main())
