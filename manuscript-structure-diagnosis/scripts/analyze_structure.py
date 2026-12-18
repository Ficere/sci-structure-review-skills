#!/usr/bin/env python3
"""Deterministic structural analytics: produce CANDIDATE signals (never final verdicts).

Reads <work>/manuscript.json and writes <work>/analysis.json with:
  metrics        section/paragraph/sentence statistics, section order, design cues
  maps           question / contribution / claim-evidence / repetition / transition maps
  candidates     C1..C<k> candidate issues across the six rubric categories, each with
                 exact anchors + locators + detector signal; the Agent must judge which are
                 real structural problems, reject false positives, and assign severity.

Every candidate is needs_judgment=true: a hit is a lead, not a finding.
"""
from __future__ import annotations

import argparse
import json
import re
import sys

sys.dont_write_bytecode = True
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import norm_text, read_json, squash, write_json  # noqa: E402

CATEGORIES = ["research_question_alignment", "section_structure", "argument_chain",
              "paragraph_relations", "redundancy", "conclusion_boundary"]
STOP = set("""a an the and or nor but so yet of in on at to for from by with without within into onto over under
about above below between among across during before after while as than then that this these those it its they their
them he she we our us you your is are was were be been being am do does did done have has had having will would shall
should can could may might must not no yes more most less least much many few some any each every all both either
neither other others such same own only very also just even still however moreover therefore thus hence furthermore
additionally consequently meanwhile whereas although though because since if when where which who whom whose what how
here there both either via using used use based study paper work approach method methods result results finding findings
data analysis show shows shown suggest suggests indicate indicates demonstrate demonstrates report reports reported
""".split())

QUESTION_RE = re.compile(
    r"(?:\bwe\s+(?:ask|test|investigate|examine|explore|hypothesi[sz]e|aim|set out|address|study|evaluate|assess)\b|"
    r"\bthis\s+(?:study|paper|work|article|review)\s+(?:aims?|asks?|examines?|investigates?|tests?|explores?|addresses?|evaluates?)\b|"
    r"\b(?:research|central|main)\s+question\b|\bour\s+(?:aim|objective|question|hypothesis)\b|\bhere\s+we\b|"
    r"本研究|本文(?:旨在|研究|探讨|考察|试图)|研究问题|研究目的|我们的(?:问题|目标|假设))",
    re.I,
)
CONTRIB_RE = re.compile(
    r"(?:\bwe\s+(?:show|demonstrate|find|found|propose|present|introduce|provide|report|reveal|establish|contribute|develop|design)\b|"
    r"\bour\s+(?:contribution|findings?|results?|work)\s+(?:show|suggest|indicate|demonstrate|reveal|provide|contribute)\b|"
    r"\bthis\s+(?:paper|work|study|article)\s+(?:contributes?|shows?|demonstrates?|proposes?|introduces?|presents?|provides?)\b|"
    r"我们(?:提出|证明|发现|构建|开发)|本文(?:提出|证明|发现|构建|开发))",
    re.I,
)
CLAIM_RE = re.compile(
    r"(?:\b(?:show|shows|shown|demonstrate|demonstrates|prove|proves|proven|confirm|confirms|establish|establishes|"
    r"reveal|reveals|indicate|indicates|suggest|suggests|drive|drives|lead\s+to|leads\s+to|cause|causes|result\s+in|"
    r"results\s+in|due\s+to|because\s+of|improve|improves|improved|increase|increases|reduce|reduces|enhance|enhances|"
    r"promote|promotes|outperform|outperforms|superior|better\s+than|more\s+effective|essential|critical|key\s+role)\b|"
    r"表明|证明|显示|说明|导致|引起|提升|提高|降低|优于|改善|决定性|关键作用)",
    re.I,
)
STRONG_RE = re.compile(
    r"(?:\b(?:prove|proves|proven|demonstrate|demonstrates|establish|establishes|confirm|confirms)\b|"
    r"\balways\b|\bnever\b|\ball\s+(?:participants|subjects|patients|cases|samples|users|models)\b|\bevery\b|"
    r"\bcompletely\b|\bfully\b|\bentirely\b|\buniversally\b|\bunprecedented\b|\bfirst\s+ever\b|"
    r"完全|必然|所有|总是|永远|首次|前所未有|彻底)",
    re.I,
)
CAUSAL_RE = re.compile(
    r"(?:\b(?:cause|causes|caused|drive|drives|driven|lead\s+to|leads\s+to|led\s+to|result\s+in|results\s+in|"
    r"due\s+to|because\s+of|improve|improves|improved|increase|increases|reduce|reduces|enhance|enhances|promote|promotes|"
    r"attributable\s+to|responsible\s+for|mechanism)\b|导致|引起|驱动|提升|提高|降低|改善|促进|归因于|机制)",
    re.I,
)
HEDGE_RE = re.compile(
    r"(?:\b(?:may|might|could|suggest|suggests|suggested|likely|probably|possibly|potentially|appear|appears|seem|seems|"
    r"tend|tends|in\s+this\s+sample|in\s+our\s+sample|we\s+cannot|remains?\s+unclear|hypothesi[sz]e|limited|preliminary)\b|"
    r"可能|或许|也许|提示|似乎|在本样本|尚不清楚|有待|初步|有限)",
    re.I,
)
OBS_RE = re.compile(
    r"(?:\b(?:observational|cross-?sectional|survey|questionnaire|correlat\w*|retrospective|cohort|case-?control|"
    r"secondary\s+data|administrative\s+data|natural(?:ly)?\s+occurring)\b|问卷|横断面|相关(?:性|分析)?|观察性|回顾性|队列|病例对照|二手数据)",
    re.I,
)
EXP_RE = re.compile(
    r"(?:\b(?:randomi[sz]ed|randomi[sz]ation|intervention|experiment|experimental|controlled\s+trial|RCT|"
    r"manipulat\w*|causal\s+design|counterfactual|difference-in-differences|instrumental\s+variable)\b|"
    r"随机|干预|实验|对照试验|因果设计|操纵)",
    re.I,
)
EVIDENCE_RE = re.compile(
    r"(?:\b(?:p\s*[<>=]\s*0?\.\d+|p\s*值|n\s*=\s*\d+|CI\b|confidence\s+interval|±|standard\s+deviation|\bSD\b|\bSE\b|"
    r"significan\w*|odds\s+ratio|hazard\s+ratio|effect\s+size|we\s+(?:measured|tested|analy[sz]ed|collected|randomi[sz]ed|"
    r"recruited|interviewed|surveyed|assessed|estimated|fitted|regressed)|data\s+show|table\s+\d|figure\s+\d|fig\.\s*\d)\b)",
    re.I,
)
EVIDENCE_ZH_RE = re.compile(r"(?:p\s*[<>=]|n\s*=|置信区间|标准差|显著|检验|测量|分析|收集|随机|样本量|表\s*\d|图\s*\d)")
CONNECTIVES = re.compile(
    r"(?:^\s*(?:however|moreover|therefore|thus|consequently|in\s+contrast|by\s+contrast|building\s+on|to\s+test|"
    r"next|here|furthermore|additionally|in\s+this\s+section|we\s+therefore|these\s+results|this\s+raises|"
    r"given\s+these|in\s+line\s+with|taken\s+together|nevertheless|nonetheless|instead|accordingly|similarly|"
    r"meanwhile|after|before|finally|overall|in\s+summary)\b|"
    r"^\s*(?:然而|因此|此外|为此|在此基础上|综上|接下来|首先|其次|最后|相反|同时|总体而言|由此可见))",
    re.I,
)
LIMITATION_RE = re.compile(
    r"(?:\b(?:limitation|limitations|caveat|weakness|we\s+cannot|could\s+not|did\s+not\s+(?:measure|test|control|"
    r"examine)|not\s+measured|sample\s+size|small\s+sample|generaliz\w*|external\s+validity|future\s+(?:work|research|studies)|"
    r"remains?\s+to\s+be|further\s+(?:work|research|studies)|caution)\b|局限|不足|样本量|未能|无法|未测量|未来(?:工作|研究)|推广|外推|谨慎)",
    re.I,
)
GENERAL_RE = re.compile(
    r"(?:\b(?:universally|in\s+all\s+(?:settings|contexts|populations)|all\s+populations|broadly\s+applicable|"
    r"generaliz\w*\s+to\s+all|across\s+all)\b|普遍适用|所有场景|所有人群|放之四海)",
    re.I,
)


def content_tokens(text):
    low = squash(text)
    toks = set()
    for w in re.findall(r"[a-z][a-z0-9\-]{2,}", low):
        if w not in STOP and len(w) > 2:
            toks.add(w)
    cjk = "".join(re.findall(r"[\u4e00-\u9fff]", low))
    for i in range(len(cjk) - 1):
        toks.add(cjk[i:i + 2])
    return toks


def overlap(a, b):
    ta, tb = content_tokens(a), content_tokens(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / max(1, min(len(ta), len(tb)))


def sim(a, b):
    a, b = squash(a), squash(b)
    if not a or not b:
        return 0.0
    if len(re.findall(r"[\u4e00-\u9fff]", a)) > 8 or len(re.findall(r"[\u4e00-\u9fff]", b)) > 8:
        ga = {a[i:i + 3] for i in range(max(0, len(a) - 2))}
        gb = {b[i:i + 3] for i in range(max(0, len(b) - 2))}
        if not ga or not gb:
            return 0.0
        return len(ga & gb) / max(1, min(len(ga), len(gb)))
    wa = re.findall(r"[a-z0-9]+", a)
    wb = re.findall(r"[a-z0-9]+", b)
    if len(wa) < 5 or len(wb) < 5:
        sa, sb = set(wa), set(wb)
    else:
        sa = {" ".join(wa[i:i + 3]) for i in range(len(wa) - 2)}
        sb = {" ".join(wb[i:i + 3]) for i in range(len(wb) - 2)}
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / max(1, min(len(sa), len(sb)))


class Analyzer:
    def __init__(self, doc):
        self.doc = doc
        self.paras = {p["id"]: p for p in doc["paragraphs"]}
        self.sents = {s["id"]: s for s in doc["sentences"]}
        self.sent_list = doc["sentences"]
        self.sections = {s["id"]: s for s in doc["sections"]}
        self.root_sections = [s for s in doc["sections"] if s.get("parent") is None]
        self.main_order = [s for s in self.root_sections if s.get("root_role") in
                           ("abstract", "introduction", "related_work", "methods", "results", "discussion",
                            "conclusion", "limitations", "references", "acknowledgements", "appendix", "other")]
        self.candidates = []
        self.maps = {}
        self.metrics = {}
        self.full_text = "\n".join(p["text"] for p in doc["paragraphs"])
        self.body_sents = [s for s in self.sent_list if s["role"] not in ("references", "acknowledgements", "appendix")]
        self.design = self._design()

    # ---------------------------------------------------------------- helpers
    def add(self, category, detector, severity, sent=None, para=None, related=None, observation="",
            signal="", section=None):
        if sent is not None:
            s = self.sents.get(sent) if isinstance(sent, str) else sent
            if s is None:
                return None
            p = self.paras.get(s["paragraph"], {})
            loc = {"section_id": s["section"], "section": p.get("section"),
                   "paragraph": s["paragraph"], "sentence": s["id"], "locator": p.get("locator", ""),
                   "anchor": s["text"]}
        elif para is not None:
            pr = self.paras.get(para) if isinstance(para, str) else para
            if pr is None:
                return None
            loc = {"section_id": pr["section_id"], "section": pr["section"], "paragraph": pr["id"],
                   "sentence": None, "locator": pr.get("locator", ""), "anchor": pr["text"][:400]}
        else:
            loc = {"section": section, "locator": f"§{section}" if section else "", "anchor": ""}
        rel = []
        for r in related or []:
            if isinstance(r, str) and r in self.sents:
                s = self.sents[r]
                p = self.paras.get(s["paragraph"], {})
                rel.append({"sentence": r, "paragraph": s["paragraph"], "section": p.get("section"),
                            "locator": p.get("locator", ""), "anchor": s["text"]})
            elif isinstance(r, str) and r in self.paras:
                pr = self.paras[r]
                rel.append({"paragraph": r, "section": pr["section"], "locator": pr.get("locator", ""),
                            "anchor": pr["text"][:300]})
            elif isinstance(r, dict):
                rel.append(r)
        cid = f"C{len(self.candidates) + 1}"
        self.candidates.append({
            "id": cid, "category": category, "detector": detector, "severity_hint": severity,
            "location": loc, "related": rel, "observation": observation, "signal": signal,
            "needs_judgment": True,
        })
        return cid

    def by_role(self, *roles):
        return [s for s in self.body_sents if s["role"] in roles]

    def section_text(self, roles):
        ids = {s["id"] for s in self.sections.values() if s.get("root_role") in roles}
        return " ".join(p["text"] for p in self.doc["paragraphs"] if p["section_id"] in ids)

    def _design(self):
        method_text = self.section_text({"methods"})
        if not method_text:
            method_text = " ".join(p["text"] for p in self.doc["paragraphs"][:15])
        all_text = self.full_text
        cues = {"observational": bool(OBS_RE.search(method_text + " " + self.section_text({"results", "discussion"}))),
                "experimental": bool(EXP_RE.search(method_text + " " + all_text))}
        if cues["experimental"] and not cues["observational"]:
            return {"type": "experimental", "cues": cues}
        if cues["observational"] and not cues["experimental"]:
            return {"type": "observational", "cues": cues}
        if cues["observational"] and cues["experimental"]:
            return {"type": "mixed_or_unclear", "cues": cues}
        return {"type": "unknown", "cues": cues}

    # ---------------------------------------------------------------- detectors
    def detect_section_structure(self):
        roles = [(s["id"], s.get("root_role") or s.get("role"), s["heading"], s["word_count"],
                  s["paragraph_count"]) for s in self.main_order]
        order = [r[1] for r in roles]
        self.metrics["section_order"] = roles
        # duplicates of main roles
        seen = {}
        for sid, role, heading, wc, pc in roles:
            if role not in ("other", "abstract"):
                seen.setdefault(role, []).append((sid, heading))
        for role, items in seen.items():
            if len(items) > 1:
                sec = self.sections[items[0][0]]
                first_p = sec["paragraphs"][0] if sec["paragraphs"] else None
                self.add("section_structure", "duplicate_section_role", "medium",
                         para=first_p, section=sec["heading"],
                         observation=f"There are {len(items)} top-level sections with role '{role}': "
                                     + "; ".join(f"{h} ({sid})" for sid, h in items),
                         signal="duplicate headings for the same narrative role")
        # order anomalies
        def pos(role):
            return order.index(role) if role in order else None
        pairs = [("results", "methods", "high", "Results appear before Methods"),
                 ("discussion", "results", "high", "Discussion appears before Results"),
                 ("conclusion", "results", "medium", "Conclusion appears before Results"),
                 ("conclusion", "discussion", "medium", "Conclusion appears before Discussion"),
                 ("introduction", "methods", "medium", "Introduction appears after Methods"),
                 ("abstract", "introduction", "low", "Abstract appears after Introduction")]
        for a, b, sev, desc in pairs:
            pa, pb = pos(a), pos(b)
            if pa is not None and pb is not None and pa < pb:
                sid = next(sid for sid, r, *_ in roles if r == a)
                sec = self.sections[sid]
                first_p = sec["paragraphs"][0] if sec["paragraphs"] else None
                self.add("section_structure", f"order_{a}_before_{b}", sev, para=first_p,
                         section=sec["heading"],
                         observation=f"{desc}: section order is {' > '.join(order)}",
                         signal=f"order index {a}={pa} < {b}={pb}")
        # required sections present (for an original article)
        required = [("abstract", "medium", "No Abstract section detected"),
                    ("introduction", "medium", "No Introduction section detected"),
                    ("methods", "medium", "No Methods section detected"),
                    ("results", "high", "No Results section detected"),
                    ("discussion", "low", "No Discussion section detected"),
                    ("conclusion", "low", "No Conclusion section detected")]
        first_para = self.doc["paragraphs"][0]["id"] if self.doc["paragraphs"] else None
        for role, sev, msg in required:
            if role not in order:
                self.add("section_structure", f"missing_{role}", sev, para=first_para,
                         section="(whole manuscript)",
                         observation=msg + " (judge whether the genre requires it; short reports/letters may omit some).",
                         signal=f"no top-level section with role '{role}'")
        # order soft check: related_work after methods
        pr, pm = pos("related_work"), pos("methods")
        if pr is not None and pm is not None and pr > pm:
            self.add("section_structure", "related_work_after_methods", "low",
                     para=self.doc["paragraphs"][0]["id"],
                     observation="Related Work appears after Methods; context usually precedes the design.",
                     signal=f"related_work={pr} > methods={pm}")
        # section balance
        body = [r for r in roles if r[1] not in ("abstract", "references", "acknowledgements", "appendix", "other")]
        total = sum(r[3] for r in body) or 1
        wc = {r[1]: r[3] for r in roles if r[1] not in ("references", "acknowledgements", "appendix")}
        self.metrics["section_words"] = wc
        if wc.get("results") is not None and "results" in wc:
            if wc["results"] < 0.12 * total and total > 800:
                sid = next(sid for sid, r, *_ in roles if r == "results")
                first_p = self.sections[sid]["paragraphs"][0] if self.sections[sid]["paragraphs"] else None
                self.add("section_structure", "thin_results", "medium", para=first_p, section=self.sections[sid]["heading"],
                         observation=f"Results are {wc['results']} words, {round(100 * wc['results'] / total, 1)}% of the body; "
                                     "the evidence section may be under-developed relative to the claims.",
                         signal=f"results={wc['results']} / body={total}")
        if wc.get("discussion") and wc.get("results") and wc["discussion"] > 2.5 * wc["results"] and wc["results"] > 100:
            sid = next(sid for sid, r, *_ in roles if r == "discussion")
            first_p = self.sections[sid]["paragraphs"][0] if self.sections[sid]["paragraphs"] else None
            self.add("section_structure", "discussion_outweighs_results", "low", para=first_p,
                     section=self.sections[sid]["heading"],
                     observation=f"Discussion ({wc['discussion']} words) is more than 2.5x Results ({wc['results']} words); "
                                 "check whether interpretation has outgrown the reported evidence.",
                     signal=f"discussion/results={round(wc['discussion'] / max(1, wc['results']), 2)}")
        if wc.get("abstract") and wc["abstract"] > 350:
            sid = next(sid for sid, r, *_ in roles if r == "abstract")
            self.add("section_structure", "long_abstract", "low", para=self.sections[sid]["paragraphs"][0] if self.sections[sid]["paragraphs"] else first_para,
                     section="Abstract", observation=f"Abstract is {wc['abstract']} words (>350); check against the venue limit.",
                     signal=f"abstract_words={wc['abstract']}")
        # empty sections
        for sec in self.doc["sections"]:
            if sec["paragraph_count"] == 0 and sec.get("root_role") not in ("other",):
                self.add("section_structure", "empty_section", "medium", section=sec["heading"],
                         observation=f"Section '{sec['heading']}' has a heading but no body paragraphs.",
                         signal="0 paragraphs")
        # long sections with only one paragraph
        for sec in self.root_sections:
            if sec["word_count"] > 600 and sec["paragraph_count"] <= 1 and sec.get("root_role") not in ("abstract",):
                fp = sec["paragraphs"][0] if sec["paragraphs"] else None
                self.add("section_structure", "single_paragraph_section", "low", para=fp, section=sec["heading"],
                         observation=f"Section '{sec['heading']}' has {sec['word_count']} words in one paragraph; "
                                     "consider splitting by function (e.g., design/measures/analysis).",
                         signal=f"words={sec['word_count']}, paragraphs=1")

    def detect_question_alignment(self):
        q_sents = [s for s in self.by_role("abstract", "introduction", "background", "related_work")
                   if s["is_question"] or QUESTION_RE.search(s["text"])]
        contrib = [s for s in self.by_role("abstract", "introduction") if CONTRIB_RE.search(s["text"])]
        conclusion = self.by_role("conclusion", "discussion")
        results = self.by_role("results") or self.by_role("results", "discussion", "abstract")
        intro_sents = self.by_role("abstract", "introduction", "background", "related_work")
        intro_paras = [p for p in self.doc["paragraphs"] if p["role"] in ("abstract", "introduction")]
        self.maps["research_question"] = [
            {"sentence": s["id"], "paragraph": s["paragraph"], "locator": self.paras.get(s["paragraph"], {}).get("locator", ""),
             "text": s["text"], "kind": "question" if s["is_question"] else "aim"} for s in q_sents]
        self.maps["contribution_claims"] = [
            {"sentence": s["id"], "paragraph": s["paragraph"], "locator": self.paras.get(s["paragraph"], {}).get("locator", ""),
             "text": s["text"]} for s in contrib]
        if not q_sents:
            anchor = intro_paras[0]["id"] if intro_paras else (self.doc["paragraphs"][0]["id"] if self.doc["paragraphs"] else None)
            self.add("research_question_alignment", "no_question_or_aim", "medium", para=anchor,
                     observation="No explicit research question or aim sentence was found in the Abstract/Introduction.",
                     signal="question/aim cue regex found nothing")
        if q_sents:
            qtext = " ".join(s["text"] for s in q_sents)
            concl_text = " ".join(s["text"] for s in conclusion)
            if conclusion and overlap(qtext, concl_text) < 0.12:
                self.add("research_question_alignment", "question_not_echoed_in_conclusion", "low",
                         sent=q_sents[0], related=[conclusion[0]["id"]],
                         observation="The research question/aim shares little terminology with the Conclusion/Discussion; "
                                     "the closing may answer a different question than the one posed.",
                         signal=f"content-word overlap={overlap(qtext, concl_text):.2f}")
        for c in contrib:
            res_text = " ".join(s["text"] for s in results)
            ov = overlap(c["text"], res_text)
            if results and ov < 0.25 and len(content_tokens(c["text"])) >= 4:
                self.add("research_question_alignment", "contribution_not_echoed", "medium", sent=c["id"],
                         related=[results[0]["id"]],
                         observation="A contribution claim in the Introduction/Abstract shares little content with the "
                                     "Results/Discussion; check that the paper actually delivers the promised contribution.",
                         signal=f"content-word overlap with results/discussion={ov:.2f}")
        # results vs question concept mismatch: question mentions terms never appearing in results
        if q_sents and results:
            q_tokens = content_tokens(" ".join(s["text"] for s in q_sents))
            r_tokens = content_tokens(" ".join(s["text"] for s in results))
            missing = sorted({t for t in q_tokens if len(t) >= 4} - r_tokens)[:8]
            if len(missing) >= 5:
                self.add("research_question_alignment", "question_terms_absent_from_results", "low",
                         sent=q_sents[0],
                         observation="Several key terms from the research question do not appear in the results: "
                                     + ", ".join(missing),
                         signal=f"missing terms={missing}")

    def _evidence_near(self, s):
        p = self.paras.get(s["paragraph"], {})
        sibs = [self.sents[x] for x in p.get("sentences", []) if x in self.sents]
        idx = next((i for i, x in enumerate(sibs) if x["id"] == s["id"]), 0)
        window = sibs[max(0, idx - 1): idx + 2]
        for w in window:
            if w["has_citation"] or w["has_number"] or w["has_stat"] or w["fig_refs"] or EVIDENCE_RE.search(w["text"]) or EVIDENCE_ZH_RE.search(w["text"]):
                return w["id"]
        return None

    def detect_argument_chain(self):
        claims = [s for s in self.by_role("abstract", "introduction", "background", "results", "discussion", "conclusion")
                  if CLAIM_RE.search(s["text"]) or s["is_question"] is False and (STRONG_RE.search(s["text"]) or CAUSAL_RE.search(s["text"]))]
        self.maps["claim_candidates"] = [{"sentence": s["id"], "paragraph": s["paragraph"], "text": s["text"]} for s in claims]
        for s in claims:
            if s["role"] in ("abstract",):
                # abstract claims are summaries; still require an echo in results for numbers
                pass
            ev = self._evidence_near(s)
            strong = bool(STRONG_RE.search(s["text"]))
            causal = bool(CAUSAL_RE.search(s["text"]))
            if not ev:
                sev = "high" if strong else ("medium" if causal else "low")
                # background assertions in the introduction need citations above all
                if s["role"] in ("introduction", "background") and (strong or causal):
                    sev = "high" if strong else "medium"
                self.add("argument_chain", "claim_without_nearby_evidence", sev, sent=s["id"],
                         observation="A claim sentence has no citation, number, statistical marker, figure/table reference, "
                                     "or measurement sentence in its own or adjacent sentence(s).",
                         signal=f"strong={strong}, causal={causal}; evidence window=±1 sentence")
        # design mismatch: causal claims in observational work
        if self.design["type"] == "observational":
            for s in claims:
                if CAUSAL_RE.search(s["text"]) and s["role"] in ("results", "discussion", "conclusion", "abstract"):
                    if not HEDGE_RE.search(s["text"]):
                        self.add("argument_chain", "causal_claim_in_observational_design", "high", sent=s["id"],
                                 observation="Causal language is used for an observational/correlational design without hedging; "
                                             "the design cannot support causal attribution.",
                                 signal=f"design={self.design['type']}; causal cue in {s['role']}")
        # 'significant' with no statistical marker in the paragraph
        for s in self.by_role("results", "discussion", "conclusion", "abstract"):
            if re.search(r"\bsignifican\w*\b|显著", s["text"], re.I):
                p = self.paras.get(s["paragraph"], {})
                sibs = [self.sents[x]["text"] for x in p.get("sentences", []) if x in self.sents]
                if not any(re.search(r"\bp\s*[<>=]\s*0?\.\d+|CI\b|置信区间|p\s*值", t, re.I) for t in sibs) and not s["has_stat"]:
                    self.add("argument_chain", "significance_without_statistic", "medium", sent=s["id"],
                             observation="'Significant' is claimed without a p value/CI/statistical marker in the paragraph.",
                             signal="no p/CI marker in paragraph")
        # citations without reference entries
        if self.doc.get("reference_numbers"):
            refs = {n.strip() for r in self.doc["reference_numbers"] for n in r.split(",") if n.strip()}
            missing = []
            for s in self.body_sents:
                for c in s["citations"]:
                    if c["style"] == "bracket":
                        for lab in c["labels"]:
                            if lab not in refs:
                                missing.append((s["id"], c["marker"]))
            if missing:
                first = self.sents[missing[0][0]]
                self.add("argument_chain", "citation_without_reference", "medium", sent=first["id"],
                         observation="Bracketed citation numbers are used in the text without a matching entry in the "
                                     "reference list: " + ", ".join(sorted({m for _, m in missing}))[:120],
                         signal=f"{len(missing)} dangling citation marker(s)")
        elif any(s["citations"] for s in self.body_sents):
            self.add("argument_chain", "citations_without_reference_list", "medium",
                     sent=next((s["id"] for s in self.body_sents if s["citations"]), None),
                     observation="The manuscript cites literature but no numbered reference list was detected.",
                     signal="citations present, reference_numbers empty")

    def detect_redundancy(self):
        sents = [s for s in self.body_sents if len(re.findall(r"[A-Za-z0-9\u4e00-\u9fff]+", s["text"])) >= 8]
        pairs = []
        n = len(sents)
        for i in range(n):
            for j in range(i + 1, n):
                a, b = sents[i], sents[j]
                if a["paragraph"] == b["paragraph"] and abs(a["order"] - b["order"]) <= 1:
                    continue
                if a["role"] in ("references", "acknowledgements") or b["role"] in ("references", "acknowledgements"):
                    continue
                simv = sim(a["text"], b["text"])
                if simv >= 0.55 or (squash(a["text"]) == squash(b["text"]) and simv >= 0.9):
                    pairs.append((simv, a, b))
        pairs.sort(key=lambda x: -x[0])
        exact = 0
        for simv, a, b in pairs[:12]:
            same_role = a["role"] == b["role"]
            abstract_pair = "abstract" in (a["role"], b["role"])
            if same_role and not abstract_pair:
                severity = "medium"
            elif abstract_pair:
                severity = "low"
            else:
                severity = "medium"
            label = "verbatim_duplicate" if squash(a["text"]) == squash(b["text"]) else "near_duplicate"
            if label == "verbatim_duplicate":
                exact += 1
            self.add("redundancy", "duplicate_sentence", severity, sent=a["id"], related=[b["id"]],
                     observation=f"{label.replace('_', ' ').title()} ({simv:.2f} similarity) across "
                                 f"{a['role']} and {b['role']} sections; consider merging or replacing one with a cross-reference.",
                     signal=f"similarity={simv:.2f}, exact={squash(a['text']) == squash(b['text'])}")
        # paragraph-level duplicates
        paras = [p for p in self.doc["paragraphs"] if p["role"] not in ("references", "acknowledgements") and p["word_count"] >= 25]
        seen = set()
        for i in range(len(paras)):
            for j in range(i + 1, len(paras)):
                a, b = paras[i], paras[j]
                if a["section_id"] == b["section_id"]:
                    continue
                if (a["id"], b["id"]) in seen:
                    continue
                simv = sim(a["text"], b["text"])
                if simv >= 0.5:
                    seen.add((a["id"], b["id"]))
                    self.add("redundancy", "duplicate_paragraph", "medium", para=a["id"], related=[b["id"]],
                             observation=f"Paragraphs P{a['id'][1:]} ({a['role']}) and P{b['id'][1:]} ({b['role']}) "
                                         f"are {simv:.2f}-similar; one may be redundant or should be condensed into a cross-reference.",
                             signal=f"paragraph similarity={simv:.2f}")
                    if len(seen) >= 3:
                        break
            if len(seen) >= 3:
                break
        # repeated distinctive 4-grams across 3+ sections
        grams = {}
        for s in self.body_sents:
            words = re.findall(r"[a-z]{3,}", squash(s["text"]))
            for k in range(len(words) - 3):
                key = " ".join(words[k:k + 4])
                if sum(1 for w in words[k:k + 4] if w in STOP) >= 2:
                    continue
                grams.setdefault(key, []).append(s)
        repeated = []
        for key, ss in grams.items():
            secs = {x["section"] for x in ss}
            if len(secs) >= 3:
                repeated.append((len(secs), key, ss))
        repeated.sort(key=lambda x: -x[0])
        for nsec, key, ss in repeated[:3]:
            self.add("redundancy", "repeated_phrase_across_sections", "low", sent=ss[0]["id"],
                     related=[x["id"] for x in ss[1:4] if x["id"] != ss[0]["id"]],
                     observation=f"The phrase '{key}' recurs in {nsec} sections; repeated framing may indicate redundancy "
                                 "or an insufficiently developed transition between sections.",
                     signal=f"sections={nsec}, phrase={key!r}")
        self.metrics["duplicate_pairs"] = len(pairs)
        self.metrics["exact_duplicates"] = exact

    def detect_paragraph_relations(self):
        # overlong / very short paragraphs
        by_sec = {}
        for p in self.doc["paragraphs"]:
            by_sec.setdefault(p["section_id"], []).append(p)
        for p in self.doc["paragraphs"]:
            if p["role"] in ("references", "acknowledgements"):
                continue
            if p["word_count"] > 220:
                self.add("paragraph_relations", "overlong_paragraph", "low", para=p["id"],
                         observation=f"Paragraph is {p['word_count']} words long (>220); it probably carries more than one "
                                     "function (background + gap + aim, or result + interpretation). Consider splitting by function.",
                         signal=f"words={p['word_count']}")
            if p["word_count"] < 18 and len(by_sec.get(p["section_id"], [])) >= 4 and p["role"] not in ("abstract",):
                self.add("paragraph_relations", "very_short_paragraph", "low", para=p["id"],
                         observation=f"Paragraph is only {p['word_count']} words in a multi-paragraph section; check whether it "
                                     "is a stray fragment that should be merged with a neighbour.",
                         signal=f"words={p['word_count']}")
        # section transitions
        seq = [s for s in self.main_order if s.get("root_role") not in
               ("abstract", "references", "acknowledgements", "appendix", None)]
        for a, b in zip(seq, seq[1:]):
            ap = self.paras.get(a["paragraphs"][-1]) if a["paragraphs"] else None
            bp = self.paras.get(b["paragraphs"][0]) if b["paragraphs"] else None
            if not ap or not bp:
                continue
            a_sents = [self.sents[x] for x in ap["sentences"] if x in self.sents]
            b_sents = [self.sents[x] for x in bp["sentences"] if x in self.sents]
            if not a_sents or not b_sents:
                continue
            first_b = b_sents[0]["text"]
            last_a = a_sents[-1]["text"]
            if not CONNECTIVES.search(first_b) and not re.search(
                    r"(?:below|next|following|we therefore|to test|here|如下|接下来|因此|为此|为了检验|下一节)", last_a + " " + first_b, re.I):
                self.add("paragraph_relations", "abrupt_section_transition", "low", sent=b_sents[0]["id"],
                         related=[a_sents[-1]["id"]],
                         observation=f"The transition from '{a['heading']}' to '{b['heading']}' has no connective or "
                                     "forward-linking sentence on either side; consider one linking sentence that states why "
                                     "the next section follows.",
                         signal="no connective at section start; previous section does not point forward")
        # paragraph-to-paragraph jumps inside a section
        for sec in self.main_order:
            if sec.get("root_role") in ("abstract", "references", "acknowledgements", "appendix"):
                continue
            for prev_id, next_id in zip(sec["paragraphs"], sec["paragraphs"][1:]):
                prev, nxt = self.paras[prev_id], self.paras[next_id]
                prev_s = [self.sents[x] for x in prev["sentences"] if x in self.sents]
                next_s = [self.sents[x] for x in nxt["sentences"] if x in self.sents]
                if not prev_s or not next_s:
                    continue
                first_next = next_s[0]["text"]
                if CONNECTIVES.search(first_next):
                    continue
                if not prev_s[-1]["has_number"] and not prev_s[-1]["has_stat"]:
                    continue
                if overlap(prev_s[-1]["text"], first_next) >= 0.15:
                    continue
                self.add("paragraph_relations", "jump_after_result", "low", sent=next_s[0]["id"],
                         related=[prev_s[-1]["id"]],
                         observation="A paragraph begins without a connective right after a data-heavy sentence and shares "
                                     "little vocabulary with it; check whether an interpretation/link sentence is missing.",
                         signal="no connective; low overlap with previous paragraph's last sentence")
        # orphan paragraphs in intro/discussion with no citations/numbers and low topical overlap
        for p in self.doc["paragraphs"]:
            if p["role"] not in ("introduction", "background", "discussion"):
                continue
            ps = [self.sents[x] for x in p["sentences"] if x in self.sents]
            if not ps or len(ps) < 2:
                continue
            if any(s["has_citation"] or s["has_number"] or s["fig_refs"] for s in ps):
                continue
            sec = self.sections.get(p["section_id"], {})
            sec_terms = content_tokens(sec.get("heading", ""))
            para_terms = content_tokens(p["text"])
            if sec_terms and not (sec_terms & para_terms):
                self.add("paragraph_relations", "off_topic_paragraph", "low", para=p["id"],
                         observation="Paragraph has no citations/data and shares no content terms with its section heading; "
                                     "check whether it belongs in this section or needs a linking sentence.",
                         signal=f"heading terms not found in paragraph")

    def detect_conclusion_boundary(self):
        concl = self.by_role("conclusion", "discussion", "abstract")
        results_text = " ".join(s["text"] for s in self.by_role("results", "discussion"))
        results_nums = {x for s in self.by_role("results") for x in s["numbers"]}
        abstract_nums = {x for s in self.by_role("abstract") for x in s["numbers"]}
        limit_text = " ".join(s["text"] for s in self.body_sents if s["role"] in ("limitations", "discussion", "conclusion"))
        has_limit = bool(LIMITATION_RE.search(limit_text)) or any(
            s.get("root_role") == "limitations" for s in self.sections.values())
        if not has_limit and any(s.get("root_role") == "conclusion" for s in self.sections.values()):
            cs = self.by_role("conclusion", "discussion")
            if cs:
                self.add("conclusion_boundary", "no_limitations_discussion", "medium", sent=cs[-1]["id"],
                         observation="No limitation/caveat sentence or Limitations section was found, although the manuscript "
                                     "draws a conclusion; consider stating scope limits, sample limits and what was not measured.",
                         signal="limitation cue regex found none")
        # overclaim: universal/strong words without hedging in conclusion/discussion
        for s in concl:
            if STRONG_RE.search(s["text"]) and not HEDGE_RE.search(s["text"]):
                sev = "high" if s["role"] == "conclusion" else "medium"
                self.add("conclusion_boundary", "universal_or_proof_language", sev, sent=s["id"],
                         observation="Strong universal/proof language appears without hedging; check whether the design and "
                                     "evidence can support a claim of this scope.",
                         signal="strong cue without hedge")
            if GENERAL_RE.search(s["text"]) and not HEDGE_RE.search(s["text"]):
                self.add("conclusion_boundary", "over_generalization", "medium", sent=s["id"],
                         observation="The conclusion generalises beyond the studied setting/sample without supporting scope evidence.",
                         signal="generalization cue without hedge")
        # causal claims in conclusion for observational design
        if self.design["type"] == "observational":
            for s in concl:
                if CAUSAL_RE.search(s["text"]) and not HEDGE_RE.search(s["text"]) and s["role"] in ("conclusion", "discussion"):
                    self.add("conclusion_boundary", "causal_conclusion_from_observational", "high", sent=s["id"],
                             observation="The conclusion/discussion makes a causal statement from an observational design without hedging.",
                             signal="causal cue; design=observational; no hedge")
        # new numbers in conclusion not in results or abstract
        for s in self.by_role("conclusion", "discussion"):
            for num in s["numbers"]:
                if num not in results_nums and num not in abstract_nums:
                    self.add("conclusion_boundary", "new_number_in_conclusion", "medium", sent=s["id"],
                             observation=f"The number '{num}' appears in the {s['role']} but not in the Results/Abstract; "
                                         "check that no new evidence is introduced at the closing.",
                             signal=f"number={num}")
        # abstract numbers absent from results
        for s in self.by_role("abstract"):
            for num in s["numbers"]:
                if results_nums and num not in results_nums:
                    self.add("conclusion_boundary", "abstract_number_absent_from_results", "medium", sent=s["id"],
                             observation=f"Abstract reports '{num}', which does not appear in the Results; the abstract may "
                                         "overstate or misreport the evidence.",
                             signal=f"number={num}")
        # conclusion content far from results (answer mismatch)
        cs = self.by_role("conclusion")
        if cs and results_text:
            ctext = " ".join(s["text"] for s in cs)
            ov = overlap(ctext, results_text)
            if ov < 0.1 and len(content_tokens(ctext)) >= 5:
                self.add("conclusion_boundary", "conclusion_disconnected_from_results", "medium", sent=cs[0]["id"],
                         observation="The Conclusion shares little content with the Results; check whether every closing claim "
                                     "has a corresponding result.",
                         signal=f"content-word overlap={ov:.2f}")

    def detect_title_abstract(self):
        title = self.doc.get("title") or ""
        abs_sents = self.by_role("abstract")
        if title and abs_sents:
            if overlap(title, " ".join(s["text"] for s in abs_sents)) < 0.08:
                self.add("research_question_alignment", "title_abstract_mismatch", "low",
                         sent=abs_sents[0]["id"],
                         observation="The title and abstract share little content vocabulary; check that the title names the "
                                     "question/contribution the abstract actually reports.",
                         signal="low title-abstract term overlap")

    def run(self):
        self.metrics["words"] = self.doc["stats"]["words"]
        self.metrics["paragraphs"] = self.doc["stats"]["paragraphs"]
        self.metrics["sentences"] = self.doc["stats"]["sentences"]
        self.metrics["design"] = self.design
        self.metrics["sections"] = [
            {"id": s["id"], "heading": s["heading"], "role": s.get("root_role"), "words": s["word_count"],
             "paragraphs": s["paragraph_count"], "level": s.get("level")}
            for s in self.doc["sections"]]
        self.detect_section_structure()
        self.detect_question_alignment()
        self.detect_argument_chain()
        self.detect_redundancy()
        self.detect_paragraph_relations()
        self.detect_conclusion_boundary()
        self.detect_title_abstract()
        counts = {c: sum(1 for x in self.candidates if x["category"] == c) for c in CATEGORIES}
        self.metrics["candidates_by_category"] = counts
        return {
            "manuscript": {"title": self.doc.get("title"), "sha256": self.doc.get("sha256"),
                           "stats": self.doc.get("stats")},
            "metrics": self.metrics,
            "maps": self.maps,
            "candidates": self.candidates,
            "category_counts": counts,
            "note": "Candidates are leads from deterministic detectors. Judge each against the manuscript; reject "
                    "style preferences and false positives; coverage notes may say no_material_issue.",
        }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    args = ap.parse_args()
    work = Path(args.work)
    doc = read_json(work / "manuscript.json")
    if not doc:
        print("ERROR: run extract_manuscript.py first", file=sys.stderr)
        return 2
    out = Analyzer(doc).run()
    write_json(work / "analysis.json", out)
    print(json.dumps({
        "title": (doc.get("title") or "")[:100],
        "stats": doc["stats"],
        "design": out["metrics"]["design"]["type"],
        "category_counts": out["category_counts"],
        "section_order": [(r[0], r[2], r[1]) for r in out["metrics"]["section_order"]],
        "candidates": [(c["id"], c["category"], c["detector"], c["severity_hint"],
                        (c["location"].get("anchor") or "")[:60]) for c in out["candidates"][:25]],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
