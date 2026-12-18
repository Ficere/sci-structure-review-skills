#!/usr/bin/env python3
"""Discover the case: case.json, task.md, the manuscript, supporting materials, contract.

Writes <work>/case_context.json and prints a summary. The primary manuscript is selected
by explicit case.json path, then by folder/name hints, then by longest text.
"""
from __future__ import annotations

import argparse
import json
import re
import sys

sys.dont_write_bytecode = True
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import find_files, guess_kind, read_json, read_text, relpath, sha256_file, short, write_json  # noqa: E402

DEFAULT_CONTRACT = ["case_id", "status", "deliverable", "preserved_facts", "evidence_map",
                    "change_log", "version_boundary"]
TEXT_KINDS = {"pdf", "docx", "markdown", "text", "latex", "html", "json", "table", "xml", "yaml"}
SKIP_NAMES = {"case.json", "task.md", "public-manifest.json", "environment.json", "result.json",
              "workorder.json", "rubric.json", "rubric.md", "grading_rubric.md", "criteria.md"}
MANUSCRIPT_HINTS = ("manuscript", "draft", "paper", "article", "submission", "revised", "structure",
                    "稿件", "论文", "正文")
MATERIAL_HINTS = ("reviewer", "comment", "outline", "guideline", "journal", "template", "rubric",
                  "note", "instruction", "材料", "批注", "审稿")


def walk_keys(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = f"{path}.{k}" if path else str(k)
            yield p, k.lower(), v
            yield from walk_keys(v, p)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from walk_keys(v, f"{path}[{i}]")


def find_case(input_dir):
    for c in (input_dir / "case.json", input_dir / "input" / "case.json"):
        if c.exists():
            return c
    for f in find_files(input_dir, {".json"}):
        if f.name.lower() == "case.json":
            return f
    return None


def parse_contract(case):
    fields = list(DEFAULT_CONTRACT)
    raw = {}
    if isinstance(case, dict):
        for key in ("output_contract", "output_fields", "result_schema", "contract"):
            oc = case.get(key)
            if isinstance(oc, dict):
                raw.update(oc)
                for k in oc:
                    if k not in fields:
                        fields.append(k)
            elif isinstance(oc, list):
                for k in oc:
                    if isinstance(k, str) and k not in fields:
                        fields.append(k)
    return fields, raw


def instruction_text(case, task_md):
    parts = []
    for p, k, v in walk_keys(case):
        if isinstance(v, str) and k in ("task_instruction", "instruction", "instructions", "request",
                                        "description", "prompt", "task", "objective", "brief"):
            if len(v) < 8000:
                parts.append(v)
    text = "\n".join(parts)
    if not text and task_md.exists():
        text = read_text(task_md)
    return text


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    args = ap.parse_args()
    input_dir = Path(args.input)
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    warnings = []
    case_path = find_case(input_dir)
    case = read_json(case_path, {}) or {}
    task_md = input_dir / "task.md"
    task_text = read_text(task_md) if task_md.exists() else ""
    instr = instruction_text(case, task_md)

    files = []
    for f in find_files(input_dir):
        low = f.name.lower()
        if low in SKIP_NAMES or "workorder" in low or "rubric" in low or low.endswith(".py"):
            continue
        kind = guess_kind(f)
        if kind not in TEXT_KINDS:
            continue
        if any(part in ("resources", "dataset", "datasets") for part in f.parts):
            continue
        files.append({"path": f, "kind": kind, "relpath": relpath(f, input_dir), "bytes": f.stat().st_size})

    # explicit manuscript path from case.json
    explicit = None
    for p, k, v in walk_keys(case):
        if isinstance(v, str) and k in ("manuscript_path", "manuscript", "draft_path", "paper_path",
                                        "input_file", "source_file", "file_path", "document"):
            for item in files:
                if item["relpath"] == v or item["path"].name == Path(v).name:
                    explicit = item
                    break
        if explicit:
            break
    if explicit is None:
        # prefer explicit folder / name hint
        hint_candidates = [x for x in files if any(h in x["relpath"].lower() for h in MANUSCRIPT_HINTS)
                           and not any(h in x["relpath"].lower() for h in MATERIAL_HINTS)]
        if hint_candidates:
            explicit = max(hint_candidates, key=lambda x: x["bytes"])
    if explicit is None:
        candidates = [x for x in files if x["kind"] in ("pdf", "docx", "markdown", "text", "latex")]
        if candidates:
            explicit = max(candidates, key=lambda x: x["bytes"])
            warnings.append("No manuscript hint found; selected the largest text document as manuscript.")
    if explicit is None:
        print(json.dumps({"error": "E_NO_MANUSCRIPT", "detail": "no text manuscript found under input"}, ensure_ascii=False), file=sys.stderr)
        return 2

    manuscript = explicit["path"]
    materials = [x for x in files if x["path"] != manuscript]
    # also explicit material paths
    for p, k, v in walk_keys(case):
        if isinstance(v, str) and k in ("materials", "supporting_materials", "supplementary", "comments"):
            cand = input_dir / v
            if cand.exists() and cand.is_file() and cand != manuscript:
                if not any(m["path"] == cand for m in materials):
                    materials.append({"path": cand, "kind": guess_kind(cand), "relpath": relpath(cand, input_dir),
                                      "bytes": cand.stat().st_size})

    contract_fields, contract_raw = parse_contract(case)
    case_id = (case.get("case_id") if isinstance(case, dict) else None) or "unknown-case"
    lang = (case.get("language") if isinstance(case, dict) else None)
    if not lang:
        probe = read_text(manuscript, limit=6000) or instr
        cjk = len(re.findall(r"[\u4e00-\u9fff]", probe))
        lang = "zh" if cjk > 60 else "en"
    word_limit = None
    for p, k, v in walk_keys(case):
        if k in ("word_limit", "max_words", "target_words", "word_count_limit"):
            try:
                word_limit = int(str(v).split("-")[-1])
            except Exception:
                pass
    required_sections = []
    for p, k, v in walk_keys(case):
        if isinstance(v, list) and k in ("required_sections", "sections", "must_cover"):
            required_sections.extend(str(x) for x in v if isinstance(x, str))
    categories = ["research_question_alignment", "section_structure", "argument_chain",
                  "paragraph_relations", "redundancy", "conclusion_boundary"]

    ctx = {
        "case_id": str(case_id),
        "manuscript_path": str(manuscript),
        "manuscript_relpath": explicit["relpath"],
        "manuscript_kind": explicit["kind"],
        "manuscript_sha256": sha256_file(manuscript)[:16],
        "materials": [{"path": str(m["path"]), "relpath": m["relpath"], "kind": m["kind"]} for m in materials],
        "language": lang,
        "word_limit": word_limit,
        "required_sections": required_sections,
        "categories": categories,
        "output_contract_fields": contract_fields,
        "output_contract_raw": contract_raw,
        "instruction": instr[:8000],
        "task_md_path": str(task_md) if task_md.exists() else None,
        "case_json_path": str(case_path) if case_path else None,
        "warnings": warnings,
        "inventory": [{"relpath": x["relpath"], "kind": x["kind"], "bytes": x["bytes"]} for x in files],
    }
    write_json(work / "case_context.json", ctx)
    print(json.dumps({
        "case_id": ctx["case_id"], "manuscript": ctx["manuscript_relpath"], "kind": ctx["manuscript_kind"],
        "materials": [m["relpath"] for m in ctx["materials"]], "language": lang,
        "contract_fields": contract_fields, "warnings": warnings, "files": len(files),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
