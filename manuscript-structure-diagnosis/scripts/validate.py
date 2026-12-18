#!/usr/bin/env python3
"""Validate diagnosis.json + edit_plan.json against the manuscript and rubric.

Hard gate: every issue/edit must be locator-addressed with a verbatim anchor from the
manuscript; six categories covered; executable actions; no new numbers/citations; no
wholesale rewrite; issue<->edit consistency. Writes work/validation.json.
"""
from __future__ import annotations

import argparse
import json
import re
import sys

sys.dont_write_bytecode = True
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import extract_numbers, norm_number, norm_text, number_forms, read_json, read_text, squash, write_json  # noqa: E402

CATEGORIES = ["research_question_alignment", "section_structure", "argument_chain",
              "paragraph_relations", "redundancy", "conclusion_boundary"]
SEVERITIES = {"high", "medium", "low"}
COVERAGE_STATUS = {"issues_found", "no_material_issue", "not_applicable"}
ACTIONS = {
    "move", "move_sentence", "move_paragraph", "merge", "merge_paragraphs", "split", "split_paragraph",
    "delete", "remove_redundant", "shorten", "condense", "expand_clarify", "add_transition",
    "add_sentence", "rewrite_sentence", "reword_transition", "qualify_claim", "tighten_claim",
    "align_claim", "reorder_section", "reorder_paragraphs", "add_limitation", "add_citation",
    "move_evidence", "add_scope_statement", "adjust_heading", "other_targeted",
}
REQUIRES_TARGET = {"move", "move_sentence", "move_paragraph", "merge", "merge_paragraphs",
                   "add_transition", "add_sentence", "reorder_section", "reorder_paragraphs",
                   "add_limitation", "move_evidence", "split", "split_paragraph"}
GENERIC_ONLY = re.compile(
    r"^(?:please\s+)?(?:improve|enhance|polish|clarify|strengthen|tighten|revise|rewrite|fix)\b[^.]{0,80}"
    r"(?:clarity|readability|flow|logic|quality|overall|general)\b[^.]{0,30}\.?$", re.I)
ACTION_CUES = re.compile(
    r"\b(?:move|merge|split|delete|remove|cut|shorten|condense|insert|add|replace|rewrite|reorder|restructure|"
    r"narrow|qualify|hedge|align|rephrase|reword|state|name|cite|reference|transfer|relocate|combine|divide|"
    r"transition|prefix|separate|put|place|swap|follow)\b|删除|合并|拆分|移动|改写|收窄|添加|插入|替换|对齐|精简|压缩|衔接|重排|重组",
    re.I,
)


class Checks:
    def __init__(self):
        self.items = []

    def add(self, cid, name, status, detail=""):
        self.items.append({"id": cid, "name": name, "status": status, "detail": detail})

    def ok(self, cid, name, detail=""):
        self.add(cid, name, "pass", detail)

    def warn(self, cid, name, detail=""):
        self.add(cid, name, "warn", detail)

    def fail(self, cid, name, detail=""):
        self.add(cid, name, "fail", detail)

    def summary(self):
        c = {"pass": 0, "warn": 0, "fail": 0}
        for it in self.items:
            c[it["status"]] = c.get(it["status"], 0) + 1
        return {"counts": c, "status": "failed" if c["fail"] else ("partial" if c["warn"] else "ok")}


def anchor_in_text(anchor, text):
    """Anchor matches if it is a verbatim substring (whitespace-normalised) or an ellipsis
    ("..." / "…") sequence of verbatim fragments in order."""
    a = squash(anchor)
    t = squash(text)
    if not a:
        return False
    if a in t:
        return True
    parts = [squash(p) for p in re.split(r"\.\.\.|…", anchor) if squash(p)]
    if len(parts) > 1:
        pos = 0
        for p in parts:
            i = t.find(p, pos)
            if i < 0:
                return False
            pos = i + len(p)
        return True
    return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    args = ap.parse_args()
    work = Path(args.work)
    ctx = read_json(work / "case_context.json", {}) or {}
    doc = read_json(work / "manuscript.json", {}) or {}
    mats = read_json(work / "materials.json", {}) or {}
    diagnosis = read_json(work / "diagnosis.json")
    edit_plan = read_json(work / "edit_plan.json")
    checks = Checks()
    if not doc:
        checks.fail("V00_inputs", "manuscript.json and discovery present", "run discover.py and extract_manuscript.py first")
        write_json(work / "validation.json", {"checks": checks.items, "summary": checks.summary()})
        print(json.dumps(checks.summary(), ensure_ascii=False))
        return 2

    paras = {p["id"]: p for p in doc.get("paragraphs", [])}
    sents = {s["id"]: s for s in doc.get("sentences", [])}
    sections = {s["id"]: s for s in doc.get("sections", [])}
    heading_by_id = {s["id"]: s["heading"] for s in doc.get("sections", [])}
    ms_corpus = squash("\n".join([doc.get("title") or ""] + [p["text"] for p in doc.get("paragraphs", [])]))
    mat_paras = {p["id"]: p for p in mats.get("paragraphs", [])}
    full_corpus = ms_corpus + " " + squash("\n".join(p["text"] for p in mats.get("paragraphs", [])))
    ms_numbers = set()
    for p in doc.get("paragraphs", []):
        for tok in extract_numbers(p["text"]):
            ms_numbers |= number_forms(tok["raw"])
    for s in doc.get("sentences", []):
        for n in s.get("numbers", []):
            ms_numbers |= number_forms(n)
    ref_labels = set()
    for r in doc.get("reference_numbers", []):
        for n in str(r).split(","):
            if n.strip():
                ref_labels.add(n.strip())
    for m in re.finditer(r"\[(\d+(?:\s*[,\-–]\s*\d+)*)\]", "\n".join(p["text"] for p in doc.get("paragraphs", []))):
        for n in re.findall(r"\d+", m.group(1)):
            ref_labels.add(n)

    # ---------------- diagnosis
    if not isinstance(diagnosis, dict) or not isinstance(diagnosis.get("issues"), list):
        checks.fail("V01_diagnosis", "diagnosis.json present with an issues list", "work/diagnosis.json missing or malformed")
        write_json(work / "validation.json", {"checks": checks.items, "summary": checks.summary()})
        print(json.dumps({"status": "failed", "failed": [c["id"] + ": " + c["detail"] for c in checks.items]}, ensure_ascii=False))
        return 2
    checks.ok("V01_diagnosis", "diagnosis.json present with an issues list")
    if str(diagnosis.get("case_id")) != str(ctx.get("case_id")):
        checks.fail("V02_case_id", "case_id matches the input", f"{diagnosis.get('case_id')!r} != {ctx.get('case_id')!r}")
    else:
        checks.ok("V02_case_id", "case_id matches the input", ctx.get("case_id"))

    issues = [i for i in diagnosis.get("issues", []) if isinstance(i, dict)]
    issue_by_id = {}
    schema_issues, anchor_issues, evidence_issues = [], [], []
    for i, it in enumerate(issues, start=1):
        iid = str(it.get("id") or f"#{i}")
        if iid in issue_by_id:
            schema_issues.append(f"duplicate issue id {iid}")
        issue_by_id[iid] = it
        cat = it.get("category")
        if cat not in CATEGORIES:
            schema_issues.append(f"{iid}: invalid category {cat!r}")
        if it.get("severity") not in SEVERITIES:
            schema_issues.append(f"{iid}: invalid severity {it.get('severity')!r}")
        for key in ("title", "observation", "why_structural", "author_check", "confidence"):
            if not str(it.get(key) or "").strip():
                schema_issues.append(f"{iid}: missing {key}")
        if len(str(it.get("observation") or "")) < 20:
            schema_issues.append(f"{iid}: observation too short (<20 chars)")
        if not isinstance(it.get("recommended_action_ids"), list) or not it.get("recommended_action_ids"):
            schema_issues.append(f"{iid}: recommended_action_ids must be a non-empty list")
        loc = it.get("location") or {}
        anchor = str(loc.get("anchor") or "")
        if len(anchor) < 12:
            schema_issues.append(f"{iid}: location.anchor missing or <12 chars")
        pid = loc.get("paragraph")
        sid = loc.get("sentence")
        if pid and pid not in paras:
            anchor_issues.append(f"{iid}: paragraph {pid!r} does not exist")
        if sid and sid not in sents:
            anchor_issues.append(f"{iid}: sentence {sid!r} does not exist")
        if anchor:
            target_text = None
            if sid and sid in sents:
                target_text = sents[sid]["text"]
                if not anchor_in_text(anchor, target_text) and anchor_in_text(anchor, paras.get(sents[sid]["paragraph"], {}).get("text", "")):
                    anchor_issues.append(f"{iid}: anchor not in sentence {sid} (only in the wider paragraph); use the exact sentence text")
                    target_text = None
            elif pid and pid in paras:
                target_text = paras[pid]["text"]
            if target_text is not None and not anchor_in_text(anchor, target_text):
                anchor_issues.append(f"{iid}: anchor not found in {sid or pid or 'the manuscript'}: {anchor[:60]!r}")
            elif not pid and not sid and not anchor_in_text(anchor, ms_corpus):
                anchor_issues.append(f"{iid}: anchor not found anywhere in the manuscript: {anchor[:60]!r}")
        ev = it.get("evidence")
        if not isinstance(ev, list) or not ev:
            evidence_issues.append(f"{iid}: evidence must be a non-empty list of quotes with locators")
        else:
            for e in ev:
                if not isinstance(e, dict):
                    evidence_issues.append(f"{iid}: evidence item must be an object")
                    continue
                q = str(e.get("quote") or "")
                if len(q) < 10 or not anchor_in_text(q, full_corpus):
                    evidence_issues.append(f"{iid}: evidence quote not found verbatim: {q[:50]!r}")
                eloc = e.get("sentence") or e.get("paragraph") or e.get("locator")
                if not eloc:
                    evidence_issues.append(f"{iid}: evidence item has no sentence/paragraph/locator")
                elif e.get("sentence") and e["sentence"] not in sents:
                    evidence_issues.append(f"{iid}: evidence sentence {e['sentence']!r} not found")
                elif e.get("paragraph") and e["paragraph"] not in paras and e["paragraph"] not in mat_paras:
                    evidence_issues.append(f"{iid}: evidence paragraph {e['paragraph']!r} not found")
    if schema_issues:
        checks.fail("V03_issue_schema", "issue schema: id/category/severity/text fields", "; ".join(schema_issues[:10]))
    else:
        checks.ok("V03_issue_schema", "issue schema: id/category/severity/text fields", f"{len(issues)} issues")
    if anchor_issues:
        checks.fail("V04_anchors", "every issue anchor is a verbatim manuscript quote in the cited location",
                    "; ".join(anchor_issues[:10]))
    else:
        checks.ok("V04_anchors", "every issue anchor is a verbatim manuscript quote in the cited location",
                  f"{len(issues)} anchors verified")
    if evidence_issues:
        checks.fail("V05_evidence", "every evidence quote exists in the manuscript/materials with a locator",
                    "; ".join(evidence_issues[:10]))
    else:
        checks.ok("V05_evidence", "every evidence quote exists in the manuscript/materials with a locator")

    # ---------------- coverage
    coverage = diagnosis.get("coverage") if isinstance(diagnosis.get("coverage"), dict) else {}
    cov_issues = []
    for cat in CATEGORIES:
        entry = coverage.get(cat)
        if not isinstance(entry, dict):
            cov_issues.append(f"missing coverage entry {cat}")
            continue
        status = entry.get("status")
        if status not in COVERAGE_STATUS:
            cov_issues.append(f"{cat}: invalid status {status!r}")
            continue
        ids = entry.get("issue_ids") or []
        if status == "issues_found":
            if not ids:
                cov_issues.append(f"{cat}: issues_found but issue_ids is empty")
            for x in ids:
                if x not in issue_by_id:
                    cov_issues.append(f"{cat}: issue id {x!r} not in issues")
                elif issue_by_id[x].get("category") != cat:
                    cov_issues.append(f"{cat}: issue {x} has category {issue_by_id[x].get('category')!r}")
        else:
            if not str(entry.get("note") or "").strip():
                cov_issues.append(f"{cat}: {status} needs a note explaining the check")
            if ids:
                cov_issues.append(f"{cat}: {status} should not list issue_ids")
    # symmetry: every issue listed under its category
    for iid, it in issue_by_id.items():
        cat = it.get("category")
        if cat in CATEGORIES:
            ids = (coverage.get(cat) or {}).get("issue_ids") or []
            if iid not in ids:
                cov_issues.append(f"issue {iid} ({cat}) missing from coverage.issue_ids")
    if cov_issues:
        checks.fail("V06_coverage", "six rubric categories covered with consistent issue ids", "; ".join(cov_issues[:10]))
    else:
        checks.ok("V06_coverage", "six rubric categories covered with consistent issue ids",
                  ", ".join(f"{c}:{(coverage.get(c) or {}).get('status')}" for c in CATEGORIES))
    if len(issues) < 3:
        checks.warn("V06b_issue_count", "diagnosis has at least 3 locator-addressed issues",
                    f"only {len(issues)} issue(s); a whole-manuscript diagnosis usually has more")
    else:
        checks.ok("V06b_issue_count", "diagnosis has at least 3 locator-addressed issues", f"{len(issues)}")

    # ---------------- edit plan
    if not isinstance(edit_plan, dict) or not isinstance(edit_plan.get("edits"), list):
        checks.fail("V07_edit_plan", "edit_plan.json present with an edits list", "work/edit_plan.json missing or malformed")
        edits = []
    else:
        edits = [e for e in edit_plan.get("edits", []) if isinstance(e, dict)]
        checks.ok("V07_edit_plan", "edit_plan.json present with an edits list", f"{len(edits)} edits")
    edit_by_id = {}
    e_schema, e_anchor, e_generic, e_target, e_new, e_consistency = [], [], [], [], [], []
    for i, e in enumerate(edits, start=1):
        eid = str(e.get("id") or f"#{i}")
        if eid in edit_by_id:
            e_schema.append(f"duplicate edit id {eid}")
        edit_by_id[eid] = e
        action = str(e.get("action") or "").lower()
        if action not in ACTIONS:
            e_schema.append(f"{eid}: unknown action {action!r} (allowed: {', '.join(sorted(ACTIONS))})")
        if action in ("rewrite_whole", "rewrite_all", "rewrite_manuscript", "rewrite_entire"):
            e_new.append(f"{eid}: wholesale rewrite action is not allowed; give targeted edits")
        for key in ("issue_ids", "instruction", "expected_effect", "author_confirm"):
            if not str(e.get(key) or "").strip():
                e_schema.append(f"{eid}: missing {key}")
        if not isinstance(e.get("issue_ids"), list) or not e.get("issue_ids"):
            e_schema.append(f"{eid}: issue_ids must be a non-empty list")
        src = e.get("source") or {}
        anchor = str(src.get("anchor") or "")
        if not anchor:
            e_schema.append(f"{eid}: source.anchor missing")
        spid, ssid = src.get("paragraph"), src.get("sentence")
        if spid and spid not in paras:
            e_anchor.append(f"{eid}: source paragraph {spid!r} does not exist")
        if ssid and ssid not in sents:
            e_anchor.append(f"{eid}: source sentence {ssid!r} does not exist")
        if anchor:
            base = None
            if ssid and ssid in sents:
                base = sents[ssid]["text"]
            elif spid and spid in paras:
                base = paras[spid]["text"]
            else:
                base = ms_corpus
            if not anchor_in_text(anchor, base):
                e_anchor.append(f"{eid}: source anchor not found in {ssid or spid or 'the manuscript'}: {anchor[:60]!r}")
        if not str(src.get("location") or "").strip():
            e_anchor.append(f"{eid}: source.location missing")
        target = e.get("target") or {}
        if action in REQUIRES_TARGET and not str(target.get("location") or "").strip():
            e_target.append(f"{eid}: action '{action}' needs target.location (where to move/merge/insert)")
        tpid, tsid = target.get("paragraph"), target.get("sentence")
        if tpid and tpid not in paras:
            e_target.append(f"{eid}: target paragraph {tpid!r} does not exist")
        if tsid and tsid not in sents:
            e_target.append(f"{eid}: target sentence {tsid!r} does not exist")
        instr = str(e.get("instruction") or "")
        if len(instr) < 25:
            e_generic.append(f"{eid}: instruction too short (<25 chars) to be executable")
        elif GENERIC_ONLY.match(instr.strip()):
            e_generic.append(f"{eid}: generic advice without a locator/operation: {instr[:70]!r}")
        elif not ACTION_CUES.search(instr) and not re.search(r"\bP\d+(?:\.S\d+)?\b|§|paragraph|sentence|section", instr):
            e_generic.append(f"{eid}: instruction lacks a concrete operation/locator: {instr[:70]!r}")
        if "rewrite the entire" in instr.lower() or "rewrite the whole" in instr.lower() or "rewrite the full" in instr.lower():
            e_new.append(f"{eid}: wholesale rewrite instruction is not allowed")
        before = e.get("before")
        if before:
            base = None
            if ssid and ssid in sents:
                base = sents[ssid]["text"]
            elif spid and spid in paras:
                base = paras[spid]["text"]
            else:
                base = ms_corpus
            if not anchor_in_text(str(before), base) and not anchor_in_text(str(before), ms_corpus):
                e_anchor.append(f"{eid}: `before` is not verbatim in the manuscript: {str(before)[:50]!r}")
        after = e.get("after")
        if after is not None and str(after).strip():
            after_s = str(after)
            for tok in extract_numbers(after_s):
                forms = number_forms(tok["raw"])
                if not (forms & ms_numbers):
                    e_new.append(f"{eid}: `after` introduces number {tok['raw']!r} that is not in the manuscript")
            for m in re.finditer(r"\[(\d+(?:\s*[,\-–]\s*\d+)*)\]", after_s):
                for n in re.findall(r"\d+", m.group(1)):
                    if n not in ref_labels:
                        e_new.append(f"{eid}: `after` cites [{n}] but the manuscript has no such reference entry")
            words = len(re.findall(r"[A-Za-z0-9\u4e00-\u9fff]+", after_s))
            if words > 120:
                e_new.append(f"{eid}: `after` is {words} words; proposed replacement must stay local (<=120 words)")
            if action in ("merge", "merge_paragraphs") and words > 120:
                e_new.append(f"{eid}: merged text is {words} words; split the merge into smaller edits")
        for iid in (e.get("issue_ids") or []):
            if iid not in issue_by_id:
                e_consistency.append(f"{eid}: references unknown issue {iid!r}")
    if e_schema:
        checks.fail("V08_edit_schema", "edit schema: ids/actions/required fields", "; ".join(e_schema[:10]))
    else:
        checks.ok("V08_edit_schema", "edit schema: ids/actions/required fields", f"{len(edits)} edits")
    if e_anchor:
        checks.fail("V09_edit_anchors", "every edit source anchor / before text exists in the manuscript",
                    "; ".join(e_anchor[:10]))
    else:
        checks.ok("V09_edit_anchors", "every edit source anchor / before text exists in the manuscript")
    if e_generic:
        checks.fail("V10_edit_executable", "every edit instruction is an executable, locator-targeted action",
                    "; ".join(e_generic[:10]))
    else:
        checks.ok("V10_edit_executable", "every edit instruction is an executable, locator-targeted action")
    if e_target:
        checks.fail("V11_edit_targets", "move/merge/insert edits name a concrete target location", "; ".join(e_target[:10]))
    else:
        checks.ok("V11_edit_targets", "move/merge/insert edits name a concrete target location")
    if e_new:
        checks.fail("V12_no_new_facts", "edits do not introduce new numbers/citations or wholesale rewrites",
                    "; ".join(e_new[:10]))
    else:
        checks.ok("V12_no_new_facts", "edits do not introduce new numbers/citations or wholesale rewrites")
    if e_consistency:
        checks.fail("V13_issue_edit_links", "edits reference existing issues", "; ".join(e_consistency[:10]))
    else:
        checks.ok("V13_issue_edit_links", "edits reference existing issues")

    # issue <-> edit consistency
    link_issues = []
    for iid, it in issue_by_id.items():
        aids = it.get("recommended_action_ids") or []
        for aid in aids:
            if aid not in edit_by_id:
                link_issues.append(f"issue {iid}: recommended action {aid!r} has no edit")
            elif iid not in (edit_by_id[aid].get("issue_ids") or []):
                link_issues.append(f"issue {iid}: edit {aid} does not list this issue")
        if aids and not any(iid in (edit_by_id.get(aid, {}).get("issue_ids") or []) for aid in aids):
            link_issues.append(f"issue {iid}: none of its recommended actions links back")
    for eid, e in edit_by_id.items():
        for iid in (e.get("issue_ids") or []):
            if iid in issue_by_id and eid not in (issue_by_id[iid].get("recommended_action_ids") or []):
                link_issues.append(f"edit {eid}: not listed in issue {iid}.recommended_action_ids")
    if link_issues:
        checks.fail("V14_links", "issue <-> edit links are complete and symmetric", "; ".join(link_issues[:10]))
    else:
        checks.ok("V14_links", "issue <-> edit links are complete and symmetric")

    # ordering + dependencies
    order = edit_plan.get("ordering") if isinstance(edit_plan, dict) else None
    ord_issues = []
    if not isinstance(order, list) or not order:
        ord_issues.append("edit_plan.ordering must list all edit ids in execution order")
    else:
        if sorted(order) != sorted(edit_by_id.keys()):
            ord_issues.append("ordering must contain every edit id exactly once")
        seen = set()
        for eid in order:
            e = edit_by_id.get(eid)
            if not e:
                continue
            for dep in (e.get("depends_on") or []):
                if dep not in edit_by_id:
                    ord_issues.append(f"{eid}: depends_on unknown edit {dep!r}")
                elif dep not in seen:
                    ord_issues.append(f"{eid}: depends on {dep} which is not earlier in ordering")
            seen.add(eid)
    if ord_issues:
        checks.fail("V15_ordering", "edit ordering covers all edits and respects dependencies", "; ".join(ord_issues[:8]))
    else:
        checks.ok("V15_ordering", "edit ordering covers all edits and respects dependencies", f"{len(order)} steps")

    # overall block
    overall = diagnosis.get("overall") if isinstance(diagnosis.get("overall"), dict) else {}
    ov_issues = []
    if len(str(overall.get("summary") or "")) < 40:
        ov_issues.append("overall.summary missing or <40 chars")
    if not str(overall.get("verdict") or "").strip():
        ov_issues.append("overall.verdict missing")
    for x in (overall.get("main_problem_ids") or []):
        if x not in issue_by_id:
            ov_issues.append(f"overall.main_problem_ids references unknown issue {x!r}")
    if ov_issues:
        checks.fail("V16_overall", "overall verdict/summary and main problem ids", "; ".join(ov_issues[:8]))
    else:
        checks.ok("V16_overall", "overall verdict/summary and main problem ids")

    summary = checks.summary()
    write_json(work / "validation.json", {"checks": checks.items, "summary": summary, "status": summary["status"]})
    print(json.dumps({
        "status": summary["status"], "counts": summary["counts"],
        "issues": len(issues), "edits": len(edits),
        "failed": [c["id"] + ": " + c["detail"] for c in checks.items if c["status"] == "fail"],
        "warned": [c["id"] + ": " + c["detail"] for c in checks.items if c["status"] == "warn"],
    }, ensure_ascii=False, indent=2))
    return 0 if summary["counts"]["fail"] == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
