#!/usr/bin/env python3
"""segment_manuscript.py — read the manuscript into a stable, citable structure.

Outputs:
  <work>/manuscript.md            normalised text used by every later step
  <work>/manuscript_index.json    sections / paragraphs (P001…) / sentences (P001-S1…)
                                  with line numbers and raw offsets
  <work>/manuscript_outline.md    compact human-readable outline to cite from
  <work>/section_map.json         which expected sections are present

Usage:
  python3 segment_manuscript.py --input /input --work /app/work [--manuscript PATH]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import doclib as dl  # noqa: E402

EXPECTED = ["abstract", "introduction", "methods", "results", "discussion", "conclusions",
            "limitations", "references", "data_availability", "ethics", "funding", "conflicts",
            "acknowledgements", "supplementary"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    ap.add_argument("--manuscript", default=None)
    args = ap.parse_args()
    inp = Path(args.input)
    work = Path(args.work)
    work.mkdir(parents=True, exist_ok=True)
    inv_p = work / "case_inventory.json"
    inv = json.loads(inv_p.read_text(encoding="utf-8")) if inv_p.exists() else {}
    ms_rel = args.manuscript or inv.get("manuscript_path")
    if not ms_rel:
        print("ERROR: no manuscript path (pass --manuscript or run read_case.py first)")
        return 2
    ms_path = Path(ms_rel)
    if not ms_path.exists():
        ms_path = inp / ms_rel
    text, fmt, err = dl.load_manuscript_file(ms_path)
    if err or text is None:
        print(f"ERROR: cannot read manuscript {ms_rel}: {err}")
        return 2
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    (work / "manuscript.md").write_text(text, encoding="utf-8")
    index = dl.parse_manuscript(text, source_name=str(ms_rel))
    index["source_format"] = fmt
    index["source_sha256"] = dl.sha256_file(ms_path)
    index["converted"] = fmt not in ("md", "markdown", "txt")
    (work / "manuscript_index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")

    present = {}
    for sec in index["sections"]:
        k = sec["section"]
        present.setdefault(k, {"headings": [], "paragraphs": 0, "words": 0, "line_start": sec["line_start"],
                               "line_end": sec["line_end"]})
        if sec.get("heading"):
            present[k]["headings"].append(sec["heading"])
        for pid in sec["paragraphs"]:
            p = index["paragraphs"][pid]
            present[k]["paragraphs"] += 1
            present[k]["words"] += len(p["text"].split())
    section_map = {
        "source": str(ms_rel), "format": fmt,
        "present": present,
        "expected": {k: (k in present) for k in EXPECTED},
        "missing_core": [k for k in ("abstract", "introduction", "methods", "results", "discussion", "references")
                         if k not in present],
        "missing_compliance": [k for k in ("data_availability", "ethics", "funding", "conflicts") if k not in present],
        "counts": index["counts"],
    }
    (work / "section_map.json").write_text(json.dumps(section_map, ensure_ascii=False, indent=2), encoding="utf-8")

    sent_map = {b["pid"]: b.get("sentences", []) for b in index["blocks"] if b["kind"] == "paragraph"}
    lines = [f"# Manuscript outline — {ms_rel} ({fmt}, sha256 {index['source_sha256'][:16]}, "
             f"{index['counts']['words']} words, {index['counts']['paragraphs']} paragraphs)", "",
             "Present sections: " + ", ".join(sorted(present)), "",
             "Missing core: " + (", ".join(section_map["missing_core"]) or "none") + " | Missing compliance sections: " +
             (", ".join(section_map["missing_compliance"]) or "none"), ""]
    for sec in index["sections"]:
        lines.append(f"## `{sec['section']}` — {sec.get('heading') or '(no heading)'} (lines {sec['line_start']}–{sec['line_end']})")
        for pid in sec["paragraphs"]:
            p = index["paragraphs"][pid]
            preview = dl.normalize_ws(p["text"])[:140]
            lines.append(f"- **{pid}** · L{p['line_start']}–{p['line_end']} · {len(sent_map.get(pid, []))} sentences · "
                         f"{len(p['text'].split())} words")
            lines.append(f"  > {preview}{'…' if len(p['text']) > 140 else ''}")
            for s in sent_map.get(pid, []):
                lines.append(f"    - {s['id']}: {dl.normalize_ws(s['text'])[:170]}")
        lines.append("")
    (work / "manuscript_outline.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"manuscript: {ms_rel} ({fmt}) -> {work/'manuscript.md'}")
    print("counts:", json.dumps(index["counts"], ensure_ascii=False))
    print("present:", sorted(present))
    print("missing core:", section_map["missing_core"], "| missing compliance:", section_map["missing_compliance"])
    print("outline:", work / "manuscript_outline.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
