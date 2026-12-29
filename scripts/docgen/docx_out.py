"""Word 로 쓰기 (python-docx). 표지, 문서 정보, 개정 이력, 차례, 본문, 쪽 번호. 본문 글자는 10pt 이상."""
from __future__ import annotations

import hashlib
import re
import zipfile
from datetime import datetime
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

from scripts.docgen.blocks import MISSING, SYSTEM, Doc

FONT = "맑은 고딕"
NAVY, GRAY, ORANGE = RGBColor(0x1F, 0x4E, 0x79), RGBColor(0x5A, 0x68, 0x72), RGBColor(0xC2, 0x41, 0x0C)

VERDICT = {"통과": RGBColor(0x1B, 0x7F, 0x3B), "실패": RGBColor(0xB0, 0x00, 0x20)}


def _font(obj, size=None, bold=None, color=None):
    f = obj.font
    f.name = FONT
    rpr = obj._element.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.insert(0, fonts)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        fonts.set(qn(a), FONT)
    if size:
        f.size = Pt(size)
    if bold is not None:
        f.bold = bold
    if color is not None:
        f.color.rgb = color


def _field(par, code: str, shown: str = "1", size=10):
    for kind, text in (("begin", None), (None, code), ("separate", None), ("text", shown), ("end", None)):
        r = par.add_run()
        _font(r, size, color=GRAY)
        if kind in ("begin", "separate", "end"):
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), kind)
            r._r.append(e)
        elif kind is None:
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = text
            r._r.append(e)
        else:
            r.text = text


def _shade(cell, hex_color: str):
    e = OxmlElement("w:shd")
    for k, v in (("val", "clear"), ("color", "auto"), ("fill", hex_color)):
        e.set(qn("w:" + k), v)
    cell._tc.get_or_add_tcPr().append(e)


def _borders(table, color="B8C2CC"):
    pr = table._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + side)
        for k, v in (("val", "single"), ("sz", "4"), ("space", "0"), ("color", color)):
            e.set(qn("w:" + k), v)
        b.append(e)
    pr.append(b)
    m = OxmlElement("w:tblCellMar")
    for side, w in (("top", 50), ("left", 90), ("bottom", 50), ("right", 90)):
        e = OxmlElement("w:" + side)
        e.set(qn("w:w"), str(w))
        e.set(qn("w:type"), "dxa")
        m.append(e)
    pr.append(m)
    lay = OxmlElement("w:tblLayout")
    lay.set(qn("w:type"), "fixed")
    pr.append(lay)


def _row_flag(row, name: str):
    row._tr.get_or_add_trPr().append(OxmlElement("w:" + name))


class Writer:
    def __init__(self, doc: Doc):
        self.src, self.d = doc, Document()
        s = self.d.sections[0]
        s.page_width, s.page_height = Cm(21), Cm(29.7)
        if doc.landscape:
            s.orientation = WD_ORIENT.LANDSCAPE
            s.page_width, s.page_height = Cm(29.7), Cm(21)
        s.left_margin = s.right_margin = Cm(2)
        s.top_margin, s.bottom_margin = Cm(2.2), Cm(1.9)
        s.header_distance = s.footer_distance = Cm(1)
        self.width = (s.page_width - s.left_margin - s.right_margin) / 360000      # cm
        self.height = (s.page_height - s.top_margin - s.bottom_margin) / 360000
        self._styles()
        self.marks: list[tuple[int, str, str]] = []

    def _styles(self):
        st = self.d.styles
        _font(st["Normal"], 10)
        st["Normal"].paragraph_format.space_after = Pt(5)
        st["Normal"].paragraph_format.line_spacing = Pt(16)            # 글꼴이 달라도 쪽이 덜 밀리게 고정 값
        for name, size, before, after in (("Heading 1", 16, 0, 9), ("Heading 2", 13, 15, 5), ("Heading 3", 11, 11, 4)):
            h = st[name]
            _font(h, size, True, NAVY if name != "Heading 3" else RGBColor(0x22, 0x22, 0x22))
            h.paragraph_format.space_before, h.paragraph_format.space_after = Pt(before), Pt(after)
            h.paragraph_format.keep_with_next = True
            h.paragraph_format.line_spacing = Pt(size * 1.45)

    # ── 글 ──
    def para(self, text, size=10, bold=False, color=None, align=None, after=None, style=None, keep=False, container=None):
        p = (container or self.d).add_paragraph(style=style)
        p.paragraph_format.line_spacing = Pt(size * 1.6 if size < 14 else size * 1.4)
        self.runs(p, text, size, bold, color)
        if align:
            p.alignment = align
        if after is not None:
            p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.keep_with_next = keep
        return p

    def runs(self, p, text, size=10, bold=False, color=None):
        for i, line in enumerate(str(text).split("\n")):
            if i:
                p.add_run().add_break(WD_BREAK.LINE)
            for part in re.split(f"({MISSING})", line):
                if part:
                    r = p.add_run(part)
                    miss = part == MISSING
                    _font(r, size, bold or miss, ORANGE if miss else color)

    def cell(self, c, text, bold=False, color=None, center=False, fill=None):
        p = c.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = Pt(14.5)
        self.runs(p, text, 10, bold, color)
        if center:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if fill:
            _shade(c, fill)

    def grid(self, rows: int, widths: list[float]):
        t = self.d.add_table(rows=rows, cols=len(widths))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        _borders(t)
        total = sum(widths)
        for i, w in enumerate(widths):
            cm = Cm(self.width * w / total)
            t.columns[i].width = cm
            for c in t.columns[i].cells:
                c.width = cm
        return t

    def caption(self, text, above=True):
        p = self.para(text, 10, True, GRAY, after=3 if above else 9, keep=above,
                      align=None if above else WD_ALIGN_PARAGRAPH.CENTER)
        p.paragraph_format.space_before = Pt(7 if above else 3)

    def gap(self, pt=6):
        p = self.d.add_paragraph()
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = Pt(pt)

    # ── 블록 ──
    def table(self, b):
        if b.text:
            self.caption(b.text)
        t = self.grid(1 + len(b.rows), b.widths)
        for c, h in zip(t.rows[0].cells, b.head):
            self.cell(c, h, True, RGBColor(255, 255, 255), True, "1F4E79")
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        _row_flag(t.rows[0], "tblHeader")
        _row_flag(t.rows[0], "cantSplit")
        for i, r in enumerate(b.rows, 1):
            cells = t.rows[i].cells
            if max(len(x) for x in r) < 900:
                _row_flag(t.rows[i], "cantSplit")
            for j, (c, v) in enumerate(zip(cells, r)):
                good = VERDICT.get(v.split(" (")[0])
                self.cell(c, v, bool(good), good, j in b.center, "F6F8FA" if i % 2 == 0 else None)
        if len(b.rows) <= 8 and sum(len(x) for r in b.rows for x in r) < 700:      # 작은 표는 두 쪽으로 나누지 않는다
            for row in t.rows[:-1]:
                for c in row.cells:
                    c.paragraphs[0].paragraph_format.keep_with_next = True
        self.gap()

    def kv(self, b):
        cols = int(b.width)
        pairs = b.rows + [["", ""]] * (-len(b.rows) % cols)
        t = self.grid(len(pairs) // cols, [1.1, 4.4] if cols == 1 else [1, 2.4, 1, 2.4])
        for i, (k, v) in enumerate(pairs):
            row, off = t.rows[i // cols], 2 * (i % cols)
            if off == 0 and len(v) < 700:
                _row_flag(row, "cantSplit")
            self.cell(row.cells[off], k, True, NAVY, fill="EAF1F8")
            good = VERDICT.get(v.split(" (")[0])
            self.cell(row.cells[off + 1], v, bool(good), good)
        if sum(len(v) for _, v in pairs) < 900:
            for row in t.rows[:-1]:
                for c in row.cells:
                    c.paragraphs[0].paragraph_format.keep_with_next = True
        self.gap()

    def figure(self, b):
        with Image.open(b.path) as im:
            ratio = im.height / im.width
        w = self.width * b.width
        w = min(w, self.height * 0.74 / ratio)
        p = self.d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.0                      # 그림 줄은 고정 값이면 잘린다
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_after = Pt(2)
        r = p.add_run()
        pic = r.add_picture(str(b.path), width=Cm(w))
        pic._inline.docPr.set("descr", b.text)
        self.caption(b.text, above=False)

    def figures(self, b):
        """그림 둘을 나란히 (테두리 없는 표)."""
        t = self.d.add_table(rows=2, cols=2)
        t.alignment, t.autofit = WD_TABLE_ALIGNMENT.CENTER, False
        for row in t.rows:
            _row_flag(row, "cantSplit")
        for j, (path, cap) in enumerate(b.items):
            with Image.open(path) as im:
                ratio = im.height / im.width
            w = min(self.width / 2 - 0.5, self.height * 0.74 / ratio)
            top, low = t.rows[0].cells[j].paragraphs[0], t.rows[1].cells[j].paragraphs[0]
            top.paragraph_format.line_spacing = 1.0
            top.paragraph_format.keep_with_next = True
            top.paragraph_format.space_after = Pt(2)
            pic = top.add_run().add_picture(str(path), width=Cm(w))
            pic._inline.docPr.set("descr", cap)
            self.runs(low, cap, 10, True, GRAY)
            for p in (top, low):
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self.gap()

    def heading(self, b):
        level = int(b.kind[1])
        p = self.d.add_heading(level=level)
        r = p.add_run(b.text)
        _font(r)
        if level == 1:
            p.paragraph_format.page_break_before = True
        name = f"_s{len(self.marks)}"
        s, e = OxmlElement("w:bookmarkStart"), OxmlElement("w:bookmarkEnd")
        for x in (s, e):
            x.set(qn("w:id"), str(1000 + len(self.marks)))
        s.set(qn("w:name"), name)
        p._p.insert(1 if p._p.pPr is not None else 0, s)
        p._p.append(e)
        self.marks.append((level, b.text, name))

    # ── 앞부분 ──
    def cover(self):
        s = self.src
        for _ in range(3 if s.landscape else 7):
            self.para("", after=8)
        self.para(SYSTEM, 16, False, GRAY, WD_ALIGN_PARAGRAPH.CENTER, 6)
        self.para(s.name, 32, True, NAVY, WD_ALIGN_PARAGRAPH.CENTER, 12)
        self.para(s.about, 11, False, GRAY, WD_ALIGN_PARAGRAPH.CENTER, 40)
        t = self.grid(4, [1.2, 3, 1.2, 3])
        t_w = 0.72
        for col, w in zip(t.columns, [1.2, 3, 1.2, 3]):
            for c in col.cells:
                c.width = Cm(self.width * t_w * w / 8.4)
        info = [("문서 번호", s.code), ("기준일", s.date), ("상태", "시안 (검토 전)"), ("명세 기준", s.version),
                ("작성", ""), ("검토", ""), ("승인", ""), ("승인일", "")]
        for i, (k, v) in enumerate(info):
            c = t.rows[i // 2].cells
            self.cell(c[2 * (i % 2)], k, True, NAVY, True, "EAF1F8")
            self.cell(c[2 * (i % 2) + 1], v)
        self.para("", after=4)
        self.para("교육용 자료입니다. 실제 사업의 산출물이 아닙니다.", 10, False, GRAY, WD_ALIGN_PARAGRAPH.CENTER)

    def front(self, toc: list[tuple[int, str, str]]):
        s = self.src
        p = self.para("문서 정보", 14, True, NAVY, after=6)
        p.paragraph_format.page_break_before = True
        t = self.grid(2, [1.1, 4.4])
        self.cell(t.rows[0].cells[0], "만든 방법", True, NAVY, fill="EAF1F8")
        self.cell(t.rows[0].cells[1], "python scripts/gen_docs.py 로 명세에서 자동으로 만들었습니다. 이 파일을 직접 수정하지 않습니다. "
                                      "틀린 곳은 명세를 수정하고 다시 만듭니다.")
        self.cell(t.rows[1].cells[0], "읽은 명세", True, NAVY, fill="EAF1F8")
        self.cell(t.rows[1].cells[1], "\n".join(s.sources))
        self.gap(10)
        self.para("명세 개정 이력", 14, True, NAVY, after=6)
        rows = s.history
        t = self.grid(1 + len(rows), [1.2, 1.6, 6])
        for c, h in zip(t.rows[0].cells, ("날짜", "명세", "바뀐 내용")):
            self.cell(c, h, True, RGBColor(255, 255, 255), True, "1F4E79")
        for i, r in enumerate(rows, 1):
            for c, v in zip(t.rows[i].cells, r):
                self.cell(c, v)
        p = self.para("차례", 14, True, NAVY, after=6)
        p.paragraph_format.page_break_before = True
        self.para("쪽 번호가 비어 있거나 맞지 않으면 Ctrl+A 를 누르고 F9 를 누릅니다.", 10, False, GRAY, after=6)
        for level, text, mark in toc:
            p = self.d.add_paragraph()
            p.paragraph_format.left_indent = Cm(0.7 * (level - 1))
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.space_before = Pt(3 if level == 1 else 0)
            p.paragraph_format.line_spacing = Pt(14)
            p.paragraph_format.tab_stops.add_tab_stop(Cm(self.width), 2, 1)      # 오른쪽 맞춤, 점선
            link = OxmlElement("w:hyperlink")
            link.set(qn("w:anchor"), mark)
            r = p.add_run(text)
            _font(r, 11 if level == 1 else 10, level == 1)
            p._p.append(link)
            link.append(r._r)
            t = p.add_run("\t")
            _font(t, 10)
            _field(p, f" PAGEREF {mark} \\h ", self.pages.get(mark, ""))

    def running(self):
        sec = self.d.sections[0]
        sec.different_first_page_header_footer = True
        h = sec.header.paragraphs[0]
        self.runs(h, f"{SYSTEM}  |  {self.src.name}", 9, False, GRAY)
        f = sec.footer.paragraphs[0]
        f.alignment = WD_ALIGN_PARAGRAPH.CENTER
        self.runs(f, f"{self.src.code}  |  ", 9, False, GRAY)
        _field(f, " PAGE ", "2", 9)
        self.runs(f, " / ", 9, False, GRAY)
        _field(f, " NUMPAGES ", "2", 9)

    def write(self, path: Path, digest: str, pages: dict[str, str]):
        self.pages = pages
        toc = [(int(b.kind[1]), b.text, f"_s{i}") for i, b in
               enumerate(b for b in self.src.blocks if b.kind in ("h1", "h2", "h3")) if b.kind != "h3"]
        self.cover()
        self.front(toc)
        for b in self.src.blocks:
            if b.kind in ("h1", "h2", "h3"):
                self.heading(b)
            elif b.kind == "p":
                self.para(b.text)
            elif b.kind == "note":
                t = self.grid(1, [1])
                self.cell(t.rows[0].cells[0], b.text, fill="FFF7E6")
                self.gap()
            elif b.kind in ("bullets", "steps"):
                for i, x in enumerate(b.items, 1):
                    p = self.para((f"{i}. " if b.kind == "steps" else "•  ") + x, after=3)
                    p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Cm(0.6), Cm(-0.6)
            else:
                getattr(self, b.kind)(b)
        self.running()
        cp = self.d.core_properties
        cp.title, cp.author, cp.subject, cp.comments = f"{SYSTEM} {self.src.name}", "gen_docs.py", self.src.code, f"내용 지문 {digest}"
        cp.last_modified_by, cp.revision = "gen_docs.py", 1
        cp.created = cp.modified = datetime.fromisoformat(self.src.date + "T00:00:00")
        path.parent.mkdir(parents=True, exist_ok=True)
        self.d.save(path)
        _steady_zip(path)


def _steady_zip(path: Path):
    """압축 시각을 고정한다. 내용이 같으면 파일도 같다 (git 에 쓸데없는 변경이 생기지 않게)."""
    with zipfile.ZipFile(path) as z:
        parts = [(n, z.read(n)) for n in z.namelist()]
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, data in parts:
            if n == "docProps/core.xml":                              # Excel 라이브러리가 넣는 저장 시각 → 만든 날짜와 같게
                made = re.search(rb"<dcterms:created[^>]*>([^<]*)<", data)
                data = re.sub(rb"(<dcterms:modified[^>]*>)[^<]*", lambda m: m[1] + made[1], data) if made else data
            z.writestr(zipfile.ZipInfo(n, (2026, 1, 1, 0, 0, 0)), data, zipfile.ZIP_DEFLATED)


def digest(md: str) -> str:
    return hashlib.sha256(md.encode()).hexdigest()[:16]


def written_digest(path: Path) -> str:
    return re.sub(r"^내용 지문 ", "", Document(path).core_properties.comments or "") if path.exists() else ""
