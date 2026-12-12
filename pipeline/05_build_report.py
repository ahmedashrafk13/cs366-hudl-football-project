"""
Project report in the IEEE VGTC journal template (content in report_content.py).

  report/latex/beyond_the_scoreline_report.tex (+ vgtc.cls, .bst, figures, .bib) -> compile on Overleaf (pdfLaTeX + BibTeX)
  deliverables/Project_Report_BeyondTheScoreline_LaTeX_Overleaf.zip              -> the same folder, zipped for upload
  deliverables/Project_Report_BeyondTheScoreline.docx                            -> same text, VGTC-style two-column Word version
"""
import importlib
import os
import re
import shutil
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

sys.path.insert(0, str(Path(__file__).parent))
# REPORT_CONTENT selects the content module (default: the project report; eda_report_content = Assignment 2)
C = importlib.import_module(os.environ.get("REPORT_CONTENT", "report_content"))
ABSTRACT, B, DSH, KEYWORDS, MN, REF_NUM, REF_ORDER, REFS, ROOT, TEAM, TITLE = (
    C.ABSTRACT, C.B, C.DSH, C.KEYWORDS, C.MN, C.REF_NUM, C.REF_ORDER, C.REFS, C.ROOT, C.TEAM, C.TITLE)
TEASER = getattr(C, "TEASER", (DSH / "Kick-off.png", "The workbook opens on a guide page that states the question, the stakeholders, how to use "
                               "the shared controls and the data sources.", "The Kick-off page of the Beyond the Scoreline Tableau workbook."))
OUT_STEM = getattr(C, "OUT_STEM", "Project_Report_BeyondTheScoreline")
TEX_STEM = getattr(C, "TEX_STEM", "beyond_the_scoreline_report")
LATEX_DIR = getattr(C, "LATEX_DIR", ROOT / "report" / "latex")
CATEGORY = getattr(C, "CATEGORY", "Application")

# ============================================================================ renderers
UNI = {"→": r"$\rightarrow$", "≥": r"$\geq$", "×": r"$\times$", "–": "--", "—": "---", "ρ": r"$\rho$",
       "±": r"$\pm$", "+/-": r"$\pm$", ">=": r"$\geq$", "’": "'", "“": "``", "”": "''"}


def tex_escape(t):
    out = ""
    i = 0
    while i < len(t):
        ch = t[i]
        if t.startswith("\\$", i):
            out += r"\$"
            i += 2
            continue
        if ch in "&%#_{}":
            out += "\\" + ch
        elif ch == "$":
            out += r"\$"
        elif ch == "~":
            out += r"\textasciitilde{}"
        elif ch == "^":
            out += r"\textasciicircum{}"
        elif ch == "\\":
            out += r"\textbackslash{}"
        else:
            out += ch
        i += 1
    for k, v in UNI.items():
        out = out.replace(k, v)
    out = re.sub(r'"([^"]+)"', r"``\1''", out)
    return out


CITE_RE = re.compile(r"\[([a-z0-9_]+(?:, *[a-z0-9_]+)*)\]")


def tex_inline(t):
    parts = re.split(r"(\*\*[^*]+\*\*|\[[a-z0-9_]+(?:, *[a-z0-9_]+)*\])", t)
    out = ""
    for part in parts:
        if part.startswith("**"):
            out += r"\textbf{" + tex_escape(part[2:-2]) + "}"
        elif CITE_RE.fullmatch(part) and all(k.strip() in REFS for k in part[1:-1].split(",")):
            out += r"~\cite{" + ",".join(k.strip() for k in part[1:-1].split(",")) + "}"
        else:
            out += tex_escape(part)
    return out


def build_latex():
    out = LATEX_DIR
    figs = out / "figures"
    figs.mkdir(parents=True, exist_ok=True)
    tpl = ROOT / "report" / "template_src" / "tvcg-journal-latex-main"
    for f in ["vgtc.cls", "abbrv-doi.bst", "abbrv-doi-hyperref.bst", "diamondrule.pdf"]:
        shutil.copy(tpl / f, out / f)
    body = []
    first = True
    for b in B:
        if b[0] == "h1":
            if first:
                first = False
                continue                     # Introduction is produced by \firstsection
            body.append(r"\section{" + tex_escape(b[1]) + "}")
        elif b[0] == "h2":
            body.append(r"\subsection{" + tex_escape(b[1]) + "}")
        elif b[0] == "p":
            body.append(tex_inline(b[1]) + "\n")
        elif b[0] == "bullets":
            body.append(r"\begin{itemize}[leftmargin=*,itemsep=1pt]" + "".join(r"\item " + tex_inline(x) for x in b[1]) + r"\end{itemize}")
        elif b[0] == "fig":
            _, path, cap, alt, wide, label = b
            shutil.copy(path, figs / path.name)
            env = "figure*" if wide else "figure"
            w = r"\linewidth" if wide else r"\columnwidth"
            lab = rf"\label{{{label}}}" if label else ""
            body.append(rf"\begin{{{env}}}[tbp]\centering\includegraphics[width={w}, alt={{{tex_escape(alt)}}}]{{{path.stem}}}"
                        rf"\caption{{{tex_inline(cap)}}}{lab}\end{{{env}}}")
        elif b[0] == "table":
            _, rows, cap, widths, label, wide = b
            env = "table*" if wide else "table"
            tw = r"\linewidth" if wide else r"\columnwidth"
            spec = "".join(rf">{{\raggedright\arraybackslash}}p{{\dimexpr{w:.3f}{tw}-2\tabcolsep\relax}}" for w in widths)   # widths sum to the full column
            lines = [r"\toprule", " & ".join(r"\textbf{" + tex_escape(c) + "}" for c in rows[0]) + r" \\", r"\midrule"]
            lines += [" & ".join(tex_inline(str(c)) for c in r) + r" \\" for r in rows[1:]]
            lines.append(r"\bottomrule")
            lab = rf"\label{{{label}}}" if label else ""
            body.append(rf"\begin{{{env}}}[tb]\caption{{{tex_inline(cap)}}}{lab}\scriptsize\centering\setlength{{\tabcolsep}}{{3pt}}"
                        rf"\begin{{tabular}}{{{spec}}}" + "\n".join(lines) + rf"\end{{tabular}}\end{{{env}}}")
    authors = ", ".join(MN[:-1]) + ", and " + MN[-1]
    tex = rf"""\documentclass[journal]{{vgtc}}
\onlineid{{0}}
\vgtccategory{{{CATEGORY}}}
\title{{{tex_escape(TITLE)}}}
\author{{{tex_escape(authors)}}}
\authorfooter{{
  \item All authors are with the School of Electrical Engineering and Computer Science (SEECS), National University of Sciences and Technology (NUST), Islamabad, Pakistan. Group: {tex_escape(TEAM['group'])}. Course: CS 366 Data Visualization, Fall 2026.
}}
\abstract{{{tex_inline(ABSTRACT)}}}
\keywords{{{tex_escape(KEYWORDS)}}}
\teaser{{
  \centering
  \includegraphics[width=\linewidth, alt={{{tex_escape(TEASER[2])}}}]{{{TEASER[0].stem}}}
  \caption{{{tex_inline(TEASER[1])}}}
  \label{{fig:teaser}}
}}
\graphicspath{{{{figures/}}}}
\usepackage{{booktabs}}
\usepackage{{array}}
\usepackage{{mathptmx}}
\usepackage{{enumitem}}
\begin{{document}}
\firstsection{{Introduction}}
\maketitle
""" + "\n".join(body) + r"""
\bibliographystyle{abbrv-doi-hyperref}
\bibliography{references}
\end{document}
"""
    shutil.copy(TEASER[0], figs / TEASER[0].name)
    (out / f"{TEX_STEM}.tex").write_text(tex, encoding="utf-8")
    bib = []
    for k, r in REFS.items():
        r = dict(r)
        if not r["author"].startswith("{"):          # BibTeX separates names with "and" only
            r["author"] = re.sub(r",\s*(?:and\s+)?", " and ", r["author"])
        r["title"] = "{" + r["title"] + "}"            # keep capitals (OpenFEMA, ONI, NWS) as written
        fields = ",\n".join(f"  {f} = {{{v}}}" for f, v in r.items() if f != "type")
        bib.append(f"@{r['type']}{{{k},\n{fields}\n}}")
    (out / "references.bib").write_text("\n\n".join(bib), encoding="utf-8")
    zp = ROOT / "deliverables" / f"{OUT_STEM}_LaTeX_Overleaf"
    shutil.make_archive(str(zp), "zip", out)
    print("latex ->", out, "| zip ->", zp.with_suffix(".zip"))


# ---------------------------------------------------------------- DOCX
def set_cols(section, num):
    cols = section._sectPr.find(qn("w:cols"))
    if cols is None:
        cols = OxmlElement("w:cols")
        section._sectPr.append(cols)
    cols.set(qn("w:num"), str(num))
    cols.set(qn("w:space"), "360")


def docx_runs(par, text, size=9, base_bold=False, italic=False):
    parts = re.split(r"(\*\*[^*]+\*\*|\[[a-z0-9_]+(?:, *[a-z0-9_]+)*\])", text)
    for part in parts:
        if not part:
            continue
        bold = base_bold
        if part.startswith("**"):
            part, bold = part[2:-2], True
        elif CITE_RE.fullmatch(part) and all(k.strip() in REFS for k in part[1:-1].split(",")):
            part = "[" + ", ".join(str(REF_NUM[k.strip()]) for k in part[1:-1].split(",")) + "]"
        part = part.replace("\\$", "$")
        r = par.add_run(part)
        r.bold = bold
        r.italic = italic
        r.font.size = Pt(size)
        r.font.name = "Times New Roman"


def build_docx():
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(9)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    sec.left_margin = sec.right_margin = Inches(0.75)
    sec.top_margin, sec.bottom_margin = Inches(0.75), Inches(0.75)

    def para(text="", size=9, bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, after=4, italic=False, color=None):
        pp = doc.add_paragraph()
        pp.alignment = align
        pp.paragraph_format.space_after = Pt(after)
        pp.paragraph_format.space_before = Pt(0)
        if text:
            docx_runs(pp, text, size, bold, italic)
            if color:
                for r in pp.runs:
                    r.font.color.rgb = color
        return pp

    para(TITLE,
         size=20, align=WD_ALIGN_PARAGRAPH.LEFT, after=10)
    para(", ".join(MN[:-1]) + ", and " + MN[-1], size=11, align=WD_ALIGN_PARAGRAPH.LEFT, after=12)
    pa = para("", after=6)
    docx_runs(pa, "**Abstract**—" + ABSTRACT, 9)
    pk = para("", after=10)
    docx_runs(pk, "**Index Terms**—" + KEYWORDS + ".", 9, italic=False)
    doc.add_picture(str(TEASER[0]), width=Inches(7.0))
    doc.inline_shapes[-1]._inline.docPr.set("descr", TEASER[2])
    para("Fig. 1. " + TEASER[1], size=8, after=8)
    para("All authors are with the School of Electrical Engineering and Computer Science (SEECS), National University of Sciences and Technology (NUST), "
         f"Islamabad, Pakistan. Group: {TEAM['group']}. Course: CS 366 Data Visualization, Fall 2026.", size=7.5, after=4, italic=True)
    body = doc.add_section(WD_SECTION.CONTINUOUS)
    set_cols(body, 2)
    sec_no, sub_no, fig_no, tab_no = 0, 0, 1, 0
    for b in B:
        if b[0] == "h1":
            sec_no += 1
            sub_no = 0
            h = para("", align=WD_ALIGN_PARAGRAPH.LEFT, after=3)
            h.paragraph_format.space_before = Pt(8)
            docx_runs(h, f"{sec_no}  {b[1].upper()}", 10, True)
        elif b[0] == "h2":
            sub_no += 1
            h = para("", align=WD_ALIGN_PARAGRAPH.LEFT, after=2)
            h.paragraph_format.space_before = Pt(5)
            docx_runs(h, f"{sec_no}.{sub_no}  {b[1]}", 9, True, italic=True)
        elif b[0] == "p":
            para(b[1])
        elif b[0] == "bullets":
            for x in b[1]:
                pp = para("", after=2)
                pp.paragraph_format.left_indent = Inches(0.15)
                pp.paragraph_format.first_line_indent = Inches(-0.12)
                docx_runs(pp, "• " + x, 9)
        elif b[0] == "fig":
            _, path, cap, alt, wide, label = b
            fig_no += 1
            doc.add_picture(str(path), width=Inches(3.3))
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            pic = doc.inline_shapes[-1]
            pic._inline.docPr.set("descr", alt)
            para(f"Fig. {fig_no}. " + cap, size=8, after=6)
        elif b[0] == "table":
            _, rows, cap, widths, label, wide = b
            tab_no += 1
            cp = para("", align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
            docx_runs(cp, f"TABLE {tab_no}\n" + cap, 8)
            t = doc.add_table(rows=len(rows), cols=len(rows[0]))
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            t.style = "Table Grid"
            for i, r in enumerate(rows):
                for j, c in enumerate(r):
                    cell = t.cell(i, j)
                    cell.width = Inches(3.3 * widths[j])
                    cell.paragraphs[0].paragraph_format.space_after = Pt(0)
                    docx_runs(cell.paragraphs[0], str(c), 7.5, i == 0)
            para("", after=4)
    h = para("", align=WD_ALIGN_PARAGRAPH.LEFT, after=3)
    h.paragraph_format.space_before = Pt(8)
    docx_runs(h, "REFERENCES", 10, True)
    for k in REF_ORDER:
        r = REFS[k]
        a = r["author"].strip("{}")
        parts = [a + ".", r["title"] + "."]
        if r["type"] == "article":
            parts.append(f"{r['journal']}, {r['volume']}({r['number']}):{r['pages'].replace('--', '-')}, {r['year']}.")
        elif r["type"] == "book":
            parts.append(f"{r['publisher']}, {r.get('edition', '') + ' ed., ' if r.get('edition') else ''}{r['year']}.")
        else:
            parts.append(f"{r['year']}. {r.get('url', '')}" + (f" ({r['note']})." if r.get("note") else ""))
        if r.get("doi"):
            parts.append(f"doi: {r['doi']}")
        pp = para("", size=8, after=2)
        pp.paragraph_format.left_indent = Inches(0.25)
        pp.paragraph_format.first_line_indent = Inches(-0.25)
        docx_runs(pp, f"[{REF_NUM[k]}] " + " ".join(parts), 8)
    out = ROOT / "deliverables" / f"{OUT_STEM}.docx"
    doc.save(out)
    print("docx ->", out)


if __name__ == "__main__":
    build_latex()
    build_docx()
