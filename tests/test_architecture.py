"""계층 규칙(AGENTS.md 5번)을 자동으로 검사한다.

규칙 파일은 AI가 지키지 않을 수 있으므로, 이 테스트로 다시 확인한다.
  화면(ui) → 서비스(services) → 저장소(repository) 순서로 호출한다. 반대 방향으로는 호출하지 않는다.
  화면에는 SQL과 업무 규칙을 두지 않는다.
"""
import ast
from pathlib import Path

import pytest

APP = Path(__file__).resolve().parent.parent / "app"

# 계층별로 import 하면 안 되는 모듈
FORBIDDEN = {
    "ui": {"sqlite3"},
    "services": {"flask", "app.ui"},
    "repository": {"flask", "app.ui", "app.services"},
}
# 화면이 저장소에서 가져와도 되는 함수: DB 연결을 만드는 connect
UI_ALLOWED_FROM_REPOSITORY = {("app.repository.db", "connect")}


def _imports(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                yield a.name, None
        elif isinstance(node, ast.ImportFrom) and node.module:
            for a in node.names:
                yield node.module, a.name


def _files(layer):
    return sorted((APP / layer).glob("*.py"))


@pytest.mark.parametrize("layer", list(FORBIDDEN))
def test_계층_규칙을_지킨다(layer):
    problems = []
    for f in _files(layer):
        tree = ast.parse(f.read_text(encoding="utf-8"))
        for module, name in _imports(tree):
            full = f"{module}.{name}" if name else module
            if any(full == b or full.startswith(b + ".") for b in FORBIDDEN[layer]):
                problems.append(f"{f.name}: {full}")
            if layer == "ui" and full.startswith("app.repository"):
                if (module, name) not in UI_ALLOWED_FROM_REPOSITORY:
                    problems.append(f"{f.name}: {full} (화면은 저장소를 직접 호출하지 않는다)")
        if layer == "ui":
            for node in ast.walk(tree):     # conn.execute(...) 같은 SQL 실행
                if isinstance(node, ast.Attribute) and node.attr in {"execute", "executemany", "executescript"}:
                    problems.append(f"{f.name}: .{node.attr}() (화면에서 SQL을 실행하지 않는다)")
    assert problems == []
