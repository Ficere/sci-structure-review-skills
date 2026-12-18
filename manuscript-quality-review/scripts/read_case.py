#!/usr/bin/env python3
"""read_case.py — inventory /input for the manuscript quality-review skill.

Finds the manuscript file, reads case.json's output_contract and task hints,
writes <work>/case_inventory.json and <work>/contract.json.

Usage:
  python3 read_case.py --input /input --work /app/work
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

MS_HINTS = ["manuscript", "paper", "article", "draft", "fulltext", "full-text", "text", "原稿", "论文", "稿件", "正文"]
NEG_HINTS = ["reviewer", "comment", "response", "contract", "manifest", "rubric", "example"]


def classify(p: Path):
    ext = p.suffix.lower()
    if ext in (".md", ".markdown", ".txt", ".rst", ".tex", ".bib", ".csv", ".tsv", ".json", ".yaml", ".yml"):
        return "text"
    if ext == ".docx":
        return "docx"
    if ext == ".pdf":
        return "pdf"
    if ext in (".png", ".jpg", ".jpeg", ".tif", ".tiff"):
        return "image"
    return "binary"


def score(rel):
    low = rel.lower()
    s = 0
    for h in MS_HINTS:
        if h in low:
            s += 8
    for h in NEG_HINTS:
        if h in low:
            s -= 10
    if low.startswith("materials/") or "/materials/" in low:
        s += 4
    if low in ("task.md", "case.json"):
        s -= 100
    if low.endswith((".md", ".txt")) and s > 0:
        s += 1
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    args = ap.parse_args()
    inp = Path(args.input)
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    files = []
    for p in sorted(inp.rglob("*")):
        if not p.is_file() or p.name.startswith("."):
            continue
        rel = str(p.relative_to(inp))
        files.append({"path": rel, "bytes": p.stat().st_size, "kind": classify(p), "sha256": dl.sha256_file(p)})
    case, case_path = {}, None
    for cand in (inp / "case.json", inp / "input" / "case.json"):
        if cand.exists():
            case_path = cand
            break
    if case_path is None:
        hits = sorted(inp.rglob("case.json"))
        if hits:
            case_path = hits[0]
    if case_path:
        try:
            case = json.loads(dl.read_text(case_path) or "{}")
        except Exception as exc:
            print("WARN: case.json parse failed:", exc)
    contract = case.get("output_contract") if isinstance(case, dict) else None
    if not isinstance(contract, dict):
        contract = {}
    cands = sorted(((score(f["path"]), f) for f in files if f["kind"] in ("text", "docx", "pdf")),
                   key=lambda x: (-x[0], x[1]["path"]))
    manuscript_path = None
    if cands and cands[0][0] > 0:
        manuscript_path = cands[0][1]["path"]
    else:
        rest = [f["path"] for f in files if f["kind"] in ("text", "docx", "pdf")
                and f["path"].lower() not in ("task.md", "case.json")]
        if rest:
            manuscript_path = rest[0]
    task_text = ""
    for name in ("task.md", "TASK.md"):
        for base in (inp, case_path.parent if case_path else inp):
            p = base / name
            if p.exists():
                task_text = dl.read_text(p) or ""
                break
        if task_text:
            break
    if case_path:
        task_text += "\n" + (dl.read_text(case_path) or "")
    low = task_text.lower()
    hints = {"language": "zh" if len([c for c in task_text if "\u4e00" <= c <= "\u9fff"]) > 40 else "en",
             "facets_mentioned": [], "formats": [], "keywords": []}
    facet_words = {
        "fact_consistency": ["事实核验", "fact", "consistency", "internal consistency"],
        "citation_support": ["引用支持", "citation", "reference"],
        "methods_design": ["方法设计", "method", "design", "control"],
        "statistics_reporting": ["统计报告", "statistic", "p value", "sample size"],
        "argument_chain": ["论证链", "argument", "logic", "reasoning", "overclaim"],
        "academic_compliance": ["学术规范", "compliance", "ethic", "data availability", "conflict"],
    }
    for k, words in facet_words.items():
        if any(w in low for w in words):
            hints["facets_mentioned"].append(k)
    for fmt in ("json", "md", "markdown", "csv", "docx", "pdf"):
        if re.search(r"(?<![a-z])" + fmt + r"(?![a-z])", low):
            hints["formats"].append(fmt)
    for kw in ("severity", "严重度", "locator", "定位", "evidence", "依据", "needs_review", "待复核",
               "six facets", "六类", "typed finding", "结构化", "coverage", "检查项"):
        if kw in low:
            hints["keywords"].append(kw)
    inventory = {
        "input_dir": str(inp), "case_path": str(case_path) if case_path else None,
        "case_id": (case or {}).get("case_id") if isinstance(case, dict) else None,
        "case_keys": list(case.keys()) if isinstance(case, dict) else [],
        "output_contract_keys": list(contract.keys()), "output_contract": contract,
        "task_instruction": (case or {}).get("task_instruction") if isinstance(case, dict) else None,
        "files": files, "manuscript_path": manuscript_path,
        "manuscript_candidates": [f["path"] for sc, f in cands[:5]],
        "hints": hints,
    }
    (work / "case_inventory.json").write_text(json.dumps(inventory, ensure_ascii=False, indent=2), encoding="utf-8")
    (work / "contract.json").write_text(json.dumps(
        {k: (v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)) for k, v in contract.items()},
        ensure_ascii=False, indent=2), encoding="utf-8")
    print("case_id:", inventory["case_id"])
    print("input files:", len(files), "| manuscript:", manuscript_path)
    print("output_contract keys:", inventory["output_contract_keys"] or "(none found)")
    print("hints:", json.dumps(hints, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
