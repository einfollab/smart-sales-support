"""현황표(docs/README.md)가 실제 파일과 같은지 검사한다.

  1. 승인한 명세마다 현황표에 줄이 하나 있고, 승인본 칸에 가장 높은 버전이 적혀 있다.
  2. 그 명세에 있는 기능의 번호가 기능 칸에 모두 적혀 있다.
  3. 승인본, 계획, 테스트, 검증 결과 칸에 적은 파일이 실제로 있다.
상태 칸은 검사하지 않는다. 승인과 완료는 사람이 확인하고 적는다.
아직 정하지 않은 칸은 '—'로 둔다. 초안만 있을 때는 실패하지 않는다.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
FILE_COLUMNS = ("승인본", "계획", "테스트", "검증 결과")
FOLDER = {"승인본": "approved", "계획": "plans", "테스트": "../tests", "검증 결과": "verification"}   # 파일 이름만 적었을 때 찾아볼 폴더


def _rows():
    """현황표를 {업무 이름: {열 이름: 내용}}으로 읽는다."""
    head, found = None, {}
    for line in (DOCS / "README.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.startswith("|") else []
        if cells[:1] == ["업무"] and "승인본" in cells:
            head = cells
        elif not cells:
            head = None
        elif head and not cells[0].startswith("-"):
            found[cells[0].strip("*` ")] = dict(zip(head, cells))
    return found


def _paths(cell):
    """칸에 적힌 파일 경로만 고른다. '—'나 설명은 경로가 아니다."""
    return re.findall(r"[\w가-힣./-]+\.(?:md|py)\b", cell)


def _latest():
    """{명세 이름: 가장 높은 버전 번호}"""
    latest = {}
    for f in (DOCS / "approved").glob("*-v*.md"):
        name, version = re.fullmatch(r"(.+)-v(\d+)", f.stem).groups()
        latest[name] = max(latest.get(name, 0), int(version))
    return sorted(latest.items())


def test_현황표의_승인본이_가장_높은_버전이다():
    rows = _rows()
    problems = [f"{name}: 승인본 칸에 {name}-v{n}.md 를 적는다" for name, n in _latest()
                if f"{name}-v{n}.md" not in [Path(p).name for p in _paths(rows.get(name, {}).get("승인본", ""))]]
    assert problems == []


def test_현황표의_기능이_승인본과_같다():
    rows = _rows()
    problems = [f"{name}: 기능 칸에 {req} 를 적는다" for name, n in _latest()
                for req in re.findall(r"^## (REQ-\w+)", (DOCS / f"approved/{name}-v{n}.md").read_text(encoding="utf-8"), re.M)
                if req not in rows.get(name, {}).get("기능", "")]
    assert problems == []


def test_현황표에_적은_파일이_실제로_있다():
    problems = [f"{work} {name}: {path} 파일이 없다" for work, row in _rows().items() for name in FILE_COLUMNS
                for path in _paths(row.get(name, "")) if not any((d / path).exists() for d in (DOCS, ROOT, DOCS / FOLDER[name]))]
    assert problems == []
