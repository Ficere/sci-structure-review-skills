#!/usr/bin/env python3
"""selfcheck.py — end-to-end synthetic test for the manuscript quality-review skill.

Runs probe -> read_case -> segment -> prescreen, builds a findings.json from
the prescreen candidates (accepting/refining/rejecting per rule) plus several
agent-authored findings, then builds the report and exercises schema/locator/
coverage negatives.  Synthetic materials only, never an official case.

Usage:
  python3 selfcheck.py --work /app/work/_selfcheck
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE if (HERE / "prescreen.py").exists() else HERE / "scripts"
sys.path.insert(0, str(SCRIPTS))
import doclib as dl  # noqa: E402

MANUSCRIPT = """# Interleukin-6 blockade restores CD8+ T-cell function in solid tumors

## Abstract

IL-6 signaling promotes CD8+ T-cell exhaustion in solid tumors. In this single-arm, open-label study, we enrolled 42 patients with advanced solid tumors. Anti-IL-6 treatment increased IFN-γ+ CD8+ T cells from 12.5% to 24.0% (p = 0.03). These results demonstrate that IL-6 blockade reverses T-cell exhaustion in patients with solid tumors.

## Introduction

IL-6 is a key driver of T-cell exhaustion in chronic inflammation and cancer [1]. Previous studies have shown that IL-6 signaling mediates resistance to checkpoint blockade [2]. The role of IL-6 in checkpoint blockade resistance has also been described (Smith et al., 2020). Here we asked whether IL-6 blockade improves CD8+ T-cell function in patients with advanced solid tumors.

## Methods

### Participants

We enrolled 40 patients with advanced solid tumors between January 2019 and December 2020 (single-arm, open-label design). All patients received anti-IL-6 antibody every two weeks for 12 weeks.

### Flow cytometry

Peripheral blood mononuclear cells were collected at baseline and week 12. Cells were stained with antibodies against CD8, IFN-γ and PD-1 and analyzed on a flow cytometer.

### Statistical analysis

Data were compared using two-sided t tests; p < 0.05 was considered significant.

### Animals

Mice were housed under specific-pathogen-free conditions and received anti-IL-6 antibody or isotype control.

## Results

In a cohort of 42 patients, anti-IL-6 treatment increased IFN-γ+ CD8+ T cells from 12.5% to 24.0% (p = 0.03). Tumor-infiltrating CD8+ T cells showed reduced PD-1 expression after treatment (mean fluorescence intensity 1,240 vs 1,810; p = 0.04). The change in PD-1 expression was not significant (p = 0.02). These results demonstrate that IL-6 blockade reverses exhaustion [3].

## Discussion

Our findings demonstrate that IL-6 blockade reverses T-cell exhaustion and suggest this therapy could cure solid tumors. IL-6 blockade may therefore be a universal strategy for all patients with solid tumors.

## References

[1] Synthetic reference on IL-6 and T-cell exhaustion. Journal of Synthetic Immunology (2018).

[2] Synthetic reference on checkpoint blockade resistance. Journal of Synthetic Oncology (2019).

[4] Synthetic reference on T-cell metabolism. Journal of Synthetic Immunology (2021).
"""

CASE = {
    "case_id": "SELFCHECK-REVIEW-01",
    "task_instruction": "Six-facet quality review of the supplied full manuscript text.",
    "output_contract": {
        "case_id": "keep",
        "review_report": "structured review report",
        "findings": "typed findings list with quote/locator/rationale/evidence/fix",
        "evidence_map": "evidence/locator index",
        "coverage": "six-facet coverage statement",
    },
}

# rules whose candidates are confirmed findings; rules whose candidates stay needs_review;
# everything else is rejected and logged as suppressed (false-positive control).
ACCEPT_RULES = {
    "R2_missing_ethics", "R2_missing_consent", "R2_missing_data_availability",
    "R3_numeric_inconsistency", "R3_significance_mismatch",
    "R4_no_dispersion", "R4_no_test_name", "R4_no_sample_size", "R4_no_effect_size",
    "R5_no_control", "R5_no_eligibility", "R5_no_replication",
    "R6_causal_overclaim", "R6_no_limitations", "R6_overgeneralization",
    "R7_missing_ref", "R7_uncited_ref", "R7_unmatched_ref", "R7_no_ref_list",
}
NEEDS_REVIEW_RULES = {
    "R2_missing_funding", "R2_missing_conflict", "R2_missing_registration", "R2_missing_trial_registration",
    "R5_no_randomization", "R5_no_blinding", "R5_no_power", "R7_claim_needs_check",
    "R3_abstract_value",
}


class Checker:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.lines = []

    def check(self, name, cond, detail=""):
        ok = bool(cond)
        self.passed += 1 if ok else 0
        self.failed += 0 if ok else 1
        mark = "ok  " if ok else "FAIL"
        self.lines.append(f"[{mark}] {name}" + (f" — {detail}" if detail else ""))
        print(self.lines[-1], flush=True)
        return ok


def run(script, args, env):
    p = subprocess.run([sys.executable, str(SCRIPTS / script)] + args, capture_output=True, text=True, env=env)
    return p.returncode, p.stdout, p.stderr


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")


def index_helpers(index):
    sents = {}
    for b in index.get("blocks", []):
        if b["kind"] == "paragraph":
            for s in b.get("sentences", []):
                sents[s["id"]] = dict(s, pid=b["pid"], section=b["section"],
                                      line_start=b["line_start"], line_end=b["line_end"], para=b["text"])

    def loc_of(s):
        return {"paragraph_id": s["pid"], "section": s["section"], "line_start": s["line_start"],
                "line_end": s["line_end"], "sentence_id": s["id"]}

    def find_sent(snippet):
        for sid, s in sents.items():
            if snippet in s["text"]:
                return s
        return None
    return sents, loc_of, find_sent


def build_findings(prescreen, index):
    sents, loc_of, find_sent = index_helpers(index)
    findings, decisions, suppressed = [], {}, []
    fid = 0

    def nf():
        nonlocal fid
        fid += 1
        return f"F{fid:02d}"

    for c in prescreen["candidates"]:
        rule = c["rule"]
        if rule in ACCEPT_RULES:
            decisions[c["id"]] = "accepted"
            f = {"id": nf(), "facet": c["facet"], "check_item": c["check_item"], "type": c["type"],
                 "severity": c["severity"], "status": "confirmed", "title": c["title"],
                 "quote": c["quote"] if not c["absent"] else "", "absent": bool(c["absent"]),
                 "locator": dict(c["locator"]), "rationale": c["rationale"],
                 "evidence": c["evidence"] or c["rationale"], "suggested_fix": c["suggested_fix"],
                 "confidence": c["confidence"], "needs_human_review": bool(c["needs_human_review"]),
                 "source_candidate": c["id"]}
            findings.append(f)
        elif rule in NEEDS_REVIEW_RULES:
            decisions[c["id"]] = "needs_review"
            f = {"id": nf(), "facet": c["facet"], "check_item": c["check_item"], "type": c["type"],
                 "severity": c["severity"], "status": "needs_review", "title": c["title"],
                 "quote": c["quote"] if not c["absent"] else "", "absent": bool(c["absent"]),
                 "locator": dict(c["locator"]), "rationale": c["rationale"],
                 "evidence": c["evidence"] or "prescreen rule " + rule,
                 "suggested_fix": c["suggested_fix"], "confidence": c["confidence"],
                 "needs_human_review": True, "source_candidate": c["id"]}
            findings.append(f)
        else:
            decisions[c["id"]] = "rejected"
            suppressed.append({"candidate_id": c["id"], "facet": c["facet"],
                               "reason": f"Rule {rule}: not retained as a confirmed defect after reviewing the quoted "
                                         f"context (see candidate rationale)."})

    # agent-authored findings (semantic / not rule-catchable)
    s = find_sent("IL-6 is a key driver")
    findings.append({"id": nf(), "facet": "citation_support", "check_item": "citation_claim_support",
                     "type": "citation_claim_mismatch", "severity": "major", "status": "needs_review",
                     "title": "'Key driver' claim attributed to [1] cannot be confirmed without the cited paper",
                     "quote": s["text"], "absent": False, "locator": loc_of(s),
                     "rationale": "The opening claim cites [1]; the cited source text is not in the input, so whether it "
                                  "reports causal or associative evidence cannot be determined. Flagged for verification.",
                     "evidence": "cited source [1] not supplied (reference list gives only a title)",
                     "suggested_fix": "Verify the claim against [1]; if it reports association only, soften 'key driver'.",
                     "confidence": "low", "needs_human_review": True})
    s = find_sent("All patients received anti-IL-6 antibody")
    findings.append({"id": nf(), "facet": "methods_design", "check_item": "control_setting",
                     "type": "missing_control_group", "severity": "minor", "status": "confirmed",
                     "title": "Single-arm design has no concurrent comparator although comparative claims are made",
                     "quote": s["text"], "absent": False, "locator": loc_of(s),
                     "rationale": "All patients received anti-IL-6 antibody (single-arm); no concurrent control group "
                                  "exists for the human comparison, which should be stated explicitly.",
                     "evidence": "single-arm design (P003-S1); no patient comparator; isotype control only in mice",
                     "suggested_fix": "State that this was a single-arm study without a concurrent control and frame the "
                                      "comparison as within-patient change.",
                     "confidence": "medium", "needs_human_review": False})
    s = find_sent("Data were compared using two-sided t tests")
    findings.append({"id": nf(), "facet": "statistics_reporting", "check_item": "statistical_methods",
                     "type": "underreported_statistics", "severity": "minor", "status": "confirmed",
                     "title": "Statistical section does not state n or how paired measurements were handled",
                     "quote": s["text"], "absent": False, "locator": loc_of(s),
                     "rationale": "The section names only t tests and alpha; it does not state n per comparison or how the "
                                  "paired baseline-vs-week-12 design was analysed.",
                     "evidence": "quote names only two-sided t tests and p < 0.05",
                     "suggested_fix": "State paired/unpaired test per comparison, n for each analysis, and effect size with CI.",
                     "confidence": "high", "needs_human_review": False})
    s = find_sent("mean fluorescence intensity 1,240")
    findings.append({"id": nf(), "facet": "fact_consistency", "check_item": "units_and_terms",
                     "type": "missing_units", "severity": "minor", "status": "confirmed",
                     "title": "Mean fluorescence intensity values are reported without units",
                     "quote": s["text"], "absent": False, "locator": loc_of(s),
                     "rationale": "MFI values 1,240 vs 1,810 are given without units/scale, so they cannot be reproduced.",
                     "evidence": "quote reports MFI values without a unit",
                     "suggested_fix": "Add the unit/scale for MFI and how values were normalised.",
                     "confidence": "high", "needs_human_review": False})
    coverage = {
        "facets": {
            "fact_consistency": {"checked": True, "scope": "Counts/percentages across Abstract/Methods/Results; units and internal consistency."},
            "citation_support": {"checked": True, "scope": "Numeric/author-year citations vs reference list; uncited refs; claim attribution flagged needs_review where cited text unavailable."},
            "methods_design": {"checked": True, "scope": "Design, control, eligibility, randomisation, blinding, power, replication statements."},
            "statistics_reporting": {"checked": True, "scope": "Test name, n, effect size/CI, dispersion, multiple comparisons, significance wording vs p value."},
            "argument_chain": {"checked": True, "scope": "Causal/absolute language vs single-arm design, generalisation, limitations, aim alignment."},
            "academic_compliance": {"checked": True, "scope": "Core sections, ethics/consent, data availability, funding, competing interests."},
        },
        "not_checked_items": ["Target-journal formatting (no guidelines supplied).",
                              "External verification of cited papers / raw-data reanalysis (sources not supplied)."],
    }
    return {"schema_version": "1.0", "review_scope": "Six-facet manuscript quality review.",
            "candidate_decisions": decisions, "suppressed": suppressed, "findings": findings}, coverage, sents


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default=None)
    args = ap.parse_args()
    if args.work:
        work = Path(args.work)
    elif Path("/app").exists() and os.access("/app", os.W_OK):
        work = Path("/app/work/_selfcheck")
    else:
        work = Path.cwd() / "work" / "selfcheck"
    if work.exists():
        shutil.rmtree(work)
    inp = work / "input"
    (inp / "materials").mkdir(parents=True, exist_ok=True)
    (inp / "materials" / "manuscript-fulltext.md").write_text(MANUSCRIPT, encoding="utf-8")
    write_json(inp / "case.json", CASE)
    (inp / "task.md").write_text("# Synthetic self-check\nSix-facet review of the manuscript.\n", encoding="utf-8")
    w = work / "w"
    w.mkdir(parents=True, exist_ok=True)
    out = work / "out"
    out.mkdir(exist_ok=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    C = Checker()

    rc, so, se = run("probe_env.py", ["--work", str(w)], env)
    C.check("probe_env", rc == 0 and (w / "env_report.json").exists(), f"rc={rc}")
    rc, so, se = run("read_case.py", ["--input", str(inp), "--work", str(w)], env)
    inv = json.loads((w / "case_inventory.json").read_text()) if (w / "case_inventory.json").exists() else {}
    C.check("read_case detects manuscript + contract",
            rc == 0 and inv.get("manuscript_path") == "materials/manuscript-fulltext.md"
            and set(CASE["output_contract"]) <= set(inv.get("output_contract_keys", [])),
            f"ms={inv.get('manuscript_path')}")
    rc, so, se = run("segment_manuscript.py", ["--input", str(inp), "--work", str(w)], env)
    idx = json.loads((w / "manuscript_index.json").read_text()) if (w / "manuscript_index.json").exists() else {}
    smap = json.loads((w / "section_map.json").read_text()) if (w / "section_map.json").exists() else {}
    C.check("segment_manuscript structure",
            rc == 0 and len(idx.get("paragraph_ids", [])) == 11 and smap.get("missing_core") == []
            and {"ethics", "data_availability", "funding", "conflicts"} <= set(smap.get("missing_compliance", [])),
            f"rc={rc} paras={len(idx.get('paragraph_ids', []))} missing_compliance={smap.get('missing_compliance')}")
    C.check("subsections inherit methods",
            any(b.get("section") == "methods" and b.get("section_heading") == "Statistical analysis"
                for b in idx.get("blocks", [])), "")

    rc, so, se = run("prescreen.py", ["--input", str(inp), "--work", str(w)], env)
    pc = json.loads((w / "prescreen.json").read_text()) if (w / "prescreen.json").exists() else {}
    cands = pc.get("candidates", [])
    facets_hit = set(pc.get("counts", {}).get("by_facet", {}).keys())
    hit_facets = {f for f, n in (pc.get("counts", {}).get("by_facet", {}) or {}).items() if n > 0}
    C.check("prescreen covers all six facets", rc == 0 and hit_facets == set(facets_hit) and len(hit_facets) == 6
            and len(cands) >= 18, f"rc={rc} candidates={len(cands)} by_facet={pc.get('counts', {}).get('by_facet')}")
    types = {c["type"] for c in cands}
    C.check("prescreen key defect types",
            {"missing_ethics_statement", "numeric_inconsistency", "significance_mismatch", "citation_missing_reference",
             "reference_not_cited", "citation_unmatched_reference", "causal_overclaim", "limitations_not_stated",
             "missing_eligibility_criteria", "missing_dispersion"} <= types,
            f"types={sorted(types)}")
    full = dl.normalize_ws(MANUSCRIPT)
    C.check("prescreen quotes are verbatim (non-absent)",
            all(dl.normalize_ws(c["quote"]) in full for c in cands if not c["absent"]),
            f"non-absent={sum(1 for c in cands if not c['absent'])}")
    C.check("prescreen candidate ids unique", len({c["id"] for c in cands}) == len(cands), "")

    fdoc, cov, sents = build_findings(pc, idx)
    write_json(w / "findings.json", fdoc)
    write_json(w / "coverage.json", cov)
    rc, so, se = run("validate_findings.py", ["--work", str(w), "--out", str(w / "validation.json")], env)
    C.check("validate findings PASS", rc == 0 and "RESULT: PASS" in so, f"rc={rc} {so.strip().splitlines()[-1] if so.strip() else ''}")
    val = json.loads((w / "validation.json").read_text()) if (w / "validation.json").exists() else {}
    C.check("findings from all six facets + statuses",
            all(val.get("counts", {}).get("by_facet", {}).get(f, 0) > 0 for f in facets_hit)
            and val.get("counts", {}).get("confirmed", 0) >= 12
            and val.get("counts", {}).get("needs_review", 0) >= 5
            and val.get("counts", {}).get("decisions_recorded") == len(cands),
            f"counts={ {k: val.get('counts', {}).get(k) for k in ('confirmed', 'needs_review', 'decisions_recorded', 'candidates_total')} }")

    rc, so, se = run("build_report.py", ["--work", str(w), "--outdir", str(out), "--input", str(inp)], env)
    C.check("build_report PASS", rc == 0 and "FINALIZE PASS" in so, f"rc={rc} {se.strip()[:100]}")
    for f in ("review_report.md", "findings.json", "findings.csv", "coverage.json", "evidence_index.json", "result.json"):
        if not (out / f).exists() or (out / f).stat().st_size < 50:
            C.check(f"deliverable {f}", False, "missing/empty")
    C.check("deliverables exist", all((out / f).exists() and (out / f).stat().st_size > 50 for f in (
        "review_report.md", "findings.json", "findings.csv", "coverage.json", "evidence_index.json", "result.json")), "")
    res = json.loads((out / "result.json").read_text()) if (out / "result.json").exists() else {}
    C.check("result contract fields",
            res.get("case_id") == "SELFCHECK-REVIEW-01" and all(k in res for k in CASE["output_contract"])
            and res.get("review_report") == "review_report.md" and res.get("findings") == "findings.json"
            and res.get("evidence_map") == "evidence_index.json" and res.get("coverage") == "coverage.json",
            f"report={res.get('review_report')} findings={res.get('findings')} evidence={res.get('evidence_map')} coverage={res.get('coverage')}")
    C.check("result gate + checks", (res.get("checks") or {}).get("gate") == "PASS"
            and (res.get("checks") or {}).get("all_six_facets_reported") is True
            and (res.get("checks") or {}).get("all_quotes_verified") is True
            and (res.get("checks") or {}).get("all_candidates_decided") is True,
            f"checks={res.get('checks')}")
    report = (out / "review_report.md").read_text() if (out / "review_report.md").exists() else ""
    C.check("report has all facets + sections",
            all(f"### {f}" in report for f in facets_hit) and "## Coverage of required checks" in report
            and "## Items marked needs_review" in report and "## False-positive control" in report
            and "## Scope, limitations and what was not checked" in report,
            f"len={len(report)}")
    ev = json.loads((out / "evidence_index.json").read_text()) if (out / "evidence_index.json").exists() else {}
    C.check("evidence index covers findings",
            len(ev.get("findings", [])) == len(fdoc["findings"])
            and all(f.get("quote_verified") in (True, None) for f in ev.get("findings", [])), "")
    cov_out = json.loads((out / "coverage.json").read_text()) if (out / "coverage.json").exists() else {}
    C.check("coverage output all six facets", len(cov_out.get("facets", {})) == 6 and cov_out.get("all_facets_checked") is True, "")

    # ---- negatives --------------------------------------------------------
    def run_case(tag, fdoc_mod=None, cov_mod=None, expect_code=None):
        tagdir = work / tag
        if tagdir.exists():
            shutil.rmtree(tagdir)
        tagdir.mkdir(parents=True)
        args = ["--work", str(w), "--outdir", str(tagdir), "--input", str(inp)]
        if fdoc_mod is not None:
            p = work / f"{tag}_findings.json"
            write_json(p, fdoc_mod)
            args += ["--findings", str(p)]
        if cov_mod is not None:
            p = work / f"{tag}_coverage.json"
            write_json(p, cov_mod)
            args += ["--coverage", str(p)]
        rc, so, se = run("build_report.py", args, env)
        return rc, so, expect_code

    neg = copy.deepcopy(fdoc)
    neg["findings"][0]["quote"] = "This sentence is definitely not in the manuscript."
    neg["findings"][0]["absent"] = False
    rc, so, code = run_case("neg_quote", neg, None)
    C.check("negative: wrong quote rejected", rc != 0 and "E_FINDING_QUOTE" in so, f"rc={rc}")

    neg2 = copy.deepcopy(fdoc)
    fq = next(f for f in neg2["findings"] if not f.get("absent") and f.get("locator", {}).get("paragraph_id"))
    other_pid = "P001" if fq["locator"]["paragraph_id"] != "P001" else "P002"
    fq["locator"]["paragraph_id"] = other_pid
    fq["locator"]["section"] = "abstract" if other_pid == "P001" else "introduction"
    fq["locator"]["line_start"] = 5
    rc, so, code = run_case("neg_locator", neg2, None)
    C.check("negative: wrong paragraph locator rejected", rc != 0 and "E_FINDING_LOCATOR" in so, f"rc={rc}")

    cov_missing = copy.deepcopy(cov)
    cov_missing["facets"].pop("methods_design")
    rc, so, code = run_case("neg_coverage_facet", copy.deepcopy(fdoc), cov_missing)
    C.check("negative: missing facet coverage rejected", rc != 0 and "E_COVERAGE_FACET" in so, f"rc={rc}")

    cov_lie = copy.deepcopy(cov)
    cov_lie["facets"]["methods_design"] = {"checked": False, "not_checked_reason": "skipped"}
    rc, so, code = run_case("neg_coverage_lie", copy.deepcopy(fdoc), cov_lie)
    C.check("negative: unchecked facet with confirmed findings rejected",
            rc != 0 and "E_COVERAGE_CONTRADICTION" in so, f"rc={rc}")

    cov_false_no_reason = copy.deepcopy(cov)
    cov_false_no_reason["facets"]["methods_design"] = {"checked": False}
    rc, so, code = run_case("neg_coverage_reason", copy.deepcopy(fdoc), cov_false_no_reason)
    C.check("negative: unchecked facet without reason rejected", rc != 0 and "E_COVERAGE_REASON" in so, f"rc={rc}")

    neg_dup = copy.deepcopy(fdoc)
    dup = copy.deepcopy(next(f for f in neg_dup["findings"] if f["status"] == "confirmed" and not f.get("absent")))
    dup["id"] = "F99"
    dup.pop("source_candidate", None)
    neg_dup["findings"].append(dup)
    rc, so, code = run_case("neg_dup", neg_dup, None)
    C.check("negative: duplicate finding rejected", rc != 0 and "E_FINDING_DUP" in so, f"rc={rc}")

    neg_ev = copy.deepcopy(fdoc)
    fe = next(f for f in neg_ev["findings"] if f["status"] == "confirmed")
    fe["evidence"] = ""
    rc, so, code = run_case("neg_evidence", neg_ev, None)
    C.check("negative: confirmed without evidence rejected", rc != 0 and "E_FINDING_EVIDENCE" in so, f"rc={rc}")

    neg_fix = copy.deepcopy(fdoc)
    ff = next(f for f in neg_fix["findings"] if f["status"] == "confirmed")
    ff["suggested_fix"] = ""
    rc, so, code = run_case("neg_fix", neg_fix, None)
    C.check("negative: confirmed without fix rejected", rc != 0 and "E_FINDING_FIX" in so, f"rc={rc}")

    neg_dec = copy.deepcopy(fdoc)
    any_pc = next(iter(neg_dec["candidate_decisions"]))
    neg_dec["candidate_decisions"][any_pc] = "maybe"
    rc, so, code = run_case("neg_decision", neg_dec, None)
    C.check("negative: bad candidate decision rejected", rc != 0 and "E_DECISION_VALUE" in so, f"rc={rc}")

    neg_sup = copy.deepcopy(fdoc)
    neg_sup["suppressed"] = [{"candidate_id": "PC09", "reason": ""}]
    rc, so, code = run_case("neg_suppressed", neg_sup, None)
    C.check("negative: suppression without reason rejected", rc != 0 and "E_SUPPRESSED_REASON" in so, f"rc={rc}")

    # warnings: accepted candidate without finding; rejected candidate confirmed
    wdoc = copy.deepcopy(fdoc)
    rejected = [k for k, v in wdoc["candidate_decisions"].items() if v == "rejected"]
    if rejected:
        target = rejected[0]
        # make sure no confirmed finding shares this candidate's (facet, quote), otherwise the
        # "accepted without finding" check is satisfied by the same-quote rule
        cand_q = dl.normalize_ws(next(c for c in pc["candidates"] if c["id"] == target)["quote"])
        collision = [f for f in wdoc["findings"]
                     if f["facet"] == next(c for c in pc["candidates"] if c["id"] == target)["facet"]
                     and dl.normalize_ws(f.get("quote", "")) == cand_q]
        for f in collision:
            wdoc["findings"].remove(f)
            if f.get("source_candidate"):
                wdoc["candidate_decisions"][f["source_candidate"]] = "rejected"
        wdoc["candidate_decisions"][target] = "accepted"
    rc, so, code = run_case("warn_accepted", wdoc, None)
    C.check("warning: accepted candidate without finding", rc == 0 and "W_ACCEPTED_NO_FINDING" in so, f"rc={rc}")

    # honest "not checked" facet is allowed when no confirmed findings exist for it
    ncov = copy.deepcopy(cov)
    ncov["facets"]["methods_design"] = {"checked": False, "not_checked_reason": "Methods page could not be parsed in this run; manual check requested."}
    nfdoc = copy.deepcopy(fdoc)
    nfdoc["findings"] = [f for f in nfdoc["findings"] if f["facet"] != "methods_design"]
    nfdoc["candidate_decisions"] = {k: v for k, v in nfdoc["candidate_decisions"].items()
                                    if k not in {c["id"] for c in pc["candidates"] if c["facet"] == "methods_design"}}
    rc, so, code = run_case("not_checked_ok", nfdoc, ncov)
    C.check("honest not-checked facet accepted (gate still PASS)", rc == 0 and "FINALIZE PASS" in so
            and "facets_checked=5/6" in so, f"rc={rc}")

    total = C.passed + C.failed
    print(f"\nRESULT: {'PASS' if C.failed == 0 else 'FAIL'} ({C.passed}/{total} checks)")
    if C.failed:
        print("failed checks:")
        for l in C.lines:
            if "FAIL" in l:
                print(" ", l)
    return 0 if C.failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
