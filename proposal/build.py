"""Build the thesis proposal (chapters 1-2) as .docx from proposal/src/*.md.

Citations are written as [@key] or [@a; @b] and numbered in order of first
appearance, like the NTU template thesis. Bibliography metadata comes from
src/refs_meta.json (Crossref / arXiv lookups) and src/refs_extra.json.
Usage: python proposal/build.py <out.docx> [eastasia_font]
"""
import json
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

HERE = Path(__file__).parent
SRC = HERE / "src"
OUT = Path(sys.argv[1])
EA_FONT = sys.argv[2] if len(sys.argv) > 2 else "標楷體"
LATIN = "Times New Roman"

TITLE_ZH = "TRACE：依審計流程跨文件查證之 10-K 財務報表舞弊偵測代理人"
TITLE_ZH_LINES = ["TRACE：依審計流程跨文件查證之", "10-K 財務報表舞弊偵測代理人"]
TITLE_EN = "TRACE: Tracing Red flags Across Corporate filings for Evidence-based fraud detection"

# ---------------------------------------------------------------- references
VENUE = {
    "edinet": "In International Conference on Learning Representations (ICLR), 2026. arXiv:2506.08762",
    "waffo": "In FinLLM Workshop at IJCAI 2026, 2026. arXiv:2607.19259",
    "zavitsanos": "In Proceedings of the Second ACM International Conference on AI in Finance (ICAIF), 2021. arXiv:2305.17457",
    "react": "In International Conference on Learning Representations (ICLR), 2023. arXiv:2210.03629",
    "rag": "In Advances in Neural Information Processing Systems (NeurIPS), volume 33, 2020. arXiv:2005.11401",
    "pal": "In Proceedings of the 40th International Conference on Machine Learning (ICML), 2023. arXiv:2211.10435",
    "carlini2023": "In International Conference on Learning Representations (ICLR), 2023. arXiv:2202.07646",
    "huang2023": "In International Conference on Learning Representations (ICLR), 2024. arXiv:2310.01798",
    "du2023": "In Proceedings of the 41st International Conference on Machine Learning (ICML), 2024. arXiv:2305.14325",
    "auditagent": "arXiv preprint arXiv:2510.00156, 2025",
    "xiong2024": "In Proceedings of the Twelfth International Conference on Learning Representations (ICLR), 2024. arXiv:2306.13063",
}
YEAR_FIX = {"bertomeu2021": 2021, "purda2015": 2015, "huang2014": 2014, "dyck2024": 2024}
KEY_ALIAS = {"glasserman2023": "glasserman", "umar_arxiv": "umararx"}


def fix_name(s):
    s = s or ""
    if s.isupper() or s.islower():
        s = " ".join(w.capitalize() if not re.match(r"^[A-Z]\.$", w) else w for w in s.lower().split())
        s = re.sub(r"\b([a-z])\.", lambda m: m.group(1).upper() + ".", s)
    return s


def join_authors(names):
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return names[0] + " and " + names[1]
    if len(names) > 10:
        return ", ".join(names[:10]) + ", et al"
    return ", ".join(names[:-1]) + ", and " + names[-1]


def format_ref(key, meta, extra):
    if key in extra:
        return extra[key]
    m = meta[KEY_ALIAS.get(key, key)]
    def end(t):  # no extra period after a title that ends in ? or !
        return t if t[-1] in "?!" else t + "."

    if m["type"] == "doi":
        names = [fix_name(f"{g} {f}".strip()) for f, g in m["authors"]]
        title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", m["title"])).strip().rstrip("*")
        title = title.replace("Using topic to", "Using topic to")
        cont = m["container"].replace("&amp;", "&")
        year = YEAR_FIX.get(key, m["year"])
        if cont.startswith("Proceedings"):
            body = f"In {cont}, pages {m['page'].replace('-', '–')}, {year}" if m.get("page") else f"In {cont}, {year}"
        elif cont:
            vol = m.get("volume") or ""
            iss = f"({m['issue']})" if m.get("issue") else ""
            pg = f":{m['page'].replace('-', '–')}" if m.get("page") else ""
            body = f"{cont}, {vol}{iss}{pg}, {year}"
        else:
            body = f"SSRN Working Paper, {year}"
        return f"{join_authors(names)}. {end(title)} {body}. doi:{m['id']}."
    names = m["authors"]
    title = m["title"].strip()
    venue = VENUE.get(key, f"arXiv preprint arXiv:{m['id']}, {m['year']}")
    return f"{join_authors(names)}. {end(title)} {venue}."


# ---------------------------------------------------------------- docx helpers
def set_run_font(run, size=None, bold=None, ea=EA_FONT):
    run.font.name = LATIN
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    for a in ("w:ascii", "w:hAnsi", "w:cs"):
        rfonts.set(qn(a), LATIN)
    rfonts.set(qn("w:eastAsia"), ea)
    if size:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold


def para(doc, text="", size=12, bold=False, align=None, indent=True, spacing=1.46, before=0, after=0, style=None):
    p = doc.add_paragraph(style=style)
    pf = p.paragraph_format
    pf.line_spacing = spacing
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    if indent:
        pf.first_line_indent = Pt(size * 2)
    if align is not None:
        p.alignment = align
    elif indent:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if text:
        add_text(p, text, size, bold)
    return p


def add_text(p, text, size=12, bold=False):
    # **bold** spans
    for i, part in enumerate(re.split(r"\*\*(.+?)\*\*", text)):
        if not part:
            continue
        # A zero-width space lets LibreOffice break between CJK punctuation and Latin text.
        part = re.sub(r"(?<=[，。；：、）」])(?=[A-Za-z0-9\[（「])|(?<=[A-Za-z0-9%\]])(?=[（「])", "\u200b", part)
        r = p.add_run(part)
        set_run_font(r, size, bold or (i % 2 == 1))


def list_entry(doc, cap):
    """One line of 圖次 / 表次: short caption, dot leader, page number (from a prior pass)."""
    import json as _j, os as _o
    pages = _j.load(open("/tmp/cap_pages.json")) if _o.path.exists("/tmp/cap_pages.json") else {}
    label = cap.split("：")[0]
    short = cap.split("。")[0]
    p = para(doc, short, 12, False, None, False)
    from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER
    p.paragraph_format.tab_stops.add_tab_stop(Cm(15), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    r = p.add_run("\t" + str(pages.get(label, "")))
    set_run_font(r, 12)
    return p


def add_field(p, instr, size=12):
    r = p.add_run()
    set_run_font(r, size)
    for tag, attr in (("w:fldChar", "begin"), ("w:instrText", None), ("w:fldChar", "separate")):
        el = OxmlElement(tag)
        if attr:
            el.set(qn("w:fldCharType"), attr)
        else:
            el.set(qn("xml:space"), "preserve")
            el.text = instr
        r._element.append(el)
    r2 = p.add_run("（請在 Word 中按 F9 更新目次）" if instr.startswith("TOC") else "1")
    set_run_font(r2, size)
    r3 = p.add_run()
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    r3._element.append(end)


def page_number_format(section, fmt, start=None):
    sectpr = section._sectPr
    pg = sectpr.find(qn("w:pgNumType"))
    if pg is None:
        pg = OxmlElement("w:pgNumType")
        sectpr.append(pg)
    pg.set(qn("w:fmt"), fmt)
    if start is not None:
        pg.set(qn("w:start"), str(start))


def footer_page_number(section):
    section.footer.is_linked_to_previous = False
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_field(p, "PAGE", 11)


def set_cell_border(table):
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), "000000")
        borders.append(el)
    tblPr.append(borders)


def heading(doc, text, level):
    style = {1: "Heading 1", 2: "Heading 2", 3: "Heading 3"}[level]
    p = doc.add_paragraph(style=style)
    size = {1: 18, 2: 14, 3: 12}[level]
    pf = p.paragraph_format
    pf.line_spacing = 1.5
    pf.space_before = Pt({1: 0, 2: 12, 3: 6}[level])
    pf.space_after = Pt({1: 18, 2: 6, 3: 3}[level])
    pf.first_line_indent = Pt(0)
    if level == 1:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        text = text.replace(" ", "　", 1)
    r = p.add_run(text)
    set_run_font(r, size, True)
    r.font.color.rgb = None
    return p


def style_headings(doc):
    for name, size in (("Heading 1", 18), ("Heading 2", 14), ("Heading 3", 12)):
        st = doc.styles[name]
        st.font.name = LATIN
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = None
        rpr = st.element.get_or_add_rPr()
        rf = rpr.find(qn("w:rFonts"))
        if rf is None:
            rf = OxmlElement("w:rFonts")
            rpr.insert(0, rf)
        for a in ("w:ascii", "w:hAnsi", "w:cs"):
            rf.set(qn(a), LATIN)
        rf.set(qn("w:eastAsia"), EA_FONT)
        for t in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if rf.get(qn(t)) is not None:
                del rf.attrib[qn(t)]
    normal = doc.styles["Normal"]
    normal.font.name = LATIN
    normal.font.size = Pt(12)
    rpr = normal.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    rf.set(qn("w:eastAsia"), EA_FONT)


# ---------------------------------------------------------------- citations
# refs_order.json holds the numbering steady while the citation check is still
# changing sentences; delete it to renumber by first appearance.
HELD = SRC / "refs_order.json"
order = json.loads(HELD.read_text()) if HELD.exists() else []
used = set()


def cite(text):
    def rep(m):
        keys = [k.strip().lstrip("@") for k in m.group(1).split(";")]
        nums = []
        for k in keys:
            if k not in order:
                order.append(k)
            used.add(k)
            nums.append(order.index(k) + 1)
        nums.sort()
        # compress runs like 3,4,5 -> 3-5 (template style)
        out, i = [], 0
        while i < len(nums):
            j = i
            while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
                j += 1
            out.append(f"{nums[i]}–{nums[j]}" if j - i >= 2 else ", ".join(str(n) for n in nums[i:j + 1]))
            i = j + 1
        return "[" + ", ".join(out) + "]"

    return re.sub(r"\[(@[^\]]+)\]", rep, text)


# ---------------------------------------------------------------- body
def render_md(doc, md, tables):
    lines = md.split("\n")
    i = 0
    first = True
    while i < len(lines):
        ln = lines[i].rstrip()
        if not ln:
            i += 1
            continue
        if ln.startswith("# "):
            if not first:
                doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
            heading(doc, ln[2:], 1)
            first = False
        elif ln.startswith("## "):
            heading(doc, ln[3:], 2)
        elif ln.startswith("### "):
            heading(doc, ln[4:], 3)
        elif ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                if not re.match(r"^\|[-| :]+\|$", lines[i].strip()):
                    rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            caption = None
            while i < len(lines) and not lines[i].strip():
                i += 1
            if i < len(lines) and lines[i].startswith(": "):
                caption = lines[i][2:].strip()
                i += 1
            t = doc.add_table(rows=len(rows), cols=len(rows[0]))
            t.alignment = WD_TABLE_ALIGNMENT.CENTER
            t.autofit = False
            set_cell_border(t)
            trpr = t.rows[0]._tr.get_or_add_trPr()
            hdr = OxmlElement("w:tblHeader"); hdr.set(qn("w:val"), "true"); trpr.append(hdr)
            for row_ in t.rows:
                cs = OxmlElement("w:cantSplit"); row_._tr.get_or_add_trPr().append(cs)
            # column widths proportional to the longest text in each column
            total = Cm(15.0)
            lens = [max(len(r[c]) for r in rows) for c in range(len(rows[0]))]
            lens = [min(max(l, 9), 36) for l in lens]
            widths = [int(total * l / sum(lens)) for l in lens]
            for c, w in enumerate(widths):
                t.columns[c].width = w
                for r in range(len(rows)):
                    t.cell(r, c).width = w
            for r, row in enumerate(rows):
                for c, val in enumerate(row):
                    cell = t.cell(r, c)
                    cell.text = ""
                    p = cell.paragraphs[0]
                    p.paragraph_format.line_spacing = 1.15
                    add_text(p, cite(val), 10.5, bold=(r == 0))
            if len(t.rows) <= 12:  # keep a short table (and its caption) on one page
                for row_ in t.rows:
                    for cell_ in row_.cells:
                        for p_ in cell_.paragraphs:
                            p_.paragraph_format.keep_with_next = True
            if caption:
                cp = para(doc, caption, size=11, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, before=4, after=10)
                tables.append(caption)
            continue
        elif ln.startswith("!["):
            m = re.match(r"!\[(.+?)\]\((.+?)\)", ln)
            pp = doc.add_paragraph()
            pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pp.paragraph_format.space_before = Pt(6)
            pp.add_run().add_picture(str(SRC / m.group(2)), width=Cm(15))
            para(doc, m.group(1), size=11, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, after=10)
        elif ln.startswith("- "):
            p = para(doc, "", indent=False)
            p.paragraph_format.left_indent = Pt(24)
            p.paragraph_format.first_line_indent = Pt(-12)
            add_text(p, "• " + cite(ln[2:]))
        elif ln.startswith("+ "):  # numbered research question, kept with its explanation
            p = para(doc, "", before=3)
            p.paragraph_format.left_indent = Pt(24)
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.keep_with_next = True
            p.paragraph_format.keep_together = True
            add_text(p, cite(ln[2:]))
        elif ln.startswith("> "):
            p = para(doc, "", after=3)
            p.paragraph_format.left_indent = Pt(24)
            p.paragraph_format.first_line_indent = Pt(0)
            p.paragraph_format.keep_together = True
            add_text(p, cite(ln[2:]))
        else:
            para(doc, cite(ln))
        i += 1


def main():
    meta = json.load(open(SRC / "refs_meta.json"))
    extra = json.load(open(SRC / "refs_extra.json"))
    doc = Document()
    style_headings(doc)
    sec = doc.sections[0]
    for s in (sec,):
        s.page_height, s.page_width = Cm(29.7), Cm(21.0)
        s.top_margin = s.bottom_margin = Cm(2.5)
        s.left_margin = s.right_margin = Cm(3.0)

    # cover
    C = WD_ALIGN_PARAGRAPH.CENTER
    para(doc, "國立臺灣大學管理學院資訊管理學研究所", 18, True, C, False, before=36)
    para(doc, "碩士論文計畫書", 18, True, C, False)
    for t in ("Department of Information Management", "College of Management", "National Taiwan University", "Master’s Thesis Proposal"):
        para(doc, t, 14, False, C, False, spacing=1.15)
    para(doc, "", indent=False, after=30)
    for _t in TITLE_ZH_LINES:
        para(doc, _t, 18, True, C, False)
    para(doc, TITLE_EN, 15, True, C, False, spacing=1.2, after=40)
    para(doc, "研究生：曹斯涵", 15, False, C, False)
    para(doc, "Szu-Han Tsao", 14, False, C, False, after=30)
    para(doc, "指導教授：莊裕澤 博士", 15, False, C, False)
    para(doc, "Advisor: Yuh-Jzer Joung, Ph.D.", 14, False, C, False, after=40)
    para(doc, "中華民國 115 年 12 月", 15, False, C, False)
    para(doc, "December 2026", 14, False, C, False)

    # front matter
    fm = doc.add_section(WD_SECTION.NEW_PAGE)
    page_number_format(fm, "lowerRoman", 1)
    footer_page_number(fm)
    heading(doc, "摘要", 1)
    for t in (SRC / "abstract_zh.md").read_text(encoding="utf-8").split("\n\n"):
        para(doc, t.strip())
    p = para(doc, "目次", 18, True, C, False, after=12)
    p.paragraph_format.page_break_before = True
    toc = doc.add_paragraph()
    add_field(toc, 'TOC \\o "1-3" \\h \\z \\u')
    body_tables = []

    ch_md = [(SRC / f).read_text(encoding="utf-8") for f in ("ch1.md", "ch2.md", "ch3.md", "ch4.md")]
    # pre-scan for table captions to list them in 表次
    caps = [m for md in ch_md for m in re.findall(r"^: (.+)$", md, re.M)]
    figs = [m for md in ch_md for m in re.findall(r"^!\[(.+?)\]", md, re.M)]
    if figs:
        doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        para(doc, "圖次", 18, True, C, False, after=12)
        for c in figs:
            list_entry(doc, c)
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    para(doc, "表次", 18, True, C, False, after=12)
    for c in caps:
        list_entry(doc, c)

    body = doc.add_section(WD_SECTION.NEW_PAGE)
    page_number_format(body, "decimal", 1)
    footer_page_number(body)
    for k, md in enumerate(ch_md):
        n = len(doc.paragraphs)
        render_md(doc, md, body_tables)
        if k:  # on the heading itself, so a full last page never leaves a blank page
            doc.paragraphs[n].paragraph_format.page_break_before = True

    h = heading(doc, "參考文獻", 1)
    doc.paragraphs[-1].paragraph_format.page_break_before = True
    if set(order) - used:
        raise SystemExit(f"references no longer cited: {sorted(set(order) - used)}")
    missing = [k for k in order if k not in extra and KEY_ALIAS.get(k, k) not in meta]
    if missing:
        raise SystemExit(f"missing references: {missing}")
    for n, k in enumerate(order, 1):
        p = para(doc, "", 12, indent=False, spacing=1.15, after=8)
        p.paragraph_format.left_indent = Pt(30)
        p.paragraph_format.first_line_indent = Pt(-30)
        add_text(p, f"[{n}] {format_ref(k, meta, extra)}")
    doc.save(OUT)
    print(f"saved {OUT}: {len(order)} references")


main()
