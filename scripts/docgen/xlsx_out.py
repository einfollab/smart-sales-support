"""시험 기록지 (Excel). 테스트시나리오와 같은 항목에, 사람이 손으로 테스트하고 적을 칸을 붙인다."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from scripts.docgen.blocks import Doc
from scripts.docgen.docx_out import _steady_zip

FONT = "맑은 고딕"
LINE = Border(*[Side(style="thin", color="B8C2CC")] * 4)


def _sheet(ws, head, rows, widths, typed: int):
    for j, (h, w) in enumerate(zip(head, widths), 1):
        c = ws.cell(1, j, h)
        c.font = Font(name=FONT, size=10, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="C2410C" if j > len(head) - typed else "1F4E79")
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = LINE
        ws.column_dimensions[get_column_letter(j)].width = w
    for i, r in enumerate(rows, 2):
        lines = 1
        for j, w in enumerate(widths, 1):
            v = r[j - 1] if j <= len(r) else None
            c = ws.cell(i, j, v)
            c.font, c.border = Font(name=FONT, size=10), LINE
            c.alignment = Alignment(wrap_text=True, vertical="top", horizontal="center" if w < 13 else "left")
            if isinstance(v, str):
                lines = max(lines, sum(1 + int(sum(1.75 if ord(ch) > 255 else 1 for ch in t) / w) for t in v.split("\n")))
        ws.row_dimensions[i].height = min(15 * lines + 4, 380)
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(head))}{len(rows) + 1}"
    ws.sheet_view.zoomScale = 90
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "1:1"
    col = get_column_letter(len(head) - typed + 1)
    dv = DataValidation(type="list", formula1='"통과,실패,보류"', allow_blank=True)
    dv.error, dv.errorTitle = "통과, 실패, 보류 가운데 고릅니다.", "테스트 결과"
    ws.add_data_validation(dv)
    area = f"{col}2:{col}{len(rows) + 1}"
    dv.add(area)
    for word, color in (("통과", "D9F0E0"), ("실패", "FBD9DD"), ("보류", "FFF1CC")):
        ws.conditional_formatting.add(area, CellIsRule(operator="equal", formula=[f'"{word}"'], fill=PatternFill("solid", bgColor=color)))
    return col


def write(doc: Doc, path: Path):
    tc, sc, rq = [], [], ""
    for i, b in enumerate(doc.blocks):
        if b.kind == "h2":
            rq = b.text.split(" ", 1)[1]
        if b.kind == "table" and "테스트 항목 (TC" in b.text:
            tc += [[r[0], rq.split(" ")[0] + " " + rq.split(" ")[1], *r[1:]] for r in b.rows]
        if b.kind == "kv" and rq.startswith("SC-"):
            v = dict(b.rows)
            sc.append([rq.split(" ")[0], rq.split(" ", 1)[1], v["상황"], v["행동"], v["기대 결과"], v["요구"], v["결과"]])
    wb = Workbook()
    ws = wb.active
    ws.title = "요약"
    a = wb.create_sheet("화면 시나리오")
    c1 = _sheet(a, ["번호", "이름", "상황", "행동", "기대 결과", "요구", "자동 테스트", "수동 결과", "테스트한 사람", "날짜", "메모"], sc,
                [9, 26, 26, 40, 36, 18, 11, 11, 11, 12, 30], 4)
    b = wb.create_sheet("테스트 항목")
    c2 = _sheet(b, ["번호", "요구", "구분", "조건", "입력", "기대 결과", "확인", "자동 테스트", "수동 결과", "테스트한 사람", "날짜", "메모"], tc,
                [12, 11.5, 10, 32, 34, 44, 24, 11, 11, 11, 12, 30], 4)
    ws["A1"] = "스마트영업지원시스템 시험 기록지"
    ws["A1"].font = Font(name=FONT, size=16, bold=True, color="1F4E79")
    ws["A2"] = f"문서 번호 {doc.code}   기준일 {doc.date}   명세 {doc.version}"
    ws["A3"] = "주황색 칸(수동 결과, 테스트한 사람, 날짜, 메모)만 적습니다. 나머지는 명세에서 만든 값이므로 수정하지 않습니다."
    head = ["구분", "전체", "통과", "실패", "보류", "남은 것"]
    rows = [("화면 시나리오", "'화면 시나리오'", c1, len(sc)), ("테스트 항목", "'테스트 항목'", c2, len(tc))]
    for j, h in enumerate(head, 1):
        ws.cell(5, j, h).fill = PatternFill("solid", fgColor="1F4E79")
        ws.cell(5, j).font = Font(name=FONT, size=10, bold=True, color="FFFFFF")
    for i, (name, sheet, col, n) in enumerate(rows, 6):
        area = f"{sheet}!${col}$2:${col}${n + 1}"
        vals = [name, f"=COUNTA({sheet}!$A$2:$A${n + 1})"] + [f'=COUNTIF({area},"{w}")' for w in ("통과", "실패", "보류")] + [f"=B{i}-C{i}-D{i}-E{i}"]
        for j, v in enumerate(vals, 1):
            ws.cell(i, j, v)
    for row in ws.iter_rows(min_row=2, max_row=7):
        for c in row:
            if c.row != 5:
                c.font = Font(name=FONT, size=10)
            if c.row >= 5:
                c.border, c.alignment = LINE, Alignment(horizontal="center")
    ws.column_dimensions["A"].width = 20
    for x in "BCDEF":
        ws.column_dimensions[x].width = 12
    ws.sheet_view.showGridLines = False
    wb.properties.creator, wb.properties.created = "gen_docs.py", datetime.fromisoformat(doc.date)
    wb.properties.modified = datetime.fromisoformat(doc.date)
    wb.save(path)
    _steady_zip(path)
