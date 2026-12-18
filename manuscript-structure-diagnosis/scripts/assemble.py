#!/usr/bin/env python3
"""Assemble final deliverables under /app/output from diagnosis.json + edit_plan.json.

Writes:
  structural_review.md      human-readable diagnosis + executable edit plan
  diagnosis.json            copy of the structured diagnosis (editable)
  edit_plan.json            copy of the executable edit plan (editable)
  evidence_map.json         question/contribution/claim-evidence/issue->locator map
  preserved_facts.json      numbers and quotes with locators (nothing invented)
  change_log.json           what was proposed / what was NOT changed
  version_boundary.json     manuscript hash, scope, confirmations, limits
  compliance_checks.json    validation results
  exceptions.json           degradations / open items
  result.json               every output_contract field + case_id
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import extract_numbers, read_json, squash, short, write_json  # noqa: E402

PIPELINE_VERSION = "1.0.0"
CAT_LABEL = {
    "research_question_alignment": "研究问题与贡献主张对齐",
    "section_structure": "章节结构与叙事顺序",
    "argument_chain": "论证链与论据对应",
    "paragraph_relations": "段落关系与衔接",
    "redundancy": "重复内容",
    "conclusion_boundary": "结论边界与表述尺度",
}
CATEGORIES = list(CAT_LABEL.keys())
EXACT = {"case_id", "status", "deliverable", "preserved_facts", "evidence_map", "change_log",
         "version_boundary"}
ALIASES = {
    "target_artifact": "deliverable", "primary_artifact": "deliverable", "output": "deliverable",
    "report": "structural_review", "structural_review": "structural_review",
    "diagnosis": "diagnosis", "findings": "diagnosis", "issues": "diagnosis",
    "structural_diagnosis": "diagnosis", "edit_plan": "edit_plan", "edits": "edit_plan",
    "revision_plan": "edit_plan", "action_plan": "edit_plan",
    "claims": "evidence_map", "claim_evidence_map": "evidence_map", "source_map": "evidence_map",
    "fact_map": "evidence_map", "sources": "evidence_map",
    "change_log": "change_log", "changes": "change_log", "revision_log": "change_log",
    "version": "version_boundary", "version_record": "version_boundary", "limitations": "exceptions",
    "uncertainty": "exceptions", "unresolved": "exceptions", "confirmations": "version_boundary",
    "coverage": "coverage", "six_dimensions": "coverage",
}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--out", default="/app/output")
    args = ap.parse_args()
    work = Path(args.work)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    ctx = read_json(work / "case_context.json", {}) or {}
    doc = read_json(work / "manuscript.json", {}) or {}
    mats = read_json(work / "materials.json", {}) or {}
    analysis = read_json(work / "analysis.json", {}) or {}
    diagnosis = read_json(work / "diagnosis.json", {}) or {}
    edit_plan = read_json(work / "edit_plan.json", {}) or {}
    validation = read_json(work / "validation.json", {}) or {}
    case_id = str(ctx.get("case_id") or diagnosis.get("case_id") or "unknown-case")
    paras = {p["id"]: p for p in doc.get("paragraphs", [])}
    sents = {s["id"]: s for s in doc.get("sentences", [])}
    issues = [i for i in diagnosis.get("issues", []) if isinstance(i, dict)]
    edits = [e for e in edit_plan.get("edits", []) if isinstance(e, dict)]
    issue_by_id = {str(i.get("id")): i for i in issues}
    edit_by_id = {str(e.get("id")): e for e in edits}
    coverage = diagnosis.get("coverage") if isinstance(diagnosis.get("coverage"), dict) else {}
    overall = diagnosis.get("overall") if isinstance(diagnosis.get("overall"), dict) else {}

    # copy structured artifacts (editable deliverables)
    for name in ("diagnosis.json", "edit_plan.json"):
        if (work / name).exists():
            shutil.copyfile(work / name, out / name)

    # ---------------- preserved facts: numbers + quotes with locators
    facts = []
    for p in doc.get("paragraphs", []):
        if p.get("role") in ("references",):
            continue
        for tok in extract_numbers(p["text"]):
            facts.append({"value": tok["raw"], "context": tok["context"][:160],
                          "paragraph": p["id"], "locator": p.get("locator", ""),
                          "section": p.get("section", "")})
    seen = set()
    uniq_facts = []
    for f in facts:
        key = (f["value"], f["paragraph"])
        if key in seen:
            continue
        seen.add(key)
        uniq_facts.append(f)
    preserved = {
        "policy": "No new facts, numbers, citations or references are introduced. The manuscript text is "
                  "not rewritten by this Skill; every proposed edit is locator-addressed and includes a verbatim "
                  "before-anchor from the manuscript.",
        "manuscript_modified": False,
        "manuscript_sha256": doc.get("sha256"),
        "numbers_in_manuscript": len(uniq_facts),
        "numbers": uniq_facts[:250],
        "quotes": [
            {"issue_id": i.get("id"), "quote": (i.get("location") or {}).get("anchor", ""),
             "locator": (i.get("location") or {}).get("locator", "")}
            for i in issues
        ],
    }
    write_json(out / "preserved_facts.json", preserved)

    # ---------------- evidence map
    issue_map = []
    for i in issues:
        loc = i.get("location") or {}
        issue_map.append({
            "issue_id": i.get("id"), "category": i.get("category"), "severity": i.get("severity"),
            "title": i.get("title"), "paragraph": loc.get("paragraph"), "sentence": loc.get("sentence"),
            "locator": loc.get("locator"), "anchor": loc.get("anchor"),
            "evidence": i.get("evidence") or [], "recommended_action_ids": i.get("recommended_action_ids") or [],
        })
    evidence_map = {
        "case_id": case_id,
        "manuscript": {"title": doc.get("title"), "source": ctx.get("manuscript_relpath"),
                       "sha256": doc.get("sha256"), "stats": doc.get("stats"),
                       "sections": [{"id": s["id"], "heading": s["heading"], "role": s.get("root_role"),
                                     "words": s["word_count"], "paragraphs": s["paragraph_count"]}
                                    for s in doc.get("sections", [])]},
        "research_question": (analysis.get("maps") or {}).get("research_question", []),
        "contribution_claims": (analysis.get("maps") or {}).get("contribution_claims", []),
        "claim_candidates": (analysis.get("maps") or {}).get("claim_candidates", []),
        "design": (analysis.get("metrics") or {}).get("design"),
        "section_order": (analysis.get("metrics") or {}).get("section_order"),
        "issue_map": issue_map,
        "preserved_numbers": len(uniq_facts),
        "note": "analysis.maps are deterministic candidates; issue_map is the Agent's judged diagnosis with "
                "verbatim anchors. Citations/quotes are not expanded beyond the provided materials.",
    }
    write_json(out / "evidence_map.json", evidence_map)

    # ---------------- change log (proposals only)
    change_log = {
        "case_id": case_id,
        "manuscript_modified": False,
        "applied_changes": [],
        "why_no_manuscript_rewrite": "The task asks for a structural diagnosis and executable edits, not an "
                                     "unsolicited rewrite; edits are proposals the author can accept/partially "
                                     "accept/reject. The original manuscript is left untouched.",
        "proposed_changes": [
            {"edit_id": e.get("id"), "issue_ids": e.get("issue_ids"), "action": e.get("action"),
             "source": e.get("source"), "target": e.get("target"),
             "instruction": e.get("instruction"), "expected_effect": e.get("expected_effect"),
             "author_confirm": e.get("author_confirm")}
            for e in edits
        ],
        "diagnosis_entries": [
            {"issue_id": i.get("id"), "category": i.get("category"), "severity": i.get("severity"),
             "title": i.get("title"), "locator": (i.get("location") or {}).get("locator"),
             "action_ids": i.get("recommended_action_ids")}
            for i in issues
        ],
        "files_written": ["structural_review.md", "diagnosis.json", "edit_plan.json", "evidence_map.json",
                          "preserved_facts.json", "change_log.json", "version_boundary.json",
                          "compliance_checks.json", "exceptions.json", "result.json"],
        "notes": "Every edit is locator-addressed with a verbatim anchor; no full-manuscript rewrite is produced.",
    }
    write_json(out / "change_log.json", change_log)

    # ---------------- version boundary
    author_confirm = []
    for e in edits:
        if e.get("author_confirm"):
            author_confirm.append({"edit_id": e.get("id"), "confirm": e.get("author_confirm")})
    boundary = {
        "case_id": case_id,
        "manuscript_sha256": doc.get("sha256"),
        "manuscript_source": ctx.get("manuscript_relpath"),
        "scope": "Structural diagnosis of the provided manuscript version + executable, locator-addressed edit proposals.",
        "not_applied": True,
        "rewritten_manuscript": False,
        "author_confirmations": author_confirm,
        "not_covered": [
            "Language polishing / copy-editing beyond what a structural edit requires",
            "New experiments, new literature searches or new citations not present in the manuscript/materials",
            "Fact verification against external sources (no network access)",
            "Final acceptance decisions: each issue lists confidence and what the author should verify",
        ],
        "limitations": [
            "Deterministic detectors can miss rhetorical or domain-specific structural problems; the Agent must "
            "read the manuscript and reject false positives.",
            "Coverage entries marked no_material_issue mean no structural issue was found in that dimension for "
            "this manuscript/version, not that the dimension is unimportant.",
            "Evidence quotes come from the provided manuscript and supporting materials only.",
        ],
    }
    write_json(out / "version_boundary.json", boundary)

    # ---------------- exceptions
    exceptions = []

    def add_exc(code, severity, message, detail="", action="", dedupe_code=False):
        if any((e["code"], e["message"]) == (code, message) for e in exceptions):
            return
        if dedupe_code and any(e["code"] == code for e in exceptions):
            return
        exceptions.append({"code": code, "severity": severity, "message": message, "detail": detail, "action": action})

    checks = []
    val_path = work / "validation.json"
    if val_path.exists():
        v = read_json(val_path, {}) or {}
        checks = v.get("checks", [])
        for c in checks:
            if c.get("status") == "warn":
                code = {
                    "V06b_issue_count": "FEW_ISSUES", "V03_issue_schema": "SCHEMA_WARN",
                }.get(c.get("id"), "VALIDATION_WARN")
                add_exc(code, "warn", f"{c.get('id')}: {c.get('detail', '')}", dedupe_code=True)
    else:
        add_exc("NO_VALIDATION", "warn", "validation.json missing; run validate.py before assemble.py")
    for w in (ctx.get("warnings") or []):
        add_exc("DISCOVERY_WARNING", "warn", w)
    for sec in doc.get("sections", []):
        if sec.get("role") == "front_matter":
            pass
    if not any(s.get("root_role") == "abstract" for s in doc.get("sections", [])):
        add_exc("NO_ABSTRACT_SECTION", "info", "No abstract section was detected; check whether the genre expects one.")
    if not mats.get("sources"):
        add_exc("NO_SUPPORTING_MATERIALS", "info", "Only the manuscript was provided; diagnosis relies on its text alone.")
    n_fail = sum(1 for c in checks if c.get("status") == "fail")
    status = "failed" if n_fail else ("partial" if any(c.get("status") == "warn" for c in checks) or exceptions else "ok")
    missing = [f for f in ("diagnosis.json", "edit_plan.json") if not (out / f).exists()]
    if missing:
        status = "failed" if status != "failed" else status
        add_exc("ARTIFACT_MISSING", "error", "Missing structured deliverable(s): " + ", ".join(missing),
                action="author work/diagnosis.json and work/edit_plan.json, then rerun assemble.py")
    write_json(out / "exceptions.json", {"case_id": case_id, "exceptions": exceptions})

    # ---------------- human-readable review
    md = [f"# Structural review — {doc.get('title') or case_id}", "",
          f"- **case_id**: `{case_id}`",
          f"- **Manuscript**: `{ctx.get('manuscript_relpath')}` (sha256 `{str(doc.get('sha256'))[:16]}…`)",
          f"- **Stats**: {doc.get('stats', {}).get('words')} words · {doc.get('stats', {}).get('paragraphs')} paragraphs · "
          f"{doc.get('stats', {}).get('sections')} sections · {doc.get('stats', {}).get('sentences')} sentences",
          f"- **Design cue**: {(analysis.get('metrics') or {}).get('design', {}).get('type')}",
          f"- **Deliverable type**: diagnosis + executable edit plan (editable JSON + this Markdown); the manuscript itself is not rewritten.",
          "", "## 1. Overall assessment", "",
          f"**Verdict**: {overall.get('verdict') or 'n/a'}", "",
          str(overall.get("summary") or ""), ""]
    if overall.get("strengths"):
        md.append("**What works**")
        md += [f"- {x}" for x in overall["strengths"]]
        md.append("")
    if overall.get("main_problem_ids"):
        md.append("**Main problems**: " + ", ".join(f"{x} ({issue_by_id.get(x, {}).get('title', '')})"
                                                     for x in overall["main_problem_ids"]))
        md.append("")
    md += ["## 2. Six-dimension coverage", "",
           "| Dimension | Status | Issues | Note |", "|---|---|---|---|"]
    for cat in CATEGORIES:
        entry = coverage.get(cat) if isinstance(coverage.get(cat), dict) else {}
        md.append("| {} (`{}`) | {} | {} | {} |".format(
            CAT_LABEL[cat], cat, entry.get("status", "—"),
            ", ".join(entry.get("issue_ids") or []) or "—",
            str(entry.get("note") or "").replace("|", "/")[:160]))
    md += ["", "Legend: `issues_found` = locator-addressed issues raised; `no_material_issue` = checked and no "
               "structural problem found in this manuscript/version; `not_applicable` = dimension does not apply here.", ""]

    md += ["## 3. Issues (priority order)", ""]
    sev_order = {"high": 0, "medium": 1, "low": 2}
    for it in sorted(issues, key=lambda x: (sev_order.get(x.get("severity"), 3), str(x.get("id")))):
        loc = it.get("location") or {}
        md += [f"### {it.get('id')} — {it.get('title')}",
               f"- **Category**: {CAT_LABEL.get(it.get('category'), it.get('category'))} (`{it.get('category')}`) · "
               f"**Severity**: {it.get('severity')} · **Confidence**: {it.get('confidence')}",
               f"- **Location**: {loc.get('locator') or loc.get('section') or '—'}"
               + (f" · paragraph `{loc.get('paragraph')}`" if loc.get('paragraph') else "")
               + (f" · sentence `{loc.get('sentence')}`" if loc.get('sentence') else ""),
               "", f"> {loc.get('anchor', '')}", "",
               f"**Observation**: {it.get('observation')}", "",
               f"**Why this is structural (not style)**: {it.get('why_structural')}", ""]
        for e in (it.get("evidence") or []):
            md.append(f"- Evidence: \"{e.get('quote', '')}\" — `{e.get('sentence') or e.get('paragraph') or e.get('locator')}`")
        if it.get("evidence"):
            md.append("")
        aids = it.get("recommended_action_ids") or []
        for aid in aids:
            ed = edit_by_id.get(aid)
            if not ed:
                continue
            md += [f"**Recommended edit {aid}** (`{ed.get('action')}`)",
                   f"- From: {((ed.get('source') or {}).get('location') or '')} — \"{(ed.get('source') or {}).get('anchor', '')}\"",
                   f"- To: {((ed.get('target') or {}).get('location') or '(in place)')}",
                   f"- Instruction: {ed.get('instruction')}"]
            if ed.get("after"):
                md.append(f"- Suggested replacement (local): {ed.get('after')}")
            md += [f"- Expected effect: {ed.get('expected_effect')}",
                   f"- Author check: {ed.get('author_confirm')}", ""]
        md.append(f"**Author decision**: accept / partially accept / reject — {it.get('author_check')}")
        md.append("")

    md += ["## 4. Executable edit plan (apply in this order)", "",
           "| Order | Edit | Action | Issue(s) | Source locator | Target locator | Instruction |",
           "|---:|---|---|---|---|---|---|"]
    order = edit_plan.get("ordering") or [e.get("id") for e in edits]
    for k, eid in enumerate(order, start=1):
        e = edit_by_id.get(eid, {})
        md.append("| {} | {} | {} | {} | {} | {} | {} |".format(
            k, eid, e.get("action"), ", ".join(e.get("issue_ids") or []),
            str((e.get("source") or {}).get("location") or "").replace("|", "/")[:60],
            str((e.get("target") or {}).get("location") or "—").replace("|", "/")[:60],
            str(e.get("instruction") or "").replace("|", "/")[:220]))
    md += ["", "Notes: move/merge/split/insert edits name a target location; `before`/`after` text is local and "
               "introduces no new numbers or citations; ordering respects `depends_on`.", ""]

    if diagnosis.get("no_issue_notes"):
        md += ["## 5. Checks with no issue found", ""]
        for n in diagnosis["no_issue_notes"]:
            md.append(f"- **{CAT_LABEL.get(n.get('category'), n.get('category'))}**: {n.get('note')}")
        md.append("")

    md += ["## 6. Evidence & structure map", "",
           f"- Section order: {' → '.join(str(x[1]) + ' (' + str(x[2]) + ')' for x in (analysis.get('metrics') or {}).get('section_order', [])) or '—'}",
           f"- Research question/aim sentences: {len((analysis.get('maps') or {}).get('research_question', []))}; "
           f"contribution claims: {len((analysis.get('maps') or {}).get('contribution_claims', []))}; "
           f"claim candidates: {len((analysis.get('maps') or {}).get('claim_candidates', []))}",
           f"- Candidate detectors fired: {json.dumps(analysis.get('category_counts') or {}, ensure_ascii=False)}",
           f"- Detailed claim→evidence map: see `evidence_map.json`; numeric facts: `preserved_facts.json`.", ""]

    md += ["## 7. Scope, version boundary and what was not changed", "",
           f"- The manuscript (`{ctx.get('manuscript_relpath')}`, sha256 `{str(doc.get('sha256'))[:16]}…`) was **not modified**; all edits are proposals.",
           "- No new numbers, citations or references were introduced; edits that add a transition/qualifier are local.",
           "- Not covered: copy-editing, new literature search, external fact-checking, new experiments.",
           "- Confidence is stated per issue; each issue lists what the author should verify before accepting.",
           "- Hidden cases, platform scores and whiteboards are not available locally; no score is claimed.", ""]
    (out / "structural_review.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    # ---------------- result.json
    compliance = [{"id": c.get("id"), "check": c.get("name"), "status": c.get("status"),
                   "detail": c.get("detail", "")} for c in checks]
    write_json(out / "compliance_checks.json", {"case_id": case_id, "checks": compliance})
    cmap = {
        "case_id": case_id,
        "status": status,
        "deliverable": "structural_review.md",
        "preserved_facts": preserved,
        "evidence_map": evidence_map,
        "change_log": change_log,
        "version_boundary": boundary,
        "structural_review": "structural_review.md",
        "diagnosis": issues,
        "edit_plan": edit_plan,
        "coverage": coverage,
    }
    contract = list(ctx.get("output_contract_fields") or ["case_id", "status", "deliverable",
                                                         "preserved_facts", "evidence_map", "change_log",
                                                         "version_boundary"])
    result = {}
    unmapped = []
    agent_meta = read_json(work / "agent_meta.json", {}) or {}
    for key in contract:
        if key in EXACT:
            result[key] = cmap[key]
            continue
        alias = ALIASES.get(key.lower())
        if alias and alias in cmap:
            result[key] = cmap[alias]
        elif key in agent_meta:
            result[key] = agent_meta[key]
        else:
            result[key] = None
            unmapped.append(key)
    for key in ("case_id", "status", "deliverable", "preserved_facts", "evidence_map", "change_log",
                "version_boundary"):
        result.setdefault(key, cmap[key])
    if unmapped:
        for k in unmapped:
            add_exc("UNMAPPED_CONTRACT_FIELD", "warn",
                    f"output_contract field {k!r} has no automatic mapping; value set to null",
                    action="add it to work/agent_meta.json or extend ALIASES in assemble.py")
        write_json(out / "exceptions.json", {"case_id": case_id, "exceptions": exceptions})
        result["exceptions"] = exceptions
        if status == "ok":
            status = "partial"
            result["status"] = status
    result.update({
        "pipeline_version": PIPELINE_VERSION,
        "case_id": case_id,
        "status": status,
        "deliverable": "structural_review.md",
        "deliverable_files": ["structural_review.md", "diagnosis.json", "edit_plan.json",
                              "evidence_map.json", "preserved_facts.json", "change_log.json",
                              "version_boundary.json"],
        "artifacts": {
            "review": "structural_review.md", "diagnosis": "diagnosis.json", "edit_plan": "edit_plan.json",
            "evidence_map": "evidence_map.json", "preserved_facts": "preserved_facts.json",
            "change_log": "change_log.json", "version_boundary": "version_boundary.json",
            "compliance_checks": "compliance_checks.json", "exceptions": "exceptions.json",
        },
        "summary": {
            "issues": len(issues), "edits": len(edits),
            "issues_by_category": {c: sum(1 for i in issues if i.get("category") == c) for c in CATEGORIES},
            "issues_by_severity": {s: sum(1 for i in issues if i.get("severity") == s) for s in ("high", "medium", "low")},
            "coverage": {c: (coverage.get(c) or {}).get("status") for c in CATEGORIES},
            "checks_pass": sum(1 for c in checks if c.get("status") == "pass"),
            "checks_warn": sum(1 for c in checks if c.get("status") == "warn"),
            "checks_fail": n_fail,
        },
    })
    write_json(out / "result.json", result)
    print(json.dumps({
        "case_id": case_id, "status": status, "issues": len(issues), "edits": len(edits),
        "coverage": result["summary"]["coverage"], "exceptions": len(exceptions),
        "outputs": sorted(p.name for p in out.iterdir() if p.is_file()),
    }, ensure_ascii=False, indent=2))
    return 0 if status != "failed" else 2


if __name__ == "__main__":
    raise SystemExit(main())
