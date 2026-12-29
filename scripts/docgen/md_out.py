"""마크다운으로 쓰기. 바뀐 줄을 git diff 로 보기 위한 짝 파일이다. 사람이 읽는 납품용은 Word 쪽이다."""
from __future__ import annotations

import re

from scripts.docgen.blocks import SYSTEM, Doc


def _c(s: str) -> str:
    s = re.sub(r"<(?=[A-Za-z/])", "&lt;", str(s).replace("|", "\\|").replace("**", "\\*\\*"))       # 내용에 든 표시는 글자 그대로 보인다
    return s.replace("\n", "<br>")


def render(doc: Doc) -> str:
    L = [f"# {SYSTEM} {doc.name}", "",
         "> `python scripts/gen_docs.py` 가 명세로 만든 문서입니다. 직접 수정하지 않습니다. 틀린 내용이 있으면 명세를 수정하고 다시 만듭니다.", "",
         "| 문서 번호 | 기준일 | 명세 버전 |", "|---|---|---|", f"| {doc.code} | {doc.date} | {_c(doc.version)} |", ""]
    for b in doc.blocks:
        if b.kind in ("h1", "h2", "h3"):
            L += ["#" * (int(b.kind[1]) + 1) + " " + b.text, ""]
        elif b.kind in ("p", "note"):
            L += [("> " if b.kind == "note" else "") + b.text.replace("\n", "\n> " if b.kind == "note" else "  \n"), ""]
        elif b.kind in ("bullets", "steps"):
            L += [(f"{i}. " if b.kind == "steps" else "- ") + t.replace("\n", "<br>") for i, t in enumerate(b.items, 1)] + [""]
        elif b.kind == "table":
            if b.text:
                L += [f"**{b.text}**", ""]
            L += ["| " + " | ".join(map(_c, b.head)) + " |", "|" + "---|" * len(b.head)]
            L += ["| " + " | ".join(map(_c, r)) + " |" for r in b.rows] + [""]
        elif b.kind == "kv":
            L += ["| 항목 | 내용 |", "|---|---|"] + [f"| {_c(a)} | {_c(v)} |" for a, v in b.rows] + [""]
        elif b.kind == "figure":
            L += [f"![{b.text}](<그림/{b.path.name}>)", "", f"*{b.text}*", ""]
        elif b.kind == "figures":
            for path, cap in b.items:
                L += [f"![{cap}](<그림/{path.name}>)", "", f"*{cap}*", ""]
    return "\n".join(L).rstrip() + "\n"
