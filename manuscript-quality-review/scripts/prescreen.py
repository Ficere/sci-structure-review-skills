#!/usr/bin/env python3
"""prescreen.py — deterministic prescreen of a manuscript into candidate
findings with exact quotes and stable locators (P001 / L.. / section).

The prescreen is a *checklist engine*, not a judge: every candidate carries a
rule id, confidence and `needs_human_review` so the reviewing agent can accept,
refine or reject it (and record that decision in findings.json's
`candidate_decisions`).  Absence findings (missing ethics statement etc.) have
`absent: true` and an empty quote.

Usage:
  python3 prescreen.py --input /input --work /app/work [--manuscript PATH]
  -> <work>/prescreen.json, <work>/prescreen.md
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import doclib as dl  # noqa: E402

FACETS = ["fact_consistency", "citation_support", "methods_design",
          "statistics_reporting", "argument_chain", "academic_compliance"]

TEST_RE = re.compile(r"\bt[- ]?tests?\b|\banova\b|\bchi[- ]?squared?\b|χ2|\bmann[- ]whitney\b|\bwilcoxon\b|"
                     r"\bkruskal[- ]wallis\b|\bfisher(?:'s)? exact\b|\blog[- ]rank\b|\bregression\b|"
                     r"\bmixed[- ]effects?\b|\blinear model\b|\bcox\b|\bkaplan[- ]meier\b|\bpermutation test\b|"
                     r"\bbootstrap\b|\bfriedman\b|\bspearman\b|\bpearson\b|\btukey\b|\bdunnett\b|\bchi-square\b|"
                     r"t 检验|方差分析|卡方|秩和|回归|log-rank|混合效应", re.IGNORECASE)
N_RE = re.compile(r"\bn\s*=\s*\d+|\bsample size\b|\b\d+\s+(?:patients|participants|mice|rats|subjects|samples|donors|"
                  r"specimens|animals|volunteers|cohorts)\b|样本量", re.IGNORECASE)
EFFECT_RE = re.compile(r"(?i:95\s*%\s*CI|confidence interval|effect size|odds ratio|hazard ratio|relative risk|"
                       r"cohen|eta squared|partial η|mean difference|效应量|置信区间)|\b(?:OR|HR|RR)\b|\bbeta\b|β")
DISPERSION_RE = re.compile(r"±|\bSD\b|standard deviation|\bSEM\b|standard error|\bIQR\b|interquartile|"
                           r"95\s*%\s*CI|confidence interval|标准差|标准误|四分位", re.IGNORECASE)
CORRECTION_RE = re.compile(r"multiple[- ]comparison|multiple testing|bonferroni|benjamini|false discovery|\bFDR\b|"
                           r"\bholm\b|\btukey\b|\bdunnett\b|多重比较|多重检验|校正", re.IGNORECASE)
P_RE = re.compile(r"\bp\s*([=<>])\s*(0?\.\d+)", re.IGNORECASE)
P_ANY_RE = re.compile(r"\bp\s*[=<>]\s*0?\.\d+", re.IGNORECASE)
HUMAN_RE = re.compile(r"\bpatients?\b|\bparticipants?\b|\bvolunteers?\b|\bhuman\b|\bsubjects?\b|\bhealthy donors?\b|"
                      r"患者|受试者|志愿者|健康人", re.IGNORECASE)
ANIMAL_RE = re.compile(r"\bmice\b|\bmouse\b|\brats?\b|\banimals?\b|\bmacaques?\b|\bzebrafish\b|\bxenograft\b|"
                       r"小鼠|大鼠|动物", re.IGNORECASE)
CONSENT_RE = re.compile(r"informed consent|written consent|consent|知情同意", re.IGNORECASE)
DATA_AVAIL_RE = re.compile(r"data availability|data (?:are|is|will be) available|data can be (?:obtained|accessed)|"
                           r"data sharing|publicly available|数据可用|数据可获取|数据共享", re.IGNORECASE)
FUNDING_RE = re.compile(r"\bfunding\b|\bfunded\b|\bgrant\b|supported by|资助|基金", re.IGNORECASE)
CONFLICT_RE = re.compile(r"conflict of interest|competing interests?|declaration of interests?|利益冲突", re.IGNORECASE)
TRIAL_RE = re.compile(r"clinical trial|randomi[sz]ed (?:trial|study)|trial registration|clinicaltrials\.gov|"
                      r"临床试验|注册", re.IGNORECASE)
REGISTRATION_RE = re.compile(r"\bNCT\d{8}\b|ISRCTN\d+|registration|registered|注册号|试验注册", re.IGNORECASE)
ETHICS_SECTION_RE = re.compile(r"ethic|irb|institutional review|approval|consent|伦理|知情同意", re.IGNORECASE)
INTERVENTION_RE = re.compile(r"\btreat(?:ed|ment|ing)?\b|\badminister(?:ed)?\b|\bantibod(?:y|ies)\b|\binhibitor\b|"
                             r"\bknock(?:down|out)\b|\boverexpress\w*\b|\bdrug\b|\bvaccine\b|\bintervention\b|"
                             r"\btherapy\b|\bsupplemented\b|\binjected\b|\btransplanted\b|治疗|给药|干预|注射|敲除|过表达", re.IGNORECASE)
CONTROL_RE = re.compile(r"\bcontrol(?:s|led)?\b|\bvehicle\b|\bplacebo\b|\bsham\b|\buntreated\b|\bcomparator\b|"
                        r"\bisotype\b|\bmock\b|\bwild[- ]type\b|\breference group\b|对照|安慰剂|载体|假手术", re.IGNORECASE)
COHORT_RE = re.compile(r"\bcohort\b|\bpatients?\b|\bparticipants?\b|\bretrospective\b|\bprospective\b|\benrolled\b|"
                       r"\bcase series\b|队列|入组|回顾性|前瞻性", re.IGNORECASE)
ELIG_RE = re.compile(r"inclusion criteria|exclusion criteria|\beligib(?:le|ility)\b|\bwere included if\b|"
                     r"纳入标准|排除标准", re.IGNORECASE)
RANDOM_RE = re.compile(r"randomi[sz]ed|randomly|随机", re.IGNORECASE)
BLIND_RE = re.compile(r"\bblind(?:ed|ing)?\b|\bdouble[- ]blind\b|盲法|设盲", re.IGNORECASE)
POWER_RE = re.compile(r"power (?:analysis|calculation)|sample size (?:calculation|justification)|"
                      r"a priori sample|功效分析|样本量估算|样本量计算", re.IGNORECASE)
INVITRO_RE = re.compile(r"\bin vitro\b|\bcell line\b|\bcells were (?:cultured|treated)\b|\bcultured\b|"
                        r"细胞系|体外培养", re.IGNORECASE)
REPLICATE_RE = re.compile(r"independent experiments|independent replicates|replicat(?:e|ed|es|ion)|triplicate|"
                          r"biological replicates?|独立重复|生物学重复|重复实验", re.IGNORECASE)
OBSERVATIONAL_RE = re.compile(r"single[- ]arm|observational|cross[- ]sectional|retrospective|case series|"
                              r"not randomi[sz]ed|non[- ]randomi[sz]ed|cohort study|单臂|观察性|横断面|回顾性|非随机", re.IGNORECASE)
CAUSAL_RE = re.compile(r"\bdemonstrat(?:e|es|ed|ing)\b|\bprove[sdn]?\b|\bcaus(?:e|es|ed|al)\b|\bdriv(?:e|es|en|ing)\b|"
                       r"\brevers(?:e|es|ed|ing|al)\b|\bcure[sd]?\b|\bsufficient\b|\bnecessary\b|\bestablish(?:es|ed)?\b|"
                       r"\bdetermin(?:e|es|ed)\b|证明|逆转|治愈|导致|驱动|决定性", re.IGNORECASE)
LIMIT_RE = re.compile(r"\blimitation|\blimitations\b|局限|不足之处|有待进一步", re.IGNORECASE)
AIM_RE = re.compile(r"\baim\b|\bobjective\b|\bwe asked\b|\bwe investigated\b|\bwe hypothesized\b|\bwhether\b|"
                    r"\bhere we\b|目的|假设|是否|本研究", re.IGNORECASE)
CONCLUDE_RE = re.compile(r"\bwe (?:found|show|shown|conclude|concluded|report|demonstrate|suggest)\b|"
                         r"\bour (?:results|findings|data|study)\b|\bin conclusion\b|\btaken together\b|"
                         r"综上|结论|本研究表明", re.IGNORECASE)
GENERALISE_RE = re.compile(r"\bcure[sd]?\b|\buniversally\b|\ball patients\b|\bin all cases\b|\bany patient\b|"
                           r"彻底|所有患者|任何患者|完全治愈", re.IGNORECASE)
CITED_CLAIM_RE = re.compile(r"previous studies|prior work|earlier studies|it is well (?:known|established)|"
                            r"has been (?:shown|reported|demonstrated|suggested)|studies have (?:shown|reported|demonstrated)|"
                            r"已有研究|先前研究|既往研究|研究表明", re.IGNORECASE)
UNIT_PATTERNS = {
    "participants": re.compile(r"\b(\d{1,5})\s+(patients?|participants?|subjects?|volunteers?|individuals?)\b|"
                               r"(\d{1,5})\s*(?:名|例|位)(?:患者|受试者|参与者|志愿者)", re.IGNORECASE),
    "animals": re.compile(r"\b(\d{1,5})\s+(mice|rats?|animals?|macaques?)\b", re.IGNORECASE),
    "samples": re.compile(r"\b(\d{1,5})\s+(samples?|specimens?|biopsies|donors?)\b|(\d{1,5})\s*(?:份|例)(?:样本|标本)", re.IGNORECASE),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--manuscript", default=None)
    args = ap.parse_args()
    inp = Path(args.input)
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    inv = json.loads((work / "case_inventory.json").read_text(encoding="utf-8")) if (work / "case_inventory.json").exists() else {}
    ms_rel = args.manuscript or inv.get("manuscript_path") or (work / "manuscript.md" if (work / "manuscript.md").exists() else None)
    mp = Path(ms_rel) if ms_rel else None
    if mp and not mp.exists():
        mp = inp / ms_rel
    if mp and mp.exists():
        text, fmt, err = dl.load_manuscript_file(mp)
        if err or text is None:
            print(f"ERROR: cannot read manuscript {ms_rel}: {err}")
            return 2
    elif (work / "manuscript.md").exists():
        text = (work / "manuscript.md").read_text(encoding="utf-8")
        fmt = "md"
    else:
        print("ERROR: no manuscript found (run segment_manuscript.py first)")
        return 2
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    index = dl.parse_manuscript(text, source_name=str(ms_rel or "manuscript"))
    paras = index["paragraphs"]
    blocks = index["blocks"]
    sections = {s["section"] for s in index["sections"]}
    full = dl.normalize_ws(text)
    sent_list = []
    for b in blocks:
        if b["kind"] != "paragraph":
            continue
        for s in b.get("sentences", []):
            sent_list.append({"sid": s["id"], "pid": b["pid"], "section": b["section"],
                              "paragraph": b["text"], "text": s["text"],
                              "line_start": b["line_start"], "line_end": b["line_end"]})
    para_list = [(pid, paras[pid]) for pid in index.get("paragraph_ids", [])]
    ref_paras = [p for pid, p in para_list if p["section"] == "references"]
    ref_text = dl.normalize_ws(" ".join(p["text"] for p in ref_paras))
    body_sents = [s for s in sent_list if s["section"] != "references"]
    body_full = dl.normalize_ws(" ".join(p["text"] for pid, p in para_list if p["section"] != "references"))
    methods_text = dl.normalize_ws(" ".join(p["text"] for pid, p in para_list if p["section"] == "methods"))
    disc_sents = [s for s in body_sents if s["section"] in ("discussion", "conclusions")]
    results_sents = [s for s in body_sents if s["section"] == "results"]
    abstract_sents = [s for s in body_sents if s["section"] == "abstract"]
    intro_sents = [s for s in body_sents if s["section"] == "introduction"]

    cands = []

    def add(rule, facet, check_item, ftype, severity, confidence, title, rationale, suggested_fix,
            quote="", locator=None, evidence="", needs_human_review=False, absent=False):
        cid = f"PC{len(cands) + 1:02d}"
        locator = locator or {}
        cands.append({"id": cid, "rule": rule, "facet": facet, "check_item": check_item, "type": ftype,
                      "severity": severity, "confidence": confidence, "title": title,
                      "quote": quote, "locator": locator, "absent": absent,
                      "rationale": rationale, "evidence": evidence, "suggested_fix": suggested_fix,
                      "needs_human_review": needs_human_review})

    def loc_from_sent(s):
        return {"paragraph_id": s["pid"], "section": s["section"], "line_start": s["line_start"],
                "line_end": s["line_end"], "sentence_id": s["sid"]}

    def loc_from_para(p):
        return {"paragraph_id": p["pid"], "section": p["section"], "line_start": p["line_start"],
                "line_end": p["line_end"]}

    # ---- R1 structure ------------------------------------------------------
    for sec, sev in (("methods", "major"), ("results", "major"), ("discussion", "minor"),
                     ("abstract", "minor"), ("introduction", "minor")):
        if sec not in sections:
            add("R1_missing_section", "academic_compliance", "structure_completeness", "missing_section", sev,
                "high", f"Core section '{sec}' is missing",
                f"The manuscript has no recognisable '{sec}' section (headings parsed: "
                f"{sorted({s.get('heading') for s in index['sections'] if s.get('heading')})[:12]}). A complete research "
                f"article is expected to contain it; absence blocks evaluation of the corresponding content.",
                f"Add a '{sec}' section (or rename the existing heading so it is recognisable).",
                quote="", locator={"section": sec, "paragraph_id": None, "line_start": None, "line_end": None,
                                   "note": f"absent; insert a '{sec}' section at the appropriate position"},
                evidence=f"section_map: present={sorted(sections)}", absent=True)
    if "references" not in sections:
        add("R1_missing_references", "citation_support", "reference_list", "missing_reference_list", "major", "high",
            "Reference list section is missing",
            "No references section was found, so citations cannot be checked against a reference list.",
            "Add a reference list with one entry per cited work.", quote="",
            locator={"section": "references", "paragraph_id": None, "note": "absent; add after the main text"},
            evidence=f"section_map: present={sorted(sections)}", absent=True)

    # ---- R2 compliance -----------------------------------------------------
    if "ethics" not in sections and not re.search(r"ethic|irb|approval number|伦理审批", body_full, re.IGNORECASE):
        if HUMAN_RE.search(body_full) or ANIMAL_RE.search(body_full):
            kind = "human participants" if HUMAN_RE.search(body_full) else "animals"
            add("R2_missing_ethics", "academic_compliance", "ethics_statement", "missing_ethics_statement", "major",
                "high", f"Ethics / approval statement missing (study involves {kind})",
                f"The manuscript reports work involving {kind} but contains no ethics statement (IRB/ethics committee "
                f"approval, consent for human samples, or animal-ethics approval).",
                "Add an Ethics statement naming the approving committee and approval number(s); include consent and "
                "animal-approval details.", quote="",
                locator={"section": "methods", "paragraph_id": None,
                         "note": "absent; add an Ethics statement (typically after Methods or in Declarations)"},
                evidence=f"looked for: ethic|IRB|approval; human={bool(HUMAN_RE.search(body_full))}, "
                         f"animal={bool(ANIMAL_RE.search(body_full))}", absent=True)
    if HUMAN_RE.search(body_full) and not CONSENT_RE.search(body_full):
        add("R2_missing_consent", "academic_compliance", "ethics_statement", "missing_informed_consent", "major",
            "high", "Informed-consent statement missing",
            "Human participants/samples are reported but no informed-consent statement is present.",
            "Add a sentence stating that all participants (or their guardians) provided written informed consent.",
            quote="", locator={"section": "methods", "paragraph_id": None, "note": "absent; add to Ethics statement"},
            evidence="no match for informed consent / 知情同意", absent=True)
    if "data_availability" not in sections and not DATA_AVAIL_RE.search(body_full):
        add("R2_missing_data_availability", "academic_compliance", "data_availability", "missing_data_availability",
            "minor", "high", "Data availability statement missing",
            "No data-availability / data-sharing statement was found anywhere in the manuscript.",
            "Add a Data availability statement saying where the data and code can be obtained (repository/DOI or "
            "the access conditions).", quote="",
            locator={"section": "data_availability", "paragraph_id": None,
                     "note": "absent; add a Data availability statement"}, evidence="no data-availability wording", absent=True)
    if "funding" not in sections and not FUNDING_RE.search(body_full):
        add("R2_missing_funding", "academic_compliance", "funding", "missing_funding_statement", "minor", "medium",
            "Funding statement not found",
            "No funding/grant statement was found; many journals require one even when there was no specific funding.",
            "Add a Funding statement (or 'This research received no specific grant from any funding agency').",
            quote="", locator={"section": "funding", "paragraph_id": None, "note": "absent; add Declarations"},
            evidence="no funding wording", absent=True, needs_human_review=True)
    if "conflicts" not in sections and not CONFLICT_RE.search(body_full):
        add("R2_missing_conflict", "academic_compliance", "competing_interests", "missing_conflict_statement",
            "minor", "medium", "Conflict-of-interest statement not found",
            "No competing-interests declaration was found; journals typically require an explicit statement.",
            "Add a Competing interests statement (or a declaration that none exist).", quote="",
            locator={"section": "conflicts", "paragraph_id": None, "note": "absent; add Declarations"}, evidence="",
            absent=True, needs_human_review=True)
    if TRIAL_RE.search(body_full) and not REGISTRATION_RE.search(body_full):
        add("R2_missing_registration", "academic_compliance", "trial_registration", "missing_trial_registration",
            "major", "medium", "Trial registration not reported",
            "The manuscript mentions a clinical/randomised trial but no registration number (e.g. NCT/ISRCTN) was found.",
            "Report the trial registry and registration number, or state why registration was not required.",
            quote=(next((s["text"] for s in body_sents if TRIAL_RE.search(s["text"])), "")[:200]),
            locator=loc_from_sent(next(s for s in body_sents if TRIAL_RE.search(s["text"]))) if any(
                TRIAL_RE.search(s["text"]) for s in body_sents) else None,
            evidence="no NCT/ISRCTN/registration match")

    # ---- R3 fact / internal consistency -----------------------------------
    unit_hits = {}
    for s in sent_list:
        if s["section"] == "references":
            continue
        for cat, rx in UNIT_PATTERNS.items():
            for m in rx.finditer(s["text"]):
                val = next((g for g in m.groups() if g and g.isdigit()), None)
                if not val:
                    continue
                unit_hits.setdefault(cat, []).append({"value": val, "section": s["section"], "sent": s,
                                                      "raw": m.group(0)})
    for cat, hits in unit_hits.items():
        values = {}
        for h in hits:
            values.setdefault(h["value"], []).append(h)
        if len(values) > 1:
            first_val = sorted(values, key=lambda v: -len(values[v]))[0]
            for val, hs in values.items():
                if val == first_val:
                    continue
                s = hs[0]["sent"]
                add("R3_numeric_inconsistency", "fact_consistency", "internal_consistency", "numeric_inconsistency",
                    "major", "medium", f"Inconsistent {cat} count: {val} vs {first_val}",
                    f"The manuscript reports {cat} counts of {', '.join(sorted(values))} (e.g. '{hits[0]['raw']}' vs "
                    f"'{hs[0]['raw']}' in different sections). Abstract/Methods/Results should agree on N.",
                    "Reconcile the reported count in every section; if different numbers refer to different groups, "
                    "state the group and sample size explicitly.", quote=s["text"], locator=loc_from_sent(s),
                    evidence="; ".join(f"{h['section']}: {h['raw']}" for h in hits[:8]))
    # abstract percentages that never appear in results
    if abstract_sents and results_sents:
        res_text = " ".join(s["text"] for s in results_sents)
        for s in abstract_sents:
            for m in re.finditer(r"(\d+(?:\.\d+)?)\s*%", s["text"]):
                tok = m.group(0).strip()
                if tok not in res_text:
                    add("R3_abstract_value", "fact_consistency", "internal_consistency", "abstract_value_mismatch",
                        "minor", "medium", f"Abstract value {tok} not found verbatim in Results",
                        f"The Abstract reports {tok}, but the same figure does not appear in the Results section; "
                        f"confirm that Abstract and Results report the same analysis.",
                        "Check the value against the Results (and source table); align the two or explain the difference.",
                        quote=s["text"], locator=loc_from_sent(s), evidence=f"Results % values: "
                        + ", ".join(sorted(set(re.findall(r'\d+(?:\.\d+)?\s*%', res_text)))[:8]), needs_human_review=True)
                    break
    # significance vs p-value wording mismatch
    for s in body_sents:
        m = P_RE.search(s["text"])
        if not m:
            continue
        op, pstr = m.group(1), m.group(2)
        try:
            p = float(pstr if pstr.startswith("0") else "0" + pstr)
        except ValueError:
            continue
        low = s["text"].lower()
        neg = re.search(r"not\s+significan|no\s+significan|non[- ]?significan|did not (?:reach|differ)|"
                        r"无显著|不显著|未见显著|没有显著", low)
        pos = re.search(r"\bsignifican", low) and not neg
        mismatch = False
        if pos and ((op == "=" and p > 0.05) or (op == ">" and p >= 0.05 and p < 0.2)):
            mismatch = True
        if neg and op in ("=", "<") and p < 0.05:
            mismatch = True
        if mismatch:
            add("R3_significance_mismatch", "statistics_reporting", "significance_reporting",
                "significance_mismatch", "major", "high",
                f"Significance wording conflicts with p = {pstr}",
                f"The sentence claims {'significance' if pos else 'no significance'} while reporting p {op} {pstr}, "
                f"which conflicts with the conventional p < 0.05 threshold; a reader cannot tell which is intended.",
                "Correct either the wording or the p value; state the test and threshold used.",
                quote=s["text"], locator=loc_from_sent(s), evidence=f"p {op} {pstr}; claimed significant={bool(pos)}")
    for s in body_sents:
        m = P_RE.search(s["text"])
        if m and m.group(1) in ("<", "="):
            try:
                pv = float(m.group(2) if m.group(2).startswith("0") else "0" + m.group(2))
            except ValueError:
                continue
            if 0.05 < pv <= 0.10 and re.search(r"considered significant|threshold|cut[- ]?off|显著性|阈值", s["text"], re.IGNORECASE):
                add("R3_threshold", "statistics_reporting", "significance_reporting", "unusual_significance_threshold",
                    "minor", "high", f"Unusual significance threshold stated (p = {m.group(2)})",
                    f"The manuscript states a significance threshold/decision at p {m.group(1)} {m.group(2)}, which is "
                    f"non-standard (conventionally 0.05).",
                    "State the pre-specified alpha and justify any non-standard threshold; otherwise use 0.05.",
                    quote=s["text"], locator=loc_from_sent(s), evidence=f"p {m.group(1)} {m.group(2)}")

    # ---- R4 statistics reporting ------------------------------------------
    p_matches = list(P_ANY_RE.finditer(body_full))
    has_test = bool(TEST_RE.search(body_full))
    has_n = bool(N_RE.search(body_full))
    has_effect = bool(EFFECT_RE.search(body_full))
    has_disp = bool(DISPERSION_RE.search(body_full))
    has_corr = bool(CORRECTION_RE.search(body_full))
    sig_sents = [s for s in body_sents if re.search(r"\bsignifican|显著", s["text"], re.IGNORECASE)]
    p_sents = [s for s in body_sents if P_RE.search(s["text"]) or P_ANY_RE.search(s["text"])]
    cmp_sents = [s for s in body_sents if re.search(r"\b(?:compared|versus|vs\.?|higher|lower|increased|decreased|"
                                                    r"greater|reduced|elevated|差异|高于|低于|增加|降低)\b", s["text"],
                                                    re.IGNORECASE)]
    if (p_matches or sig_sents) and not has_test:
        ref_s = p_sents[0] if p_sents else sig_sents[0]
        add("R4_no_test_name", "statistics_reporting", "statistical_methods", "missing_test_name", "major", "high",
            "Statistical test is never named",
            "Significance/p-value statements appear in the text, but no statistical test (t-test, ANOVA, "
            "chi-square, non-parametric test, regression, etc.) is named anywhere in the manuscript.",
            "Name the exact test used for each comparison in Methods and in the Results sentence.",
            quote=ref_s["text"], locator=loc_from_sent(ref_s), evidence=f"p-value tokens={len(p_matches)}; test-name regex found 0")
    if (p_matches or sig_sents or cmp_sents) and not has_n:
        ref_s = (p_sents or sig_sents or cmp_sents)[0]
        add("R4_no_sample_size", "statistics_reporting", "sample_size_reporting", "missing_sample_size", "major", "high",
            "Sample size (n) is not reported",
            "The manuscript makes group comparisons / reports p values but never gives a sample size (n = ... or "
            "'N patients/mice/samples').",
            "Report n for each group and each experiment, and how the sample size was determined.",
            quote=ref_s["text"], locator=loc_from_sent(ref_s), evidence="no n= / sample-size wording found")
    if (p_matches or sig_sents) and not has_effect:
        ref_s = (p_sents or sig_sents)[0]
        add("R4_no_effect_size", "statistics_reporting", "effect_size_reporting", "missing_effect_size", "minor", "medium",
            "Effect size / confidence interval not reported",
            "The manuscript reports p values / significance but no effect size or confidence interval, so the "
            "magnitude and precision of the effect cannot be judged.",
            "Add effect sizes (mean difference, OR/HR/RR, etc.) with 95% confidence intervals for key comparisons.",
            quote=ref_s["text"], locator=loc_from_sent(ref_s), evidence="no 95% CI / effect-size wording found",
            needs_human_review=True)
    if results_sents and re.search(r"\d+(?:\.\d+)?\s*%|\bmean\b|\bmedian\b", " ".join(s["text"] for s in results_sents)) \
            and not has_disp:
        ref_s = next(s for s in results_sents if re.search(r"\d+(?:\.\d+)?\s*%|\bmean\b|\bmedian\b", s["text"]))
        add("R4_no_dispersion", "statistics_reporting", "dispersion_reporting", "missing_dispersion", "minor", "medium",
            "Dispersion (SD/SE/CI/IQR) not reported",
            "Results report summary values (percentages/means) but the manuscript never reports dispersion "
            "(SD, SE, CI or IQR), so variability is unknown.",
            "Report mean ± SD/SE (or median with IQR) and state which is used; give n per group.",
            quote=ref_s["text"], locator=loc_from_sent(ref_s), evidence="no ±/SD/SE/IQR/CI wording found",
            needs_human_review=True)
    if len(p_matches) >= 3 and not has_corr:
        ref_s = p_sents[0] if p_sents else sig_sents[0]
        add("R4_no_correction", "statistics_reporting", "multiple_comparisons", "multiple_comparisons_unaddressed",
            "minor", "medium", f"{len(p_matches)} p-values reported but no multiple-comparison strategy",
            f"The manuscript reports {len(p_matches)} p values but never mentions a multiple-comparison correction "
            f"(or explicitly states none was applied).",
            "State whether and how multiple comparisons were corrected; if none, say so and justify.",
            quote=ref_s["text"], locator=loc_from_sent(ref_s),
            evidence=f"p-value tokens={len(p_matches)}; correction wording not found", needs_human_review=True)
    if "methods" in sections and re.search(r"statistic", methods_text, re.IGNORECASE) and not has_n:
        ref_p = next((p for pid, p in para_list if p["section"] == "methods" and re.search(r"statistic", p["text"], re.IGNORECASE)), None)
        if ref_p:
            add("R4_stats_no_n", "statistics_reporting", "sample_size_reporting", "sample_size_missing_in_stats_section",
                "minor", "high", "Statistical section does not state the sample size",
                "The statistical analysis section describes comparisons but contains no sample size or group size.",
                "Add group sizes to the statistical analysis section.", quote=ref_p["text"][:240],
                locator=loc_from_para(ref_p), evidence="methods statistics paragraph lacks n")

    # ---- R5 methods design ------------------------------------------------
    design_text = methods_text or body_full
    if INTERVENTION_RE.search(design_text) and not CONTROL_RE.search(body_full):
        ref_s = next((s for s in body_sents if INTERVENTION_RE.search(s["text"])), None)
        if ref_s:
            add("R5_no_control", "methods_design", "control_setting", "missing_control_group", "major", "medium",
                "No control / comparator group is described",
                "An intervention/treatment is described, but the text never mentions a control, vehicle, placebo, "
                "sham, untreated or isotype comparator group.",
                "Describe the control/comparator (or state explicitly that the study was single-arm without a "
                "concurrent control) and temper comparative claims accordingly.",
                quote=ref_s["text"], locator=loc_from_sent(ref_s), evidence="intervention wording present; no control wording",
                needs_human_review=True)
    if COHORT_RE.search(design_text) and not ELIG_RE.search(body_full):
        ref_s = next((s for s in body_sents if COHORT_RE.search(s["text"])), None)
        if ref_s:
            add("R5_no_eligibility", "methods_design", "cohort_selection", "missing_eligibility_criteria", "minor",
                "medium", "Inclusion/exclusion criteria not reported",
                "A patient cohort is described but no inclusion or exclusion (eligibility) criteria are stated.",
                "Report the inclusion and exclusion criteria for the cohort.", quote=ref_s["text"],
                locator=loc_from_sent(ref_s), evidence="cohort wording present; no eligibility wording",
                needs_human_review=True)
    if ANIMAL_RE.search(design_text) and INTERVENTION_RE.search(design_text):
        if not RANDOM_RE.search(design_text):
            ref_s = next((s for s in body_sents if ANIMAL_RE.search(s["text"])), None)
            if ref_s:
                add("R5_no_randomization", "methods_design", "randomization", "missing_randomization", "minor", "low",
                    "Randomisation not described for animal experiment",
                    "Animals received an intervention but no randomisation/allocation method is described.",
                    "State how animals were allocated to groups (randomisation) or justify why not.",
                    quote=ref_s["text"], locator=loc_from_sent(ref_s), evidence="animal + intervention; no random wording",
                    needs_human_review=True)
        if not BLIND_RE.search(design_text):
            add("R5_no_blinding", "methods_design", "blinding", "missing_blinding", "minor", "low",
                "Blinding not described",
                "Animal/intervention work is reported without any statement on blinding of outcome assessment.",
                "State whether outcome assessment/group allocation was blinded (and how).", quote="",
                locator={"section": "methods", "paragraph_id": None, "note": "add a blinding sentence to Methods"},
                evidence="no blind/blinded wording", absent=True, needs_human_review=True)
    if has_n and not POWER_RE.search(body_full):
        add("R5_no_power", "methods_design", "sample_size_justification", "missing_power_analysis", "minor", "low",
            "No sample-size justification / power analysis",
            "The sample size is reported but the manuscript does not explain how it was determined.",
            "Add a sample-size/power justification (or state that the sample size was fixed by available patients).",
            quote="", locator={"section": "methods", "paragraph_id": None,
                               "note": "add a sample-size justification sentence to Methods"},
            evidence="sample size reported; no power/justification wording", absent=True, needs_human_review=True)
    if INVITRO_RE.search(design_text) and not REPLICATE_RE.search(body_full):
        ref_s = next((s for s in body_sents if INVITRO_RE.search(s["text"])), None)
        if ref_s:
            add("R5_no_replication", "methods_design", "replication", "missing_replication_statement", "minor", "medium",
                "Number of independent replicates not reported",
                "In-vitro/cell work is described but the manuscript never states the number of independent "
                "experiments/replicates.",
                "Report the number of independent experiments and technical replicates.", quote=ref_s["text"],
                locator=loc_from_sent(ref_s), evidence="in-vitro wording present; no replication wording",
                needs_human_review=True)

    # ---- R6 argument chain ------------------------------------------------
    design_obs = OBSERVATIONAL_RE.search(body_full) is not None
    overclaim_sents = []
    for s in body_sents:
        if s["section"] in ("abstract", "results", "discussion", "conclusions") and CAUSAL_RE.search(s["text"]):
            if GENERALISE_RE.search(s["text"]) or design_obs:
                overclaim_sents.append(s)
    for s in overclaim_sents[:6]:
        reason = ("The study design is observational/single-arm/non-randomised" if design_obs
                  else "The sentence makes a strong causal/generalisation claim")
        add("R6_causal_overclaim", "argument_chain", "causal_language", "causal_overclaim", "major", "medium",
            f"Causal/generalisation language{' despite observational design' if design_obs else ''}: "
            f"\"{s['text'][:60]}…\"",
            f"{reason}, yet the sentence uses causal or absolute wording ({', '.join(sorted({m.group(0).lower() for m in CAUSAL_RE.finditer(s['text'])}))[:80]}). "
            f"The data may support association, not causation or cure.",
            "Replace causal/absolute wording with association language and state the design limitation (cohort size, "
            "single-arm, lack of control, etc.).", quote=s["text"], locator=loc_from_sent(s),
            evidence=f"design cue={OBSERVATIONAL_RE.search(body_full).group(0) if design_obs else 'none'}")
    if disc_sents and not LIMIT_RE.search(body_full):
        add("R6_no_limitations", "argument_chain", "limitations", "limitations_not_stated", "minor", "high",
            "Limitations are not discussed",
            "The Discussion/Conclusion does not mention any limitation of the study (design, sample size, "
            "generalizability), which is expected for a balanced argument.",
            "Add a Limitations paragraph covering design, sample size, and generalizability.", quote="",
            locator={"section": "discussion", "paragraph_id": None,
                     "note": "absent; add a Limitations paragraph to the Discussion"}, evidence="no limitation wording",
            absent=True)
    if intro_sents and (disc_sents or abstract_sents) and AIM_RE.search(" ".join(s["text"] for s in intro_sents)):
        closing = (disc_sents or abstract_sents)[-1]
        if not CONCLUDE_RE.search(closing["text"]) and not CONCLUDE_RE.search(" ".join(s["text"] for s in (disc_sents or abstract_sents))):
            add("R6_conclusion_gap", "argument_chain", "aim_conclusion_alignment", "conclusion_not_linked_to_aim",
                "minor", "low", "Conclusion does not explicitly answer the stated aim",
                "The Introduction states an aim/question but the closing text never explicitly states what was found "
                "or concluded in relation to it.",
                "Add a sentence in the Discussion/Conclusion that directly answers the stated aim.", quote=closing["text"],
                locator=loc_from_sent(closing), evidence="aim wording in introduction; no conclusion wording",
                needs_human_review=True)
    for s in disc_sents + abstract_sents:
        if GENERALISE_RE.search(s["text"]) and not any(s is x for x in overclaim_sents):
            add("R6_overgeneralization", "argument_chain", "generalisation", "overgeneralization", "major", "medium",
                "Absolute/generalisation claim in Discussion/Abstract",
                "The text uses absolute wording (cure/universally/all patients/any patient), which is not supported by "
                "the described study.", "Restrict the claim to the studied population and state uncertainty.",
                quote=s["text"], locator=loc_from_sent(s), evidence="absolute wording")
            break

    # ---- R7 citation support ---------------------------------------------
    cited_nums = []
    cite_sents_by_num = {}
    for s in body_sents:
        for m in re.finditer(r"\[(\d+(?:\s*[,–\-]\s*\d+)*)\]", s["text"]):
            for part in re.split(r"\s*,\s*", m.group(1)):
                rng = re.split(r"\s*[–\-]\s*", part)
                try:
                    nums = [int(rng[0])] if len(rng) == 1 else list(range(int(rng[0]), int(rng[1]) + 1))
                except ValueError:
                    continue
                for n in nums:
                    cited_nums.append(n)
                    cite_sents_by_num.setdefault(n, s)
    ref_nums = set()
    for p in ref_paras:
        for m in re.finditer(r"(?:^|\n)\s*\[(\d+)\]", p["text"]):
            ref_nums.add(int(m.group(1)))
        for m in re.finditer(r"(?:^|\n)\s*(\d+)[\.\)]\s+\S", p["text"]):
            ref_nums.add(int(m.group(1)))
    if ref_paras and cited_nums:
        for n in sorted(set(cited_nums)):
            if n not in ref_nums:
                s = cite_sents_by_num[n]
                add("R7_missing_ref", "citation_support", "citation_reference_match", "citation_missing_reference",
                    "major", "high", f"Citation [{n}] has no corresponding reference entry",
                    f"The text cites [{n}] but the reference list contains entries {sorted(ref_nums) or 'none'}; a "
                    f"reader cannot identify the cited work.",
                    f"Add reference [{n}] with full bibliographic details, or correct/remove the citation.",
                    quote=s["text"], locator=loc_from_sent(s),
                    evidence=f"cited={sorted(set(cited_nums))}; refs={sorted(ref_nums)}")
        for n in sorted(ref_nums - set(cited_nums)):
            rp = next((p for p in ref_paras if re.search(rf"(?:^|\n)\s*\[{n}\]|(?:^|\n)\s*{n}[\.\)]\s", p["text"])), ref_paras[0])
            m = re.search(rf"\[{n}\][^\n]*", rp["text"])
            quote = m.group(0)[:220] if m else rp["text"][:220]
            add("R7_uncited_ref", "citation_support", "citation_reference_match", "reference_not_cited", "minor", "high",
                f"Reference [{n}] is listed but never cited in the text",
                f"Reference [{n}] appears in the reference list but no in-text citation [{n}] was found.",
                "Cite the reference where relevant or remove it from the list.", quote=quote,
                locator=loc_from_para(rp), evidence=f"cited={sorted(set(cited_nums))}; refs={sorted(ref_nums)}")
    # author-year citations
    if ref_paras:
        for s in body_sents:
            for m in re.finditer(r"\(([A-Z][A-Za-z'\-]{2,})(?:\s+et al\.?)?,?\s*((?:19|20)\d{2})[a-z]?\)|"
                                 r"([A-Z][A-Za-z'\-]{2,})\s+et al\.?\s*\(((?:19|20)\d{2})\)", s["text"]):
                surname = m.group(1) or m.group(3)
                year = m.group(2) or m.group(4)
                if surname and year and not (re.search(re.escape(surname), ref_text) and year in ref_text):
                    add("R7_unmatched_ref", "citation_support", "citation_reference_match",
                        "citation_unmatched_reference", "major", "medium",
                        f"Citation {surname} {year} not matched in the reference list",
                        f"The in-text citation '{surname}, {year}' has no matching entry (same first author and year) "
                        f"in the reference list.", "Add the full reference or correct the author/year in the citation.",
                        quote=s["text"], locator=loc_from_sent(s),
                        evidence=f"searched reference list for surname '{surname}' and year {year}")
    if not ref_paras and (cited_nums or re.search(r"\([A-Z][a-z]+.*\b(19|20)\d{2}\)", body_full)):
        add("R7_no_ref_list", "citation_support", "reference_list", "missing_reference_list", "major", "high",
            "In-text citations exist but no reference list was found",
            "The text contains citations but the manuscript has no references section.", "Add the reference list.",
            quote="", locator={"section": "references", "paragraph_id": None, "note": "absent; add reference list"},
            evidence="citations present; no references section", absent=True)
    for s in body_sents:
        if CITED_CLAIM_RE.search(s["text"]) and (re.search(r"\[\d+", s["text"]) or re.search(r"\((?:19|20)\d{2}\)", s["text"])):
            add("R7_claim_needs_check", "citation_support", "citation_claim_support", "citation_claim_needs_verification",
                "minor", "low", "Cited claim needs checking against the cited source",
                "The sentence attributes a general claim to prior work. Supporting or refuting it requires reading the "
                "cited source, which is not included in the input; do not mark as a confirmed citation mismatch without "
                "the cited text.", "Compare the cited paper's actual claim; soften the wording or add the supporting source.",
                quote=s["text"], locator=loc_from_sent(s),
                evidence="general claim + citation; cited source not in input", needs_human_review=True)
            break

    # de-duplicate exact (facet,type,quote)
    seen = set()
    out = []
    for c in cands:
        key = (c["facet"], c["type"], dl.normalize_ws(c["quote"]))
        if key in seen:
            continue
        seen.add(key)
        out.append(c)
    for i, c in enumerate(out, 1):
        c["id"] = f"PC{i:02d}"

    prescreen = {
        "source": str(ms_rel or "manuscript"),
        "sha256": index["sha256"],
        "counts": {"candidates": len(out),
                   "by_facet": {f: sum(1 for c in out if c["facet"] == f) for f in FACETS},
                   "by_severity": {s: sum(1 for c in out if c["severity"] == s) for s in ("major", "minor")},
                   "needs_human_review": sum(1 for c in out if c["needs_human_review"]),
                   "absent_findings": sum(1 for c in out if c["absent"])},
        "checklist_flags": {
            "has_test_name": has_test, "has_sample_size": has_n, "has_effect_size": has_effect,
            "has_dispersion": has_disp, "has_multiple_comparison_correction": has_corr,
            "observational_or_single_arm": design_obs, "p_value_tokens": len(p_matches),
            "reference_numbers": sorted(ref_nums), "cited_numbers": sorted(set(cited_nums)),
            "sections_present": sorted(sections),
        },
        "candidates": out,
        "note": "Deterministic prescreen candidates only. Review each candidate against the quoted context; accept, "
                "refine (quote/severity/rationale) or reject it, record the decision in findings.json "
                "candidate_decisions, and add issues that rules cannot catch (e.g. citation-claim mismatch verified "
                "against the cited paper).",
    }
    (work / "prescreen.json").write_text(json.dumps(prescreen, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [f"# Prescreen candidates — {ms_rel or 'manuscript'}", "",
             f"Candidates: {len(out)} | by facet: {json.dumps(prescreen['counts']['by_facet'])} | "
             f"needs human review: {prescreen['counts']['needs_human_review']}", "",
             "| ID | facet | type | sev | conf | quote / location | rationale |",
             "|---|---|---|---|---|---|---|"]
    for c in out:
        if c["absent"]:
            q = f"(absent) {c['locator'].get('note', '')[:70]}"
        else:
            l = c["locator"]
            q = f"{c['locator'].get('paragraph_id')} §{l.get('section')} L{l.get('line_start')}–{l.get('line_end')}: " \
                f"\"{str(c['quote'])[:90]}\""
        lines.append(f"| {c['id']} | {c['facet']} | {c['type']} | {c['severity']} | {c['confidence']} | "
                     f"{q.replace('|', '/')} | {c['rationale'][:130].replace('|', '/')} |")
    (work / "prescreen.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"prescreen: {len(out)} candidates | by facet: {json.dumps(prescreen['counts']['by_facet'])}")
    print(f"by severity: {json.dumps(prescreen['counts']['by_severity'])} | needs review: "
          f"{prescreen['counts']['needs_human_review']}")
    print("->", work / "prescreen.json", "|", work / "prescreen.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
