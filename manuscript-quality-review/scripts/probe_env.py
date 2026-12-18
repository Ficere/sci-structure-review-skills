#!/usr/bin/env python3
"""probe_env.py — environment probe for the manuscript quality-review skill."""
from __future__ import annotations
import argparse, json, platform, shutil, sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/app/work")
    args = ap.parse_args()
    info = {"python": sys.version.split()[0], "platform": platform.platform(),
            "executable": sys.executable, "modules": {}, "converters": {}, "notes": []}
    for mod in ("docx", "fitz", "pdfplumber", "PIL", "numpy", "pandas"):
        try:
            m = __import__(mod)
            info["modules"][mod] = getattr(m, "__version__", "present")
        except Exception:
            info["modules"][mod] = None
    for tool in ("pdftotext", "pandoc", "python3"):
        info["converters"][tool] = shutil.which(tool)
    if not info["modules"].get("docx"):
        info["notes"].append("python-docx missing: .docx input needs conversion (pandoc or ask for text).")
    if not info["modules"].get("fitz") and not info["converters"].get("pdftotext"):
        info["notes"].append("No PDF text extractor: scanned/image PDFs need OCR; text-layer PDFs need fitz or pdftotext.")
    work = Path(args.work); work.mkdir(parents=True, exist_ok=True)
    (work / "env_report.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print("python:", info["python"], "| modules:", {k: bool(v) for k, v in info["modules"].items()})
    for n in info["notes"]:
        print("NOTE:", n)
    print("env report:", work / "env_report.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
