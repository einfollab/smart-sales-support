"""명세에서 산출물 문서 다섯 가지를 만든다. 결과: docs/generated/산출물/

    pip install -r requirements-docs.txt            # 처음 한 번
    python scripts/gen_docs.py                       # 다섯 문서 모두 (Word + 비교용 md + 시험 기록지 Excel)
    python scripts/gen_docs.py --only UI설계서        # 하나만
    python scripts/gen_docs.py --with-tests          # 자동 테스트를 실제로 실행해 결과를 채운다
    python scripts/gen_docs.py --with-tests --e2e    # 브라우저 테스트까지 (requirements-e2e.txt 필요)
    python scripts/gen_docs.py --capture             # 실제 화면을 실행해 그림을 다시 만든다 (브라우저 필요)
    python scripts/gen_docs.py --check               # 문서를 만들지 않고, 만들어 둔 문서가 최신인지만 확인한다

만드는 것
  01-테스트시나리오  02-테이블설계서  03-UI설계서  04-프로세스설계서  05-프로그램사양서   (.docx 납품용, .md 비교용)
  01-시험기록지.xlsx  사람이 직접 테스트할 때 결과를 적는 양식
  빈칸.md            명세에서 찾지 못한 내용과 수정할 곳

지키는 것
  - 만든 문서를 직접 수정하지 않는다. 틀린 내용은 명세를 수정하고 다시 만든다.
  - 명세에 없는 내용은 추측해서 채우지 않고 '명세에 없음'으로 표시한다.
  - 테스트 결과는 실제로 실행한 결과만 적는다. 실행한 뒤 코드가 바뀌면 '미실행'으로 표시한다.
  - 내 DB(data/local.db)는 사용하지 않는다. 한글이 깨지면 PowerShell 에서 $env:PYTHONUTF8=1
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
OUT = ROOT / "docs/generated/산출물"


def run_tests(e2e: bool) -> int:
    """pytest 를 실제로 실행해 테스트 함수마다 (통과, 실패)를 센다."""
    from scripts.docgen import spec
    from scripts.docgen.builders import CODE, RESULT
    seen: dict[str, list[int]] = {}
    commands = [["tests"]] + ([["e2e"]] if e2e else [])
    with tempfile.TemporaryDirectory(prefix="sss_docs_") as tmp:
        for k, where in enumerate(commands):
            xml = Path(tmp) / f"r{k}.xml"
            print(f"테스트 실행: python -m pytest {where[0]}")
            p = subprocess.run([sys.executable, "-m", "pytest", *where, f"--junitxml={xml}"], cwd=ROOT,
                               env=dict(os.environ, PYTHONUTF8="1"), capture_output=True, text=True, encoding="utf-8", errors="replace")
            print("  " + (p.stdout.strip().splitlines() or ["(출력 없음)"])[-1])
            if not xml.exists():
                print(p.stderr.strip()[-600:])
                return 1
            for c in ET.parse(xml).getroot().iter("testcase"):
                if c.find("skipped") is not None:
                    continue
                key = c.get("classname").replace(".", "/") + ".py::" + c.get("name").split("[")[0]
                bad = c.find("failure") is not None or c.find("error") is not None
                seen.setdefault(key, [0, 0])[1 if bad else 0] += 1
    data = {"실행일": datetime.date.today().isoformat(), "지문": spec.fingerprint(*CODE),
            "통과": sum(v[0] for v in seen.values()), "실패": sum(v[1] for v in seen.values()), "테스트": dict(sorted(seen.items()))}
    RESULT.parent.mkdir(parents=True, exist_ok=True)
    RESULT.write_text(json.dumps(data, ensure_ascii=False, indent=0) + "\n", encoding="utf-8", newline="\n")
    return 0


def page_numbers(docx: Path, marks: list[str]) -> dict[str, str]:
    """차례의 쪽 번호. LibreOffice 가 있을 때만 미리 계산한다. 없으면 Word 에서 Ctrl+A, F9 로 채운다."""
    office, reader = shutil.which("soffice") or shutil.which("libreoffice"), shutil.which("pdftotext")
    if not office or not reader:
        return {}
    with tempfile.TemporaryDirectory(prefix="sss_pdf_") as tmp:
        try:
            subprocess.run([office, f"-env:UserInstallation=file://{tmp}/profile", "--headless", "--convert-to", "pdf",
                            "--outdir", tmp, str(docx)], capture_output=True, timeout=240, check=True)
            text = subprocess.run([reader, "-layout", str(Path(tmp) / (docx.stem + ".pdf")), "-"], capture_output=True, timeout=60).stdout
        except (OSError, subprocess.SubprocessError):
            return {}
    pages = [re.sub(r"\s+", "", p) for p in text.decode("utf-8", "replace").split("\f")]
    first = max((i for i, p in enumerate(pages[:12]) if "차례쪽번호가" in p), default=2)
    while first + 1 < len(pages) and re.search(r"\d+\.\d+\S*\.{4,}", pages[first + 1]):
        first += 1
    out, at = {}, first + 1
    for i, text_ in enumerate(marks):
        key = re.sub(r"\s+", "", text_)
        hit = next((n for n in range(at, len(pages)) if key in pages[n]), None)
        if hit is not None:
            out[f"_s{i}"], at = str(hit + 1), hit
    return out


def main(argv: list[str] | None = None) -> int:
    a = argparse.ArgumentParser(description="명세에서 산출물 문서 만들기")
    a.add_argument("--only", help="문서 하나만 (예: UI설계서)")
    a.add_argument("--with-tests", action="store_true", help="자동 테스트를 돌려 결과 칸을 채운다")
    a.add_argument("--e2e", action="store_true", help="--with-tests 와 함께: 브라우저 테스트까지")
    a.add_argument("--capture", action="store_true", help="실제 화면 그림을 다시 찍는다")
    a.add_argument("--check", action="store_true", help="쓰지 않고 최신인지만 본다")
    args = a.parse_args(argv)
    try:
        from scripts.docgen import builders, capture, diagram, docx_out, md_out, xlsx_out
    except ModuleNotFoundError as e:
        print(f"필요한 라이브러리가 없습니다: {e.name}\n  pip install -r requirements-docs.txt")
        return 1
    if args.with_tests and not args.check and run_tests(args.e2e):
        return 1
    if args.capture and not args.check:
        print("화면 캡처: 임시 DB로 앱을 실행해 화면 그림을 저장합니다")
        try:
            capture.run()
        except Exception as e:                                      # 브라우저가 없거나 막힌 PC
            print(f"화면 그림을 만들지 못했습니다: {str(e).splitlines()[0]}\n  pip install -r requirements-e2e.txt\n  playwright install chromium")
            return 1
    src = builders.Source()
    try:
        docs = builders.build_all(src, draw=not args.check)
    except diagram.NoFont as e:
        print(f"{e}\n이번에는 저장소에 있는 그림을 그대로 씁니다.")
        docs = builders.build_all(src, draw=False)
    if args.only:
        picked = [d for d in docs if args.only.replace(" ", "") in (d.name, d.no, d.stem)]
        if not picked:
            print("그런 문서가 없습니다. 고를 수 있는 이름: " + ", ".join(d.name for d in docs))
            return 1
    else:
        picked = docs
    for d in docs:
        d.closing()
    if args.check:
        stale = 0
        for d in picked:
            md, path = md_out.render(d), OUT / f"{d.stem}.docx"
            same = path.exists() and docx_out.written_digest(path) == docx_out.digest(md)
            stale += not same
            print(("최신    " if same else "[다름]  ") + path.name)
        if stale:
            print("명세나 코드가 바뀌었습니다. python scripts/gen_docs.py 로 다시 만들어 주십시오.")
        return 1 if stale else 0
    OUT.mkdir(parents=True, exist_ok=True)
    for d in picked:
        md, path = md_out.render(d), OUT / f"{d.stem}.docx"
        lacking = [q.name for b in d.blocks for q in ([b.path] if b.kind == "figure" else [i[0] for i in b.items] if b.kind == "figures" else [])
                   if not q.exists()]
        if lacking:
            print(f"그림이 없습니다: {', '.join(lacking)}: --capture 로 화면을 찍어 주십시오")
            d.blocks = [b for b in d.blocks if not (b.kind == "figure" and not b.path.exists())
                        and not (b.kind == "figures" and not all(i[0].exists() for i in b.items))]
        (OUT / f"{d.stem}.md").write_text(md, encoding="utf-8", newline="\n")
        heads = [b.text for b in d.blocks if b.kind in ("h1", "h2", "h3")]
        docx_out.Writer(d).write(path, docx_out.digest(md), {})
        pages = page_numbers(path, heads)
        if pages:
            docx_out.Writer(d).write(path, docx_out.digest(md), pages)
        print(f"만듦: {path.relative_to(ROOT).as_posix()}   명세에 없음 {len(d.gaps)}곳")
        if d.no == "01":
            xlsx_out.write(d, OUT / "01-시험기록지.xlsx")
            print("만듦: docs/generated/산출물/01-시험기록지.xlsx")
    L = ["# 명세에 없는 내용", "", "> `python scripts/gen_docs.py` 가 만든 파일입니다. '수정할 곳'에 적힌 명세를 채운 뒤 문서를 다시 만듭니다.", ""]
    for d in docs:
        L += [f"## {d.name}: {len(d.gaps)}곳", ""]
        if d.gaps:
            L += ["| 번호 | 위치 | 빠진 내용 | 수정할 곳 |", "|---|---|---|---|"]
            L += [f"| {i} | {g.place} | {g.what} | {g.fix} |" for i, g in enumerate(d.gaps, 1)] + [""]
    (OUT / "빈칸.md").write_text("\n".join(L).rstrip() + "\n", encoding="utf-8", newline="\n")
    n = sum(len(d.gaps) for d in docs)
    print(f"명세에 없는 내용은 모두 {n}곳" + (" → docs/generated/산출물/빈칸.md" if n else ""))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        raise SystemExit(main())
    except PermissionError as e:                                    # Windows: Word·Excel 이 파일을 잡고 있다
        raise SystemExit(f"파일을 쓸 수 없습니다: {e.filename}\n이 문서가 Word 나 Excel 에 열려 있으면 닫고 다시 실행해 주십시오.")
