#!/usr/bin/env python3
"""End-to-end self-check on a synthetic manuscript (never a hidden case).

Creates work/_selfcheck/ with a synthetic manuscript containing planted structural problems,
runs discover -> extract -> analyze, builds a diagnosis + edit plan from the Analyst's
judgment (anchors pulled verbatim from manuscript.json), validates, assembles, and runs
negative tests (fabricated anchors, unknown paragraph, missing coverage, generic advice,
new number in an edit, unknown issue link, missing target, wholesale rewrite).

  python3 scripts/selfcheck.py --work work
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from common import read_json, write_json  # noqa: E402

RESULTS = []


def check(cond, name, detail=""):
    RESULTS.append({"name": name, "ok": bool(cond), "detail": str(detail)[:300]})
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(detail)[:250]) if detail and not cond else ""))
    return bool(cond)


def run(script, *args, expect=0):
    cmd = [sys.executable, str(HERE / script)] + [str(a) for a in args]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=300,
                       env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    allowed = (expect,) if isinstance(expect, int) else tuple(expect)
    if p.returncode not in allowed:
        print("CMD FAILED:", " ".join(cmd))
        print("STDOUT:", p.stdout[-2000:])
        print("STDERR:", p.stderr[-1500:])
    return p


MANUSCRIPT = """# Sleep Duration and Recall Accuracy in Healthy Adults

## Abstract
Poor sleep is associated with lower recall accuracy. We examined whether sleep duration is associated with recall accuracy in 48 healthy adults. Recall accuracy was 0.82 after a full night of sleep and 0.71 after restricted sleep (p = 0.003). These findings suggest that sleep duration may support memory.

## Introduction
Sleep is essential for memory consolidation and has been shown to improve recall [1].

Prior studies reported an association between sleep duration and recall, but sample sizes were small. We ask whether sleep duration is associated with recall accuracy in healthy adults.

We propose a three-stage consolidation architecture model of sleep-dependent memory.

## Methods
In this cross-sectional survey, we recruited 48 healthy adults from one university site and measured usual sleep duration and recall accuracy. Recall accuracy was the proportion of words correctly recalled. We used a linear regression to test the association.

## Discussion
Recall accuracy was 0.82 after a full night of sleep compared with 0.71 after restricted sleep (p = 0.003, n = 48).

Sleep is essential for memory consolidation and has been shown to improve recall [1]. These results prove that sleep completely restores memory in everyone.

Lower recall after restricted sleep likely reflects reduced attention during encoding.

Sleep architecture causes the observed difference in recall.

## Results
We collected recall accuracy for 48 participants across 8 weeks. Recall accuracy was 0.82 after a full night of sleep and 0.71 after restricted sleep (p = 0.003, n = 48). Participants with a full night of sleep recalled more words than participants with restricted sleep.

## Conclusion
These results demonstrate that sleep duration drives memory consolidation in all populations. 30% of participants showed the effect, and it is universally applicable. In this work, recall accuracy improved by 0.11 (from 0.71 to 0.82).

## References
[1] Smith, A. (2019). Sleep and memory consolidation. Nature Neuroscience.
[2] Jones, B. (2021). Does sleep duration affect recall? Cell Reports.
"""


def find_sent(work, substr):
    doc = read_json(work / "manuscript.json", {}) or {}
    for s in doc.get("sentences", []):
        if substr.lower() in s["text"].lower():
            return s, doc
    raise SystemExit(f"selfcheck bug: sentence not found: {substr!r}")


def build_diagnosis(work):
    doc = read_json(work / "manuscript.json", {}) or {}
    analysis = read_json(work / "analysis.json", {}) or {}

    s_disc_claim, _ = find_sent(work, "propose a three-stage")
    s_disc_order, _ = find_sent(work, "Recall accuracy was 0.82 after a full night of sleep compared")
    s_result_assoc, _ = find_sent(work, "Participants with a full night of sleep recalled more")
    s_causal, _ = find_sent(work, "Sleep architecture causes")
    s_dup_intro, _ = find_sent(work, "Sleep is essential for memory consolidation")
    # the duplicate sentence in the Discussion is the second occurrence
    dups = [s for s in doc.get("sentences", []) if "Sleep is essential for memory consolidation" in s["text"]]
    s_dup_disc = dups[-1]
    s_transition, _ = find_sent(work, "We collected recall accuracy for 48 participants")
    s_disc_last, _ = find_sent(work, "Lower recall after restricted sleep likely reflects")
    s_concl, _ = find_sent(work, "These results demonstrate that sleep duration drives")
    s_new_num, _ = find_sent(work, "30% of participants showed the effect")
    s_methods, _ = find_sent(work, "We used a linear regression")

    def loc(s):
        p = next(x for x in doc["paragraphs"] if x["id"] == s["paragraph"])
        return {"section": p["section"], "paragraph": s["paragraph"], "sentence": s["id"],
                "locator": p.get("locator", ""), "anchor": s["text"]}

    issues = [
        {"id": "D1", "category": "research_question_alignment", "severity": "medium",
         "title": "Contribution claim promises an architecture model that the Results never deliver",
         "location": loc(s_disc_claim),
         "observation": "The Introduction promises a 'three-stage consolidation architecture model', but the Results "
                        "only report an association between sleep duration and recall accuracy; the model is never "
                        "tested or reported.",
         "evidence": [{"quote": s_disc_claim["text"], "sentence": s_disc_claim["id"],
                       "locator": loc(s_disc_claim)["locator"]},
                      {"quote": s_result_assoc["text"], "sentence": s_result_assoc["id"],
                       "locator": loc(s_result_assoc)["locator"]}],
         "why_structural": "The stated contribution is not aligned with the reported evidence; readers are promised a "
                           "model that the paper does not deliver.",
         "recommended_action_ids": ["E1"], "confidence": "high",
         "author_check": "Confirm whether the architecture model is reported in a supplementary section; if not, "
                         "narrow the contribution to the association actually tested."},
        {"id": "D2", "category": "section_structure", "severity": "high",
         "title": "Discussion appears before Results",
         "location": loc(s_disc_order),
         "observation": "The top-level order is Introduction > Methods > Discussion > Results > Conclusion; the "
                        "Discussion interprets findings that have not been presented yet.",
         "evidence": [{"quote": s_disc_order["text"], "sentence": s_disc_order["id"],
                       "locator": loc(s_disc_order)["locator"]},
                      {"quote": s_result_assoc["text"], "sentence": s_result_assoc["id"],
                       "locator": loc(s_result_assoc)["locator"]}],
         "why_structural": "The narrative order breaks the question -> method -> evidence -> interpretation chain.",
         "recommended_action_ids": ["E2"], "confidence": "high",
         "author_check": "Check the target journal order (Results then Discussion) and whether subsections move with "
                         "the section."},
        {"id": "D3", "category": "argument_chain", "severity": "high",
         "title": "Causal claim from a cross-sectional survey",
         "location": loc(s_causal),
         "observation": "The Discussion states that sleep architecture 'causes' the observed difference, while the "
                        "Methods describe a cross-sectional survey with a linear regression; no design feature "
                        "supports a causal attribution.",
         "evidence": [{"quote": s_causal["text"], "sentence": s_causal["id"], "locator": loc(s_causal)["locator"]},
                      {"quote": s_methods["text"], "sentence": s_methods["id"], "locator": loc(s_methods)["locator"]}],
         "why_structural": "The claim exceeds the inferential reach of the design; the argument chain jumps from "
                           "association to causation without an identifying strategy.",
         "recommended_action_ids": ["E3"], "confidence": "high",
         "author_check": "Confirm the design description; if sleep architecture was not measured, remove the "
                         "mechanism sentence rather than only hedging it."},
        {"id": "D4", "category": "redundancy", "severity": "medium",
         "title": "Sentence duplicated verbatim between Introduction and Discussion",
         "location": loc(s_dup_intro),
         "observation": "The sentence about sleep being essential is repeated verbatim in the Discussion; the second "
                        "occurrence adds no new function or evidence.",
         "evidence": [{"quote": s_dup_intro["text"], "sentence": s_dup_intro["id"],
                       "locator": loc(s_dup_intro)["locator"]},
                      {"quote": s_dup_disc["text"], "sentence": s_dup_disc["id"],
                       "locator": loc(s_dup_disc)["locator"]}],
         "why_structural": "Verbatim repetition across sections inflates length and blurs which section owns the claim.",
         "recommended_action_ids": ["E4"], "confidence": "high",
         "author_check": "Decide whether the Discussion should cross-reference the Introduction or instead interpret "
                         "the claim."},
        {"id": "D5", "category": "paragraph_relations", "severity": "low",
         "title": "Abrupt transition from Discussion to Results",
         "location": loc(s_transition),
         "observation": "The Results section starts directly with data collection, and the preceding Discussion ends "
                        "without a forward link; the reader is not told why the results follow the interpretation.",
         "evidence": [{"quote": s_transition["text"], "sentence": s_transition["id"],
                       "locator": loc(s_transition)["locator"]},
                      {"quote": s_disc_last["text"], "sentence": s_disc_last["id"],
                       "locator": loc(s_disc_last)["locator"]}],
         "why_structural": "Section-level cohesion is missing: no connective or forward-linking sentence ties the "
                           "two sections (once D2 is fixed, check the Methods -> Results boundary as well).",
         "recommended_action_ids": ["E5"], "confidence": "medium",
         "author_check": "After moving Results before Discussion (E2), re-check whether the transition is still "
                         "needed at the new boundary."},
        {"id": "D6", "category": "conclusion_boundary", "severity": "high",
         "title": "Universal causal conclusion with no limitations",
         "location": loc(s_concl),
         "observation": "The Conclusion claims that sleep duration 'drives' consolidation 'in all populations' and "
                        "that the effect is universally applicable, without hedging, without a limitations "
                        "statement and from a single-site cross-sectional survey.",
         "evidence": [{"quote": s_concl["text"], "sentence": s_concl["id"], "locator": loc(s_concl)["locator"]},
                      {"quote": s_result_assoc["text"], "sentence": s_result_assoc["id"],
                       "locator": loc(s_result_assoc)["locator"]}],
         "why_structural": "The conclusion exceeds the data and the sampling frame; scope limits and the "
                           "associational nature of the design are omitted.",
         "recommended_action_ids": ["E6"], "confidence": "high",
         "author_check": "Confirm the sampling frame and measures; narrow the conclusion to the sample and state "
                         "the cross-sectional limitation."},
        {"id": "D7", "category": "conclusion_boundary", "severity": "medium",
         "title": "Conclusion introduces a percentage and a derived difference absent from Results",
         "location": loc(s_new_num),
         "observation": "The Conclusion reports '30% of participants' and '0.11', neither of which appears in the "
                        "Results; new evidence appears at the closing.",
         "evidence": [{"quote": s_new_num["text"], "sentence": s_new_num["id"], "locator": loc(s_new_num)["locator"]},
                      {"quote": s_result_assoc["text"], "sentence": s_result_assoc["id"],
                       "locator": loc(s_result_assoc)["locator"]}],
         "why_structural": "Facts introduced only in the Conclusion cannot be checked against the evidence section.",
         "recommended_action_ids": ["E7"], "confidence": "high",
         "author_check": "If 30% is a real result, report it in Results with its denominator; otherwise remove it."},
    ]
    coverage = {
        "research_question_alignment": {"status": "issues_found", "issue_ids": ["D1"],
                                        "note": "Contribution claim vs delivered results checked; the question itself "
                                                "is stated and echoed in the closing."},
        "section_structure": {"status": "issues_found", "issue_ids": ["D2"],
                              "note": "Section order anomaly; all six main sections are present."},
        "argument_chain": {"status": "issues_found", "issue_ids": ["D3"],
                           "note": "Causal claim from a cross-sectional design; other claims carry a citation or a "
                                   "statistic in the same paragraph."},
        "paragraph_relations": {"status": "issues_found", "issue_ids": ["D5"],
                                "note": "Abrupt Discussion -> Results boundary; within-paragraph structure otherwise "
                                        "readable."},
        "redundancy": {"status": "issues_found", "issue_ids": ["D4"],
                       "note": "One verbatim duplicate across Introduction and Discussion."},
        "conclusion_boundary": {"status": "issues_found", "issue_ids": ["D6", "D7"],
                                "note": "Universal/causal language, no limitations, and new numbers in the Conclusion."},
    }
    diagnosis = {
        "case_id": read_json(work / "case_context.json", {}).get("case_id"),
        "manuscript": {"title": doc.get("title"), "source": read_json(work / "case_context.json", {}).get("manuscript_relpath"),
                       "sha256": doc.get("sha256")},
        "overall": {
            "verdict": "major_structural_revision",
            "summary": "The manuscript asks a clear association question and reports one effect with a p value, but "
                       "the narrative order is broken (Discussion before Results), the contribution promises a model "
                       "that is never delivered, a causal claim is made from a cross-sectional survey, the closing "
                       "over-generalises and introduces new numbers, and there is no limitations statement. Fix "
                       "section order and claim scope first, then remove the duplicate and add the missing transitions.",
            "strengths": ["Clear association question and a single primary outcome.",
                          "Effect size and p value are reported consistently in Abstract and Results.",
                          "The cross-sectional design is explicitly described in Methods."],
            "main_problem_ids": ["D2", "D6", "D3", "D1"],
        },
        "coverage": coverage,
        "issues": issues,
        "no_issue_notes": [
            {"category": "redundancy", "note": "No paragraph-level duplicates beyond the D4 sentence were found."},
        ],
    }
    edits = [
        {"id": "E1", "issue_ids": ["D1"], "action": "align_claim",
         "source": {"location": "§Introduction ¶3", "paragraph": s_disc_claim["paragraph"],
                    "sentence": s_disc_claim["id"], "anchor": s_disc_claim["text"]},
         "target": {"location": "§Introduction ¶3 (in place)"},
         "instruction": "In the Introduction paragraph that proposes the three-stage architecture model, replace the "
                        "unreported model promise with the question/association the paper actually tests; do not add "
                        "new citations or data.",
         "before": s_disc_claim["text"],
         "after": "We examine whether sleep duration is associated with recall accuracy in healthy adults.",
         "expected_effect": "The contribution claim matches the reported association and no longer promises an "
                            "untested model.",
         "author_confirm": "Confirm whether the model is reported elsewhere; if so, cite that section instead."},
        {"id": "E2", "issue_ids": ["D2"], "action": "reorder_section",
         "source": {"location": "§Results (whole section)", "paragraph": s_result_assoc["paragraph"],
                    "sentence": s_result_assoc["id"], "anchor": s_result_assoc["text"]},
         "target": {"location": "After §Methods and before §Discussion"},
         "instruction": "Move the entire §Results section (including its subsections) to sit immediately after "
                        "§Methods and before §Discussion; keep the order of paragraphs inside Results unchanged.",
         "expected_effect": "Evidence is presented before interpretation (Introduction > Methods > Results > "
                            "Discussion > Conclusion).",
         "author_confirm": "Check that any cross-references to section numbers are updated after the move."},
        {"id": "E3", "issue_ids": ["D3"], "action": "qualify_claim",
         "source": {"location": "§Discussion ¶4", "paragraph": s_causal["paragraph"],
                    "sentence": s_causal["id"], "anchor": s_causal["text"]},
         "target": {"location": "§Discussion ¶4 (in place)"},
         "instruction": "In the Discussion sentence that says sleep architecture 'causes' the difference, replace the "
                        "causal verb with an associational hedge and add one clause stating that the cross-sectional "
                        "survey cannot establish causation; do not introduce new data or citations.",
         "before": s_causal["text"],
         "after": "Sleep architecture may be associated with the observed difference in recall, although the "
                  "cross-sectional survey cannot establish causation.",
         "expected_effect": "The claim matches the inferential reach of the design.",
         "author_confirm": "Confirm whether sleep architecture was measured; if not, delete the mechanism sentence "
                           "instead of hedging it."},
        {"id": "E4", "issue_ids": ["D4"], "action": "remove_redundant",
         "source": {"location": "§Discussion ¶2", "paragraph": s_dup_disc["paragraph"],
                    "sentence": s_dup_disc["id"], "anchor": s_dup_disc["text"]},
         "target": {"location": "§Discussion ¶2 (replace or delete the repeated sentence)"},
         "instruction": "Delete the verbatim repeated sentence in the Discussion or replace it with a short "
                        "cross-reference to the Introduction, keeping the citation [1] where the claim is first made.",
         "before": s_dup_disc["text"],
         "after": "As introduced above, sleep is essential for memory consolidation [1].",
         "expected_effect": "The repetition is removed without losing the citation or the argument.",
         "author_confirm": "Decide whether the Discussion needs a cross-reference or an interpretation of the claim."},
        {"id": "E5", "issue_ids": ["D5"], "action": "add_transition",
         "source": {"location": "§Results ¶1 first sentence", "paragraph": s_transition["paragraph"],
                    "sentence": s_transition["id"], "anchor": s_transition["text"]},
         "target": {"location": "Start of §Results (before the first sentence)"},
         "instruction": "Add one linking sentence at the start of §Results that states why the results follow from "
                        "the preceding section (e.g., 'To examine whether sleep duration was associated with recall "
                        "accuracy, we report ...'); do not add new data or citations.",
         "after": "To examine whether sleep duration was associated with recall accuracy, we next report the "
                  "observed group difference.",
         "expected_effect": "The section boundary has an explicit forward link (re-check after E2 moves Results).",
         "author_confirm": "Re-check this transition after E2, because the neighbouring section changes."},
        {"id": "E6", "issue_ids": ["D6"], "action": "qualify_claim",
         "source": {"location": "§Conclusion ¶1 first sentence", "paragraph": s_concl["paragraph"],
                    "sentence": s_concl["id"], "anchor": s_concl["text"]},
         "target": {"location": "§Conclusion ¶1 (in place)"},
         "instruction": "In the Conclusion, replace the universal causal claim ('drives ... in all populations') "
                        "with a hedged association limited to this sample, and add one limitation sentence naming the "
                        "cross-sectional, single-site design and self-reported sleep; do not add new data.",
         "before": s_concl["text"],
         "after": "In this sample, longer sleep duration was associated with higher recall accuracy; the "
                  "cross-sectional, single-site design limits causal and general claims.",
         "expected_effect": "The conclusion stays within the data and the sampling frame and states its limits.",
         "author_confirm": "Confirm the sampling frame and that sleep was self-reported before accepting the wording."},
        {"id": "E7", "issue_ids": ["D7"], "action": "shorten",
         "source": {"location": "§Conclusion ¶1 second sentence", "paragraph": s_new_num["paragraph"],
                    "sentence": s_new_num["id"], "anchor": s_new_num["text"]},
         "target": {"location": "§Conclusion ¶1 (in place)"},
         "instruction": "Rewrite or delete the Conclusion sentence containing '30%' and '0.11' because those values "
                        "do not appear in Results; if retained in the argument, keep only figures reported in "
                        "Results (0.82, 0.71, p = 0.003).",
         "before": s_new_num["text"],
         "after": "Participants showed higher recall accuracy after a full night of sleep than after restricted "
                  "sleep (0.82 vs 0.71).",
         "expected_effect": "No new evidence appears in the Conclusion; the closing only restates reported results.",
         "author_confirm": "If 30% is a real result, report it in Results with its denominator instead."},
    ]
    for e in edits:
        e["depends_on"] = []
        e["priority"] = 1
    edit_plan = {
        "case_id": diagnosis["case_id"],
        "principle": "Locator-targeted edits only; no wholesale rewrite; no new facts/numbers/citations; the "
                     "manuscript is left untouched and the author decides accept/partial/reject per edit.",
        "edits": edits,
        "ordering": [f"E{i}" for i in range(1, 8)],
        "not_changed": ["Manuscript text (proposals only)", "References", "Reported numbers 0.82, 0.71, p = 0.003, n = 48"],
    }
    return diagnosis, edit_plan


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="work")
    args = ap.parse_args()
    work_root = Path(args.work).resolve()
    root = work_root / "_selfcheck"
    if root.exists():
        shutil.rmtree(root)
    inp = root / "input"
    work = root / "work"
    out = root / "output"
    for d in (inp, work, out):
        d.mkdir(parents=True, exist_ok=True)
    (inp / "manuscript.md").write_text(MANUSCRIPT, encoding="utf-8")
    (inp / "task.md").write_text("Synthetic structural diagnosis case (not a hidden case).\n", encoding="utf-8")
    write_json(inp / "case.json", {
        "case_id": "SYN-STRUCT-001",
        "task_instruction": "Diagnose the structural problems of the manuscript and deliver an executable edit plan.",
        "output_contract": ["case_id", "status", "deliverable", "preserved_facts", "evidence_map",
                            "change_log", "version_boundary", "diagnosis", "edit_plan", "coverage"],
    })
    run("probe_env.py", "--work", work)
    run("discover.py", "--input", inp, "--work", work)
    run("extract_manuscript.py", "--input", inp, "--work", work)
    run("analyze_structure.py", "--work", work)
    ctx = read_json(work / "case_context.json", {})
    doc = read_json(work / "manuscript.json", {})
    analysis = read_json(work / "analysis.json", {})
    check(ctx.get("manuscript_relpath") == "manuscript.md", "discover: manuscript selected", ctx.get("manuscript_relpath"))
    check(doc.get("title", "").startswith("Sleep Duration"), "extract: title detected", doc.get("title"))
    roles = [s.get("root_role") for s in doc.get("sections", [])]
    check("methods" in roles and "results" in roles and "discussion" in roles, "extract: section roles", roles)
    check(doc.get("stats", {}).get("sentences", 0) >= 20, "extract: sentences split", doc.get("stats"))
    cc = analysis.get("category_counts", {})
    check(all(cc.get(c, 0) >= 1 for c in ["research_question_alignment", "section_structure", "argument_chain",
                                         "paragraph_relations", "redundancy", "conclusion_boundary"]),
          "analyze: candidates fired in all six categories", cc)
    dets = {c["detector"] for c in analysis.get("candidates", [])}
    for det in ["order_discussion_before_results", "contribution_not_echoed", "causal_claim_in_observational_design",
                "duplicate_sentence", "abrupt_section_transition", "universal_or_proof_language",
                "new_number_in_conclusion", "no_limitations_discussion"]:
        check(det in dets, f"analyze: detector {det} fired")

    diagnosis, edit_plan = build_diagnosis(work)
    write_json(work / "diagnosis.json", diagnosis)
    write_json(work / "edit_plan.json", edit_plan)
    r = run("validate.py", "--work", work, expect=(0, 2))
    v = read_json(work / "validation.json", {})
    check(r.returncode == 0 and v.get("status") == "ok", "validate: positive diagnosis passes",
          f"rc={r.returncode} fails={[c['id'] for c in v.get('checks', []) if c['status'] == 'fail']}")
    check(len(v.get("checks", [])) >= 16, "validate: all check groups executed", len(v.get("checks", [])))

    r = run("assemble.py", "--work", work, "--out", out, expect=(0, 2))
    result = read_json(out / "result.json", {})
    for k in ["case_id", "status", "deliverable", "preserved_facts", "evidence_map", "change_log",
              "version_boundary", "diagnosis", "edit_plan", "coverage"]:
        check(k in result, f"assemble: result has contract field {k}")
    check(result.get("case_id") == "SYN-STRUCT-001", "assemble: case_id preserved", result.get("case_id"))
    check(result.get("status") in ("ok", "partial"), "assemble: status honest", result.get("status"))
    check((out / "structural_review.md").exists() and (out / "structural_review.md").stat().st_size > 2000,
          "assemble: structural_review.md written")
    md = (out / "structural_review.md").read_text(encoding="utf-8") if (out / "structural_review.md").exists() else ""
    check(all(i["id"] in md for i in diagnosis["issues"]), "assemble: all issue ids appear in the review")
    check("Six-dimension coverage" in md and "Executable edit plan" in md, "assemble: review has coverage and edit plan")
    check((out / "edit_plan.json").exists() and (out / "diagnosis.json").exists(),
          "assemble: structured diagnosis/edit plan copied to output")
    check((out / "evidence_map.json").exists() and (out / "preserved_facts.json").exists(),
          "assemble: evidence map and preserved facts written")
    check(result.get("change_log", {}).get("manuscript_modified") is False,
          "assemble: change log states the manuscript was not modified")
    check(len(result.get("diagnosis", [])) == 7, "assemble: 7 issues in result", len(result.get("diagnosis", [])))

    # ================= negative tests
    def neg(name, diag_mut=None, edit_mut=None, expect_ids=()):
        nroot = root / f"neg_{name}"
        if nroot.exists():
            shutil.rmtree(nroot)
        nwork = nroot / "work"
        shutil.copytree(work, nwork)
        d = read_json(nwork / "diagnosis.json")
        e = read_json(nwork / "edit_plan.json")
        if diag_mut:
            diag_mut(d)
        if edit_mut:
            edit_mut(e)
        write_json(nwork / "diagnosis.json", d)
        write_json(nwork / "edit_plan.json", e)
        rr = run("validate.py", "--work", nwork, expect=2)
        vv = read_json(nwork / "validation.json", {})
        fails = [c["id"] for c in vv.get("checks", []) if c["status"] == "fail"]
        check(rr.returncode == 2 and any(f in fails for f in expect_ids),
              f"neg: {name} rejected", f"rc={rr.returncode} fails={fails}")

    def mut_fabricated_anchor(d):
        d["issues"][0]["location"]["anchor"] = "This sentence was never written in the manuscript at all."

    def mut_unknown_para(d):
        d["issues"][0]["location"]["paragraph"] = "P999"
        d["issues"][0]["location"]["sentence"] = "P999.S1"
        d["issues"][0]["location"]["anchor"] = "This sentence was never written in the manuscript at all."

    def mut_missing_cov(d):
        d["coverage"].pop("redundancy")

    def mut_bad_category(d):
        d["issues"][0]["category"] = "style_preference"

    def mut_generic(e):
        e["edits"][4]["instruction"] = "Please improve the clarity and flow."

    def mut_new_number(e):
        e["edits"][2]["after"] = "Sleep architecture explains 0.99 of the observed difference in recall."

    def mut_unknown_issue(e):
        e["edits"][0]["issue_ids"] = ["D99"]

    def mut_fabricated_edit_anchor(e):
        e["edits"][3]["source"]["anchor"] = "A sentence that does not exist in the manuscript."

    def mut_no_target(e):
        e["edits"][1]["target"] = {}

    def mut_wholesale(e):
        e["edits"][5]["instruction"] = "Rewrite the entire manuscript to improve clarity and flow."

    def mut_after_long(e):
        e["edits"][5]["after"] = " ".join(["This is a very long replacement sentence about sleep and memory."] * 20)

    neg("fabricated_anchor", diag_mut=mut_fabricated_anchor, expect_ids=["V04_anchors"])
    neg("unknown_paragraph", diag_mut=mut_unknown_para, expect_ids=["V04_anchors"])
    neg("missing_coverage", diag_mut=mut_missing_cov, expect_ids=["V06_coverage"])
    neg("bad_category", diag_mut=mut_bad_category, expect_ids=["V03_issue_schema"])
    neg("generic_advice", edit_mut=mut_generic, expect_ids=["V10_edit_executable"])
    neg("new_number_in_after", edit_mut=mut_new_number, expect_ids=["V12_no_new_facts"])
    neg("unknown_issue_link", edit_mut=mut_unknown_issue, expect_ids=["V13_issue_edit_links"])
    neg("fabricated_edit_anchor", edit_mut=mut_fabricated_edit_anchor, expect_ids=["V09_edit_anchors"])
    neg("missing_target", edit_mut=mut_no_target, expect_ids=["V11_edit_targets"])
    neg("wholesale_rewrite", edit_mut=mut_wholesale, expect_ids=["V12_no_new_facts"])
    neg("long_after", edit_mut=mut_after_long, expect_ids=["V12_no_new_facts"])

    passed = sum(1 for r in RESULTS if r["ok"])
    total = len(RESULTS)
    write_json(root / "selfcheck_report.json", {"passed": passed, "total": total, "checks": RESULTS})
    print(f"\nRESULT: {'PASS' if passed == total else 'FAIL'} ({passed}/{total} checks)")
    if passed != total:
        print("Failed:", [r["name"] for r in RESULTS if not r["ok"]])
    return 0 if passed == total else 2


if __name__ == "__main__":
    raise SystemExit(main())
