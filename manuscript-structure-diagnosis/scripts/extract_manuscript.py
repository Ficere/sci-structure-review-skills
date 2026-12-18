#!/usr/bin/env python3
"""Extract the primary manuscript into sections / paragraphs / sentences with stable IDs.

Outputs <work>/manuscript.json, manuscript.txt, materials.json, corpus.txt.
IDs: sections S1.., paragraphs P1.., sentences P1.S1, materials M1...
"""
from __future__ import annotations

import argparse
import json
import re
import sys

sys.dont_write_bytecode = True
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import (  # noqa: E402
    extract_numbers, norm_text, read_json, read_text, relpath, sha256_file, short, write_json,
)

ROLE_PATTERNS = [
    ("abstract", r"^(?:abstract|summary|摘要)$"),
    ("introduction", r"^(?:\d+[.)]?\s*)?(?:introduction|background|motivation|引言|前言|背景|绪论)\b"),
    ("methods", r"^(?:\d+(?:\.\d+)*[.)]?\s*)?(?:methods?|methodology|materials and methods|materials? & methods|experimental(?: procedures?| setup)?|study design|participants|方法|材料与方法|研究方法|实验方法)\b"),
    ("results", r"^(?:\d+(?:\.\d+)*[.)]?\s*)?(?:results?|findings|结果)\b"),
    ("discussion", r"^(?:\d+(?:\.\d+)*[.)]?\s*)?(?:discussion|讨论)\b"),
    ("conclusion", r"^(?:\d+(?:\.\d+)*[.)]?\s*)?(?:conclusions?|concluding remarks|summary and outlook|结论)\b"),
    ("limitations", r"^(?:\d+(?:\.\d+)*[.)]?\s*)?(?:limitations?|caveats?|局限|不足)\b"),
    ("references", r"^(?:\d+(?:\.\d+)*[.)]?\s*)?(?:references|bibliography|参考文献)\b"),
    ("acknowledgements", r"^(?:\d+(?:\.\d+)*[.)]?\s*)?(?:acknowledg(?:e)?ments?|funding|致谢)\b"),
    ("appendix", r"^(?:\d+(?:\.\d+)*[.)]?\s*)?(?:appendix|supplementary|附录)\b"),
    ("related_work", r"^(?:\d+(?:\.\d+)*[.)]?\s*)?(?:related work|literature review|相关工作|文献综述)\b"),
]
MAIN_ROLES = ["abstract", "introduction", "related_work", "methods", "results", "discussion",
              "conclusion", "limitations", "references", "acknowledgements", "appendix"]
SECTION_WORDS = re.compile(
    r"^(?:\d+(?:\.\d+)*[.)]?\s+)?(?:abstract|introduction|background|related work|motivation|methods?|"
    r"materials and methods|methodology|experimental(?: procedures?| setup)?|results?|discussion|"
    r"conclusions?|limitations?|references|bibliography|acknowledg(?:e)?ments?|appendix|"
    r"supplementary(?: information| material)?|study design|participants|摘要|引言|前言|背景|相关工作|"
    r"方法|材料与方法|实验|结果|讨论|结论|局限|未来工作|参考文献|致谢|附录)$",
    re.I,
)
ABBREV = ["e.g.", "i.e.", "et al.", "vs.", "Fig.", "fig.", "Eq.", "Eqs.", "Ref.", "No.", "Dr.",
          "Mr.", "Ms.", "Prof.", "approx.", "cf.", "etc.", "p.", "pp.", "al.", "i.e", "e.g"]
ABBR_RE = re.compile(r"(?<![A-Za-z])(" + "|".join(re.escape(a) for a in ABBREV) + r")\s*")
SENT_SPLIT = re.compile(r"(?<=[。！？])\s*|(?<=[.!?])\s+(?=[A-Z0-9\"“(\u4e00-\u9fff])")
CITE_BRACKET = re.compile(r"\[(\d+(?:\s*[,\-–]\s*\d+)*)\]")
CITE_AUTHOR = re.compile(r"\(([A-Z][A-Za-z\-]+(?:\s+et al\.?)?(?:,)?\s+(?:19|20)\d{2}[a-z]?)\)")
CITE_NARR = re.compile(r"\b([A-Z][A-Za-z\-]+(?:\s+et al\.?)?)\s*\(((?:19|20)\d{2}[a-z]?)\)")
FIG_REF = re.compile(r"\b(Fig(?:ure)?s?\.?\s*\d+[A-Za-z]?|Tables?\s*\d+[A-Za-z]?)\b", re.I)


def pdf_simple_text(data: bytes) -> str:
    text = data.decode("latin-1", errors="replace")
    out = []
    for m in re.finditer(r"\((?:\\.|[^\\()])*\)\s*Tj|\[(.*?)\]\s*TJ", text, re.S):
        chunk = m.group(0)
        if "TJ" in chunk and "Tj" not in chunk:
            parts = re.findall(r"\((?:\\.|[^\\()])*\)", chunk)
        else:
            parts = [chunk[: chunk.rfind(")") + 1]]
        for p in parts:
            s = p[1:-1]
            s = re.sub(r"\\([()\\])", r"\1", s).replace("\\n", "\n").replace("\\t", " ")
            if s:
                out.append(s)
    return "\n".join(out)


def extract_pdf_pages(path: Path):
    pages, route = [], None
    try:
        import fitz  # type: ignore
        doc = fitz.open(str(path))
        pages = [{"page": i + 1, "text": page.get_text("text") or ""} for i, page in enumerate(doc)]
        route = "pymupdf"
    except Exception:
        pass
    if not pages:
        import shutil
        import subprocess
        if shutil.which("pdftotext"):
            try:
                out = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, timeout=120)
                pages = [{"page": i + 1, "text": t} for i, t in enumerate((out.stdout or "").split("\f")) if t.strip()]
                route = "pdftotext"
            except Exception:
                pages = []
    if not pages:
        try:
            from pypdf import PdfReader  # type: ignore
            pages = [{"page": i + 1, "text": (pg.extract_text() or "")} for i, pg in enumerate(PdfReader(str(path)).pages)]
            route = "pypdf"
        except Exception:
            pass
    if not pages:
        try:
            raw = pdf_simple_text(path.read_bytes())
            if raw.strip():
                pages = [{"page": 1, "text": raw}]
                route = "builtin-simple-pdf"
        except Exception:
            pass
    return pages, route


def extract_docx_blocks(path: Path):
    blocks = []
    try:
        from docx import Document  # type: ignore
        doc = Document(str(path))
        for p in doc.paragraphs:
            text = norm_text(p.text)
            if not text:
                continue
            style = ""
            try:
                style = p.style.name or ""
            except Exception:
                style = ""
            blocks.append({"text": text, "style": style})
        for t in doc.tables:
            rows = [" | ".join(norm_text(c.text) for c in row.cells) for row in t.rows]
            txt = "\n".join(r for r in rows if r.strip())
            if txt.strip():
                blocks.append({"text": txt, "style": "Table"})
        return blocks, "python-docx"
    except Exception:
        pass
    try:
        with zipfile.ZipFile(path) as z:
            xml = z.read("word/document.xml").decode("utf-8", errors="replace")
        for m in re.finditer(r"<w:p[ >].*?</w:p>", xml, re.S):
            frag = m.group(0)
            texts = re.findall(r"<w:t[^>]*>(.*?)</w:t>", frag, re.S)
            text = norm_text("".join(texts))
            if not text:
                continue
            sm = re.search(r'w:pStyle w:val="([^"]+)"', frag)
            blocks.append({"text": text, "style": sm.group(1) if sm else ""})
        return blocks, "zip-xml"
    except Exception:
        return [], "failed"


def extract_plain_blocks(text: str):
    blocks = []
    buf = []
    for raw in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        s = raw.strip()
        if not s:
            if buf:
                blocks.append({"text": " ".join(buf), "style": ""})
                buf = []
            continue
        if re.match(r"^#{1,6}\s+\S", s):
            if buf:
                blocks.append({"text": " ".join(buf), "style": ""})
                buf = []
            blocks.append({"text": s, "style": "Heading"})
            continue
        cand = s.rstrip(" .:：")
        if len(s) < 100 and SECTION_WORDS.match(cand) and not s.endswith((".", "。")):
            if buf:
                blocks.append({"text": " ".join(buf), "style": ""})
                buf = []
            blocks.append({"text": s, "style": "Heading"})
            continue
        buf.append(s)
    if buf:
        blocks.append({"text": " ".join(buf), "style": ""})
    return blocks


def heading_level(block):
    style = (block.get("style") or "").lower()
    text = block.get("text") or ""
    m = re.match(r"^(#{1,6})\s+\S", text)
    if m:
        return len(m.group(1))
    if style.startswith("heading"):
        m = re.search(r"(\d+)", style)
        return int(m.group(1)) if m else 1
    if style == "title":
        return 0
    if style in ("subtitle",):
        return 0
    cand = re.sub(r"^#{1,6}\s+", "", text).strip()
    if len(cand) <= 100 and SECTION_WORDS.match(cand.rstrip(" .:：")) and not cand.endswith((".", "。")):
        m = re.match(r"^(\d+(?:\.\d+)*)", cand)
        return (m.group(1).count(".") + 1) if m else 1
    return None


def clean_heading(text):
    t = re.sub(r"^#{1,6}\s+", "", text).strip()
    t = re.sub(r"^(?:\d+(?:\.\d+)*[.)]?\s+)", "", t).strip()
    return t.rstrip(" .:：")


def section_role(heading):
    h = norm_text(heading).lower().strip()
    for role, pat in ROLE_PATTERNS:
        if re.match(pat, h, re.I):
            return role
    return "other"


def split_sentences(text):
    protected = ABBR_RE.sub(lambda m: m.group(1).replace(".", "§") + " ", text)
    parts = [p.strip() for p in SENT_SPLIT.split(protected) if p and p.strip()]
    out = [p.replace("§", ".") for p in parts]
    # merge tiny fragments that have no letters (e.g., reference numbers) into the previous sentence
    merged = []
    for p in out:
        if merged and len(p) < 2:
            merged[-1] = merged[-1] + " " + p
        else:
            merged.append(p)
    return merged or [text.strip()]


def extract_source_blocks(path: Path, kind: str):
    if kind == "pdf":
        pages, route = extract_pdf_pages(path)
        blocks = []
        for pg in pages:
            for b in extract_plain_blocks(pg["text"]):
                b["page"] = pg["page"]
                blocks.append(b)
        return blocks, route
    if kind == "docx":
        blocks, route = extract_docx_blocks(path)
        return [dict(b, page=None) for b in blocks], route
    if kind == "html":
        raw = read_text(path)
        raw = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw)
        raw = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</li>|</h[1-6]>", "\n", raw)
        raw = re.sub(r"<[^>]+>", " ", raw)
        return [dict(b, page=None) for b in extract_plain_blocks(raw)], "html"
    return [dict(b, page=None) for b in extract_plain_blocks(read_text(path))], "plain"


def build_document(blocks, source_path, source_rel, kind, prefix_par="P", prefix_sec="S"):
    """Turn blocks into sections/paragraphs/sentences. prefix_par='P' for manuscript, 'M' for materials."""
    sections, paragraphs, sentences = [], [], []
    stack = []
    current = None
    title = None
    for b in blocks:
        text = norm_text(b["text"])
        if not text:
            continue
        lvl = heading_level(b)
        if lvl is not None:
            heading = clean_heading(text)
            role = section_role(heading)
            if title is None and not sections and not paragraphs and lvl in (0, 1) and role == "other":
                # a leading non-section heading is the manuscript title
                title = heading
                continue
            parent = None
            while stack and stack[-1]["level"] >= lvl:
                stack.pop()
            if stack:
                parent = stack[-1]["id"]
            sid = f"{prefix_sec}{len(sections) + 1}"
            sec = {"id": sid, "heading": heading, "level": lvl, "role": role, "parent": parent,
                   "paragraphs": [], "start_paragraph": len(paragraphs) + 1, "page": b.get("page")}
            if parent:
                par = next((s for s in sections if s["id"] == parent), None)
                if par and par.get("root_role"):
                    sec["root_role"] = par["root_role"]
            if role in MAIN_ROLES:
                sec["root_role"] = role
            elif parent and sec.get("root_role") is None:
                sec["root_role"] = "other"
            sections.append(sec)
            stack.append(sec)
            current = sec
            continue
        # paragraph
        if current is None:
            current = {"id": f"{prefix_sec}{len(sections) + 1}", "heading": title or "(front matter)",
                       "level": 0, "role": "front_matter", "root_role": "front_matter", "parent": None,
                       "paragraphs": [], "start_paragraph": len(paragraphs) + 1, "page": b.get("page")}
            sections.append(current)
            stack.append(current)
        pid = f"{prefix_par}{len(paragraphs) + 1}"
        sents = split_sentences(text)
        srecs = []
        for j, stext in enumerate(sents, start=1):
            srecs.append({"id": f"{pid}.S{j}", "paragraph": pid, "section": current["id"],
                          "role": current.get("root_role") or current.get("role"),
                          "text": stext, "order": len(sentences) + len(srecs) + 1})
        rec = {"id": pid, "section_id": current["id"], "section": current["heading"],
               "role": current.get("root_role") or current.get("role"),
               "text": text, "sentences": [s["id"] for s in srecs],
               "page": b.get("page"), "word_count": len(re.findall(r"[A-Za-z0-9\u4e00-\u9fff]+", text)),
               "locator": f"§{current['heading']} ¶{len(current['paragraphs']) + 1}" + (f" (p.{b['page']})" if b.get("page") else "")}
        paragraphs.append(rec)
        sentences.extend(srecs)
        current["paragraphs"].append(pid)
    for sec in sections:
        sec["paragraph_count"] = len(sec["paragraphs"])
        sec["word_count"] = sum(p["word_count"] for p in paragraphs if p["section_id"] == sec["id"])
    # annotate citations / figures / numbers per sentence
    ref_numbers = set()
    for sec in sections:
        if (sec.get("root_role") == "references") or sec.get("role") == "references":
            for pid in sec["paragraphs"]:
                ptxt = next((p["text"] for p in paragraphs if p["id"] == pid), "")
                for m in CITE_BRACKET.finditer(ptxt):
                    ref_numbers.add(m.group(1))
    for s in sentences:
        t = s["text"]
        cites = []
        for m in CITE_BRACKET.finditer(t):
            cites.append({"style": "bracket", "marker": m.group(0), "labels": re.findall(r"\d+", m.group(1))})
        for m in CITE_AUTHOR.finditer(t):
            cites.append({"style": "author_year", "marker": m.group(0), "labels": [m.group(1)]})
        for m in CITE_NARR.finditer(t):
            cites.append({"style": "narrative", "marker": m.group(0), "labels": [m.group(1)]})
        s["citations"] = cites
        s["has_citation"] = bool(cites)
        s["fig_refs"] = [m.group(0) for m in FIG_REF.finditer(t)]
        s["numbers"] = [x["raw"] for x in extract_numbers(t)]
        s["has_number"] = bool(s["numbers"])
        s["has_stat"] = bool(re.search(r"\b(?:p\s*[<>=]\s*0?\.\d+|n\s*=\s*\d+|CI\b|95%\s*CI|±|standard deviation|\bSD\b|significan|α\s*=|odds ratio|hazard ratio|r\s*=)", t, re.I))
        s["is_question"] = t.rstrip().endswith("?") or t.rstrip().endswith("？")
    return {"source_path": str(source_path), "source_relpath": source_rel, "kind": kind,
            "title": title, "sections": sections, "paragraphs": paragraphs, "sentences": sentences,
            "reference_numbers": sorted(ref_numbers, key=lambda x: int(x.split(",")[0]) if x else 0)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="/input")
    ap.add_argument("--work", default="/app/work")
    args = ap.parse_args()
    input_dir = Path(args.input)
    work = Path(args.work)
    ctx = read_json(work / "case_context.json")
    if not ctx:
        print("ERROR: run discover.py first", file=sys.stderr)
        return 2
    warnings = []
    ms_path = Path(ctx["manuscript_path"])
    blocks, route = extract_source_blocks(ms_path, ctx["manuscript_kind"])
    if not blocks:
        print("ERROR: manuscript extraction failed; check the PDF text route / DOCX.", file=sys.stderr)
        return 2
    doc = build_document(blocks, ms_path, ctx["manuscript_relpath"], ctx["manuscript_kind"])
    doc["route"] = route
    if doc["title"] is None:
        for p in doc["paragraphs"][:3]:
            if len(p["text"]) < 200:
                doc["title"] = p["text"]
                break
        warnings.append("No title heading detected; title inferred from the first short paragraph.")
    if not doc["sections"] or all(s.get("role") in ("front_matter", "other") for s in doc["sections"]):
        warnings.append("Few/no recognised section headings; section roles may be unreliable. "
                        "Use work/manuscript.json IDs and explain inferred structure in the review.")
    total_words = sum(p["word_count"] for p in doc["paragraphs"])
    doc["stats"] = {
        "sections": len(doc["sections"]), "paragraphs": len(doc["paragraphs"]),
        "sentences": len(doc["sentences"]), "words": total_words,
        "sections_by_role": {r: sum(1 for s in doc["sections"] if s.get("root_role") == r)
                             for r in sorted({s.get("root_role") or "other" for s in doc["sections"]})},
        "citation_markers": sum(len(s["citations"]) for s in doc["sentences"]),
        "reference_entries": len(doc["reference_numbers"]),
    }
    doc["sha256"] = sha256_file(ms_path)
    write_json(work / "manuscript.json", doc)
    # plain text copy
    lines = []
    if doc.get("title"):
        lines.append(f"# {doc['title']}\n")
    for sec in doc["sections"]:
        if sec.get("role") == "front_matter":
            continue
        lines.append(f"\n## {sec['heading']}\n")
        for pid in sec["paragraphs"]:
            p = next(x for x in doc["paragraphs"] if x["id"] == pid)
            lines.append(p["text"] + "\n")
    (work / "manuscript.txt").write_text("\n".join(lines), encoding="utf-8")

    # materials (supporting documents)
    materials = {"sources": [], "paragraphs": [], "sections": [], "sentences": []}
    for i, m in enumerate(ctx.get("materials", []), start=1):
        mp = Path(m["path"])
        mblocks, mroute = extract_source_blocks(mp, m["kind"])
        if not mblocks:
            warnings.append(f"materials: {m['relpath']} produced no text")
            continue
        md = build_document(mblocks, mp, m["relpath"], m["kind"])
        materials["sources"].append({"source_id": f"S{i + 1}", "relpath": m["relpath"],
                                     "kind": m["kind"], "route": mroute,
                                     "paragraphs": len(md["paragraphs"])})
        for p in md["paragraphs"]:
            p2 = dict(p, id="M" + p["id"][1:], source_relpath=m["relpath"])
            materials["paragraphs"].append(p2)
        for s in md["sentences"]:
            s2 = dict(s, id="M" + s["id"][1:], paragraph="M" + s["paragraph"][1:],
                      section="M" + s["section"][1:])
            materials["sentences"].append(s2)
        for sec in md["sections"]:
            materials["sections"].append(dict(sec, id="M" + sec["id"][1:]))
    write_json(work / "materials.json", materials)

    corpus_parts = [norm_text(doc.get("title") or "")]
    corpus_parts += [p["text"] for p in doc["paragraphs"]]
    corpus_parts += [p["text"] for p in materials["paragraphs"]]
    corpus = norm_text("\n".join(corpus_parts))
    (work / "corpus.txt").write_text(corpus, encoding="utf-8")

    print(json.dumps({
        "title": short(doc.get("title") or "", 120), "stats": doc["stats"],
        "route": route, "sections": [(s["id"], s["heading"], s.get("root_role"), s["word_count"]) for s in doc["sections"]][:20],
        "materials": [m["relpath"] for m in materials["sources"]], "warnings": warnings,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
