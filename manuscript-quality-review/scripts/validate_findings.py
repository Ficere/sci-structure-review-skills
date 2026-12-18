#!/usr/bin/env python3
"""validate_findings.py — schema + evidence/locator gate for a review.

Checks every finding's quote against the manuscript, its locator against the
paragraph/sentence structure, coverage of all six facets, candidate decisions
from the prescreen, and duplicate/suppression consistency.

Can be used standalone:
  python3 validate_findings.py --work /app/work [--findings PATH] [--coverage PATH] [--out PATH]

or imported: `from validate_findings import validate`.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import doclib as dl  # noqa: E402

FACETS = ["fact_consistency", "citation_support", "methods_design",
          "statistics_reporting", "argument_chain", "academic_compliance"]
FACET_LABEL = {
    "fact_consistency": "Fact verification / internal consistency (事实核验)",
    "citation_support": "Citation support (引用支持)",
    "methods_design": "Methods & design (方法设计)",
    "statistics_reporting": "Statistical reporting (统计报告)",
    "argument_chain": "Argument chain & logic (论证链)",
    "academic_compliance": "Academic compliance & publishability (学术规范)",
}
SEVERITIES = ["critical", "major", "minor", "info"]
STATUSES = ["confirmed", "needs_review", "not_an_issue"]
CONFIDENCE = ["high", "medium", "low"]
DECISIONS = ["accepted", "rejected", "needs_review", "refined"]


def load_json(path, default=None):
    p = Path(path)
    if not p.exists():
        return default
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def _loc_label(loc):
    if not loc:
        return "no locator"
    if loc.get("paragraph_id"):
        return f"{loc.get('paragraph_id')} §{loc.get('section')} L{loc.get('line_start')}–{loc.get('line_end')}"
    return f"§{loc.get('section')} {loc.get('note', '')}".strip()


def validate(work, findings_path=None, coverage_path=None):
    work = Path(work)
    errors, warnings = [], []

    def err(code, msg):
        errors.append(f"{code}: {msg}")

    def warn(code, msg):
        warnings.append(f"{code}: {msg}")

    index = load_json(work / "manuscript_index.json")
    if not index:
        text_path = work / "manuscript.md"
        if text_path.exists():
            index = dl.parse_manuscript(text_path.read_text(encoding="utf-8"), "manuscript.md")
        else:
            return {"ok": False, "errors": ["E_MANUSCRIPT: manuscript_index.json / manuscript.md missing (run segment_manuscript.py)"],
                    "warnings": [], "counts": {}, "coverage": {}}
    paras = index["paragraphs"]
    sentences = {}
    for b in index.get("blocks", []):
        if b["kind"] == "paragraph":
            for s in b.get("sentences", []):
                sentences[s["id"]] = dict(s, pid=b["pid"], section=b["section"],
                                          line_start=b["line_start"], line_end=b["line_end"])
    sections_present = {s["section"] for s in index["sections"]}

    fdoc = load_json(findings_path or (work / "findings.json"))
    if not fdoc:
        return {"ok": False, "errors": ["E_FINDINGS_INPUT: findings.json missing (author it from prescreen.json candidates)"],
                "warnings": [], "counts": {}, "coverage": {}}
    findings = fdoc.get("findings") if isinstance(fdoc, dict) else fdoc
    if not isinstance(findings, list):
        return {"ok": False, "errors": ["E_FINDINGS_SCHEMA: findings.json must be {'findings': [...]}"],
                "warnings": [], "counts": {}, "coverage": {}}
    prescreen = load_json(work / "prescreen.json", {}) or {}
    pc_by_id = {c["id"]: c for c in prescreen.get("candidates", [])}
    cov_doc = load_json(coverage_path or (work / "coverage.json"))
    cov_facets = (cov_doc or {}).get("facets") if isinstance(cov_doc, dict) else None
    if cov_doc is None:
        err("E_COVERAGE_INPUT", "coverage.json missing (author it: all six facets with checked/scope)")
        cov_facets = {}

    # ---- findings ---------------------------------------------------------
    seen_ids, seen_keys = set(), set()
    norm_findings = []
    for i, f in enumerate(findings):
        if not isinstance(f, dict):
            err("E_FINDING_SCHEMA", f"findings[{i}] is not an object")
            continue
        fid = str(f.get("id") or f"F{i + 1:02d}")
        if fid in seen_ids:
            err("E_FINDING_DUP_ID", f"duplicate finding id {fid}")
        seen_ids.add(fid)
        facet = str(f.get("facet") or "")
        if facet not in FACETS:
            err("E_FINDING_FACET", f"{fid}: facet {facet!r} not in the six facets {FACETS}")
        ftype = str(f.get("type") or "").strip()
        if not ftype:
            err("E_FINDING_TYPE", f"{fid}: type missing (e.g. numeric_inconsistency, citation_missing_reference)")
        sev = str(f.get("severity") or "").strip().lower()
        if sev not in SEVERITIES:
            err("E_FINDING_SEVERITY", f"{fid}: severity must be one of {SEVERITIES}, got {f.get('severity')!r}")
        status = str(f.get("status") or "").strip().lower().replace("-", "_")
        if status not in STATUSES:
            err("E_FINDING_STATUS", f"{fid}: status must be one of {STATUSES}, got {f.get('status')!r}")
        conf = str(f.get("confidence") or "").strip().lower()
        if conf and conf not in CONFIDENCE:
            err("E_FINDING_CONFIDENCE", f"{fid}: confidence must be one of {CONFIDENCE}, got {f.get('confidence')!r}")
        title = str(f.get("title") or "").strip()
        if len(title) < 8:
            err("E_FINDING_TITLE", f"{fid}: title missing/too short (state the issue in one line)")
        rationale = str(f.get("rationale") or "").strip()
        if status in ("confirmed", "needs_review") and len(rationale) < 20:
            err("E_FINDING_RATIONALE", f"{fid}: rationale missing/too short (>=20 chars) for status={status}")
        fix = str(f.get("suggested_fix") or "").strip()
        if status == "confirmed" and len(fix) < 8:
            err("E_FINDING_FIX", f"{fid}: suggested_fix missing/too short for a confirmed finding")
        ev = f.get("evidence")
        ev_ok = (isinstance(ev, str) and len(ev.strip()) >= 4) or (isinstance(ev, (dict, list)) and bool(ev))
        if status == "confirmed" and not ev_ok:
            err("E_FINDING_EVIDENCE", f"{fid}: evidence missing (quote/why/checked-what) for a confirmed finding")
        quote = f.get("quote")
        quote = "" if quote is None else str(quote)
        absent = bool(f.get("absent"))
        loc = f.get("locator") or {}
        if not isinstance(loc, dict):
            err("E_FINDING_LOCATOR", f"{fid}: locator must be an object")
            loc = {}
        norm_loc = dict(loc)
        if absent or not dl.normalize_ws(quote):
            if not absent:
                err("E_FINDING_QUOTE", f"{fid}: non-absent finding needs a verbatim quote from the manuscript "
                                        f"(set absent:true for missing-section/absence issues)")
            if not (loc.get("section") or loc.get("note") or loc.get("paragraph_id")):
                err("E_FINDING_LOCATOR", f"{fid}: absent finding needs locator.section or locator.note (where to add it)")
            norm_loc["quote_verified"] = None
        else:
            qn = dl.normalize_ws(quote)
            hit_paras = [pid for pid, p in paras.items() if qn in dl.normalize_ws(p["text"])]
            if not hit_paras:
                # direct raw check just in case
                hit_paras = [pid for pid, p in paras.items() if quote.strip() in p["text"]]
            if not hit_paras:
                err("E_FINDING_QUOTE", f"{fid}: quote not found verbatim in the manuscript: {quote[:90]!r}")
                norm_loc["quote_verified"] = False
            else:
                norm_loc["quote_verified"] = True
                pid = loc.get("paragraph_id")
                if pid:
                    if pid not in paras:
                        err("E_FINDING_LOCATOR", f"{fid}: locator.paragraph_id {pid!r} does not exist "
                                                 f"(quote is in {hit_paras})")
                    elif pid not in hit_paras:
                        err("E_FINDING_LOCATOR", f"{fid}: quote is not inside paragraph {pid}; it is in {hit_paras}")
                    else:
                        p = paras[pid]
                        ls, le = loc.get("line_start"), loc.get("line_end")
                        if ls is not None:
                            try:
                                if not (p["line_start"] <= int(ls) <= p["line_end"]):
                                    err("E_FINDING_LOCATOR", f"{fid}: line_start {ls} outside paragraph {pid} "
                                                             f"(L{p['line_start']}–{p['line_end']})")
                            except Exception:
                                err("E_FINDING_LOCATOR", f"{fid}: line_start is not an integer")
                        if loc.get("section") and loc.get("section") != p["section"]:
                            warn("W_LOCATOR_SECTION", f"{fid}: locator.section={loc.get('section')!r} but paragraph "
                                                      f"{pid} is in section {p['section']!r}")
                else:
                    if loc.get("section") and loc["section"] not in sections_present:
                        warn("W_LOCATOR_SECTION", f"{fid}: locator.section={loc.get('section')!r} not a present section "
                                                  f"(quote is in {hit_paras})")
                    if loc.get("line_start") is not None:
                        try:
                            ls = int(loc["line_start"])
                            line_ok = any(paras[pid]["line_start"] <= ls <= paras[pid]["line_end"] for pid in hit_paras)
                            if not line_ok:
                                err("E_FINDING_LOCATOR", f"{fid}: line_start {ls} is not within the paragraph(s) "
                                                         f"containing the quote ({hit_paras})")
                        except Exception:
                            err("E_FINDING_LOCATOR", f"{fid}: line_start is not an integer")
                sid = loc.get("sentence_id")
                if sid:
                    if sid not in sentences:
                        err("E_FINDING_LOCATOR", f"{fid}: locator.sentence_id {sid!r} does not exist")
                    else:
                        st = dl.normalize_ws(sentences[sid]["text"])
                        if not (st and (st in qn or qn in st)):
                            warn("W_LOCATOR_SENTENCE", f"{fid}: quote does not match sentence {sid} text")
        key = (facet, ftype, dl.normalize_ws(quote))
        if key in seen_keys:
            err("E_FINDING_DUP", f"{fid}: duplicate of another finding (same facet/type/quote)")
        seen_keys.add(key)
        sc = f.get("source_candidate")
        if sc:
            if sc not in pc_by_id:
                err("E_FINDING_CANDIDATE", f"{fid}: source_candidate {sc!r} not in prescreen candidates")
            elif str(f.get("status")).lower() == "confirmed":
                cand = pc_by_id[sc]
                if cand.get("facet") != facet:
                    warn("W_CANDIDATE_FACET", f"{fid}: facet {facet} differs from candidate {sc} facet {cand.get('facet')}")
        norm_loc.setdefault("section", loc.get("section"))
        nf = dict(f)
        nf.update({"id": fid, "facet": facet, "type": ftype, "severity": sev,
                   "status": status, "confidence": conf, "title": title,
                   "quote": quote, "absent": absent, "locator": norm_loc,
                   "rationale": rationale, "suggested_fix": fix, "evidence": ev,
                   "needs_human_review": bool(f.get("needs_human_review")) or status == "needs_review"})
        norm_findings.append(nf)

    # ---- candidate decisions ---------------------------------------------
    decisions = fdoc.get("candidate_decisions") if isinstance(fdoc, dict) else None
    if decisions is None:
        decisions = {}
    if not isinstance(decisions, dict):
        err("E_DECISION_SCHEMA", "candidate_decisions must be an object {candidate_id: decision}")
        decisions = {}
    for cid, dec in decisions.items():
        if cid not in pc_by_id:
            warn("W_DECISION_UNKNOWN", f"candidate_decisions references unknown candidate {cid!r}")
        if str(dec).lower() not in DECISIONS:
            err("E_DECISION_VALUE", f"candidate_decisions[{cid}]={dec!r} must be one of {DECISIONS}")
    for cid in pc_by_id:
        if cid not in decisions:
            warn("W_CANDIDATE_UNDECIDED", f"prescreen candidate {cid} has no decision (accepted/rejected/needs_review/refined)")
    # accepted/refined candidate should have a finding; rejected should not be confirmed with the same quote
    finding_pc = {f.get("source_candidate") for f in norm_findings if f.get("source_candidate")}
    confirmed_keys = {(f["facet"], f["type"], dl.normalize_ws(f["quote"])) for f in norm_findings
                      if f["status"] == "confirmed"}
    for cid, dec in decisions.items():
        dec = str(dec).lower()
        cand = pc_by_id.get(cid)
        if not cand:
            continue
        if dec in ("accepted", "refined") and cid not in finding_pc:
            same = (cand["facet"], cand.get("type"), dl.normalize_ws(cand.get("quote", ""))) in confirmed_keys
            if not same:
                warn("W_ACCEPTED_NO_FINDING", f"candidate {cid} marked {dec} but no finding references it (source_candidate)")
        if dec == "rejected" and (cand["facet"], cand.get("type"), dl.normalize_ws(cand.get("quote", ""))) in confirmed_keys:
            warn("W_REJECTED_BUT_CONFIRMED", f"candidate {cid} marked rejected but a confirmed finding has the same quote/facet")
    suppressed = fdoc.get("suppressed") if isinstance(fdoc, dict) else None
    if suppressed:
        if not isinstance(suppressed, list):
            warn("W_SUPPRESSED_SCHEMA", "suppressed should be a list of {candidate_id/quote, reason}")
        else:
            for si, sp in enumerate(suppressed):
                if isinstance(sp, dict):
                    if not str(sp.get("reason") or "").strip():
                        err("E_SUPPRESSED_REASON", f"suppressed[{si}] needs a reason (false-positive control is auditable)")
                    scid = sp.get("candidate_id")
                    if scid and scid in pc_by_id:
                        cand = pc_by_id[scid]
                        if (cand["facet"], cand.get("type"), dl.normalize_ws(cand.get("quote", ""))) in confirmed_keys:
                            warn("W_SUPPRESSED_BUT_CONFIRMED", f"suppressed candidate {scid} also appears as a confirmed finding")

    # ---- coverage ---------------------------------------------------------
    merged_cov = {}
    if not isinstance(cov_facets, dict):
        cov_facets = {}
    for facet in FACETS:
        entry = cov_facets.get(facet)
        if not isinstance(entry, dict):
            err("E_COVERAGE_FACET", f"coverage.json has no entry for facet {facet!r} (all six required)")
            entry = {}
        checked = entry.get("checked")
        if not isinstance(checked, bool):
            err("E_COVERAGE_CHECKED", f"coverage[{facet}].checked must be true/false")
            checked = False
        if not checked and not str(entry.get("not_checked_reason") or entry.get("reason") or "").strip():
            err("E_COVERAGE_REASON", f"coverage[{facet}]: checked=false needs not_checked_reason")
        fc = [f for f in norm_findings if f["facet"] == facet]
        confirmed = [f for f in fc if f["status"] == "confirmed"]
        nr = [f for f in fc if f["status"] == "needs_review"]
        if not checked and confirmed:
            err("E_COVERAGE_CONTRADICTION", f"coverage[{facet}]: checked=false but {len(confirmed)} confirmed finding(s) exist")
        scope = str(entry.get("scope") or entry.get("notes") or "").strip()
        if checked and not scope:
            warn("W_COVERAGE_SCOPE", f"coverage[{facet}]: checked=true but no scope/notes describing what was checked")
        merged_cov[facet] = {
            "label": FACET_LABEL[facet],
            "checked": checked,
            "scope": scope,
            "not_checked_reason": entry.get("not_checked_reason") or entry.get("reason") or "",
            "findings_total": len(fc),
            "confirmed": len(confirmed),
            "needs_review": len(nr),
            "not_an_issue": len([f for f in fc if f["status"] == "not_an_issue"]),
            "status": ("not_checked" if not checked else
                       "issues_found" if confirmed else
                       "needs_review" if nr else "no_confirmed_issues"),
        }

    counts = {
        "findings_total": len(norm_findings),
        "by_status": {s: sum(1 for f in norm_findings if f["status"] == s) for s in STATUSES},
        "by_severity": {s: sum(1 for f in norm_findings if f["severity"] == s) for s in SEVERITIES},
        "by_facet": {facet: sum(1 for f in norm_findings if f["facet"] == facet and f["status"] != "not_an_issue")
                     for facet in FACETS},
        "confirmed": sum(1 for f in norm_findings if f["status"] == "confirmed"),
        "needs_review": sum(1 for f in norm_findings if f["status"] == "needs_review"),
        "not_an_issue": sum(1 for f in norm_findings if f["status"] == "not_an_issue"),
        "candidates_total": len(pc_by_id),
        "decisions_recorded": len(decisions),
        "decisions": {d: sum(1 for v in decisions.values() if str(v).lower() == d) for d in DECISIONS},
        "facets_checked": sum(1 for v in merged_cov.values() if v["checked"]),
        "facets_not_checked": sum(1 for v in merged_cov.values() if not v["checked"]),
    }
    return {"ok": not errors, "errors": errors, "warnings": warnings,
            "findings": norm_findings, "coverage": merged_cov, "counts": counts,
            "prescreen": prescreen, "decisions": {k: str(v).lower() for k, v in decisions.items()},
            "suppressed": suppressed if isinstance(suppressed, list) else [],
            "summary": f"{len(errors)} errors, {len(warnings)} warnings; {counts['confirmed']} confirmed, "
                       f"{counts['needs_review']} needs_review, {counts['not_an_issue']} not_an_issue"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--findings", default=None)
    ap.add_argument("--coverage", default=None)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    res = validate(args.work, args.findings, args.coverage)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps({k: v for k, v in res.items() if k != "prescreen"},
                                             ensure_ascii=False, indent=2), encoding="utf-8")
    for e in res["errors"]:
        print("ERROR", e)
    for w in res["warnings"]:
        print("WARN ", w)
    if res.get("counts"):
        print("counts:", json.dumps(res["counts"], ensure_ascii=False))
    print(f"RESULT: {'PASS' if res['ok'] else 'FAIL'} ({res.get('summary', '')})")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
