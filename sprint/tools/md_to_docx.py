"""Minimal Markdown to .docx converter (headings, paragraphs, bullets, numbered lists, tables, code blocks,
bold, italic, inline code, horizontal rules). Usage: python md_to_docx.py in.md out.docx"""
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor

INLINE = re.compile(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*\s][^*]*\*|_[^_\s][^_]*_)")


def add_inline(par, text):
    for chunk in INLINE.split(text):
        if not chunk:
            continue
        if chunk.startswith("**") and chunk.endswith("**"):
            par.add_run(chunk[2:-2]).bold = True
        elif chunk.startswith("`") and chunk.endswith("`"):
            r = par.add_run(chunk[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(9)
        elif (chunk.startswith("*") and chunk.endswith("*")) or (chunk.startswith("_") and chunk.endswith("_")):
            par.add_run(chunk[1:-1]).italic = True
        else:
            par.add_run(chunk)


def shade(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def split_row(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    cells, cur, tick = [], "", False
    for ch in line:
        if ch == "`":
            tick = not tick
        if ch == "|" and not tick:
            cells.append(cur.strip())
            cur = ""
        else:
            cur += ch
    cells.append(cur.strip())
    return cells


def convert(src, dst):
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(10.5)
    for s in doc.sections:
        s.left_margin = s.right_margin = Pt(54)
        s.top_margin = s.bottom_margin = Pt(54)
    lines = Path(src).read_text(encoding="utf8").splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.strip().startswith("```"):
            i += 1
            buf = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            p = doc.add_paragraph()
            r = p.add_run("\n".join(buf))
            r.font.name = "Consolas"
            r.font.size = Pt(8.5)
            i += 1
            continue
        if line.strip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:\-|]+\|\s*$", lines[i + 1]):
            header = split_row(line)
            i += 2
            body = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                body.append(split_row(lines[i]))
                i += 1
            n = len(header)
            t = doc.add_table(rows=1, cols=n)
            t.style = "Table Grid"
            for c, h in enumerate(header):
                cell = t.rows[0].cells[c]
                cell.text = ""
                r = cell.paragraphs[0].add_run(h)
                r.bold = True
                r.font.size = Pt(9)
                shade(cell, "D9E2F3")
            for row in body:
                cells = t.add_row().cells
                for c in range(n):
                    cells[c].text = ""
                    add_inline(cells[c].paragraphs[0], row[c] if c < len(row) else "")
                    for r in cells[c].paragraphs[0].runs:
                        r.font.size = Pt(9)
            doc.add_paragraph()
            continue
        img = re.match(r"^\s*!\[([^\]]*)\]\(([^)]+)\)\s*$", line)
        if img:
            path = (Path(src).parent / img.group(2)).resolve()
            if path.exists():
                doc.add_picture(str(path), width=Pt(300) if "mobile" in path.name else Pt(430))
                cap = doc.add_paragraph()
                r = cap.add_run(img.group(1))
                r.italic = True
                r.font.size = Pt(9)
            else:
                doc.add_paragraph(f"[missing image: {img.group(2)}]")
            i += 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*)", line)
        if m:
            level = min(len(m.group(1)), 4)
            h = doc.add_heading(level=level if level > 1 else 1)
            add_inline(h, m.group(2))
        elif re.match(r"^\s*([-*])\s+", line):
            indent = len(line) - len(line.lstrip())
            p = doc.add_paragraph(style="List Bullet 2" if indent >= 2 else "List Bullet")
            add_inline(p, re.sub(r"^\s*[-*]\s+", "", line))
        elif re.match(r"^\s*\d+[.)]\s+", line):
            p = doc.add_paragraph(style="List Number")
            add_inline(p, re.sub(r"^\s*\d+[.)]\s+", "", line))
        elif re.match(r"^\s*(---+|\*\*\*+)\s*$", line):
            p = doc.add_paragraph()
            p.add_run().add_break(WD_BREAK.LINE)
        elif line.startswith(">"):
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Pt(18)
            add_inline(p, line.lstrip("> "))
        elif line.strip():
            p = doc.add_paragraph()
            add_inline(p, line.strip())
        i += 1
    doc.save(dst)


if __name__ == "__main__":
    convert(sys.argv[1], sys.argv[2])
