"""문서의 틀. 문서 내용은 '블록'의 목록이고, Word(docx_out)와 마크다운(md_out)이 같은 목록을 읽는다."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

MISSING = "명세에 없음"
SYSTEM = "스마트영업지원시스템"


@dataclass
class Gap:
    doc: str
    where: str
    what: str
    fix: str        # 어느 명세를 수정하면 채워지나
    more: int = 0   # 같은 것을 한 번만 채우면 되는 다른 자리의 수

    @property
    def place(self) -> str:
        return self.where + (f" 외 {self.more}곳" if self.more else "")


@dataclass
class Block:
    kind: str                       # h1 h2 h3 p bullets steps table kv figure note
    text: str = ""
    items: list = field(default_factory=list)
    head: list[str] = field(default_factory=list)
    rows: list[list[str]] = field(default_factory=list)
    widths: list[float] = field(default_factory=list)
    path: Path | None = None
    width: float = 1.0
    center: tuple = ()              # 가운데 맞출 칸 번호


class Doc:
    def __init__(self, no: str, name: str, code: str, about: str, sources: list[str], landscape: bool = False):
        self.no, self.name, self.code, self.about, self.sources = no, name, code, about, sources
        self.landscape = landscape
        self.blocks: list[Block] = []
        self.gaps: list[Gap] = []
        self.history: list[tuple[str, str, str]] = []
        self.version = ""
        self.date = ""
        self._n = [0, 0, 0]
        self._table = self._figure = 0

    @property
    def stem(self) -> str:
        return f"{self.no}-{self.name}"

    # 제목: 번호는 자동
    def _head(self, level: int, text: str):
        self._n[level - 1] += 1
        self._n[level:] = [0] * (3 - level)
        if level == 1:
            self._table = self._figure = 0
        num = ".".join(str(x) for x in self._n[:level])
        self.blocks.append(Block(f"h{level}", f"{num}. {text}" if level == 1 else f"{num} {text}"))

    def h1(self, t): self._head(1, t)
    def h2(self, t): self._head(2, t)
    def h3(self, t): self._head(3, t)

    def p(self, t): self.blocks.append(Block("p", t))
    def note(self, t): self.blocks.append(Block("note", t))
    def bullets(self, items): self.blocks.append(Block("bullets", items=list(items)))
    def steps(self, items): self.blocks.append(Block("steps", items=list(items)))

    def table(self, caption, head, rows, widths=None, center=()):
        if caption:
            self._table += 1
            caption = f"표 {self._n[0]}-{self._table}. {caption}"
        self.blocks.append(Block("table", caption, head=list(head), rows=[[str(c) for c in r] for r in rows],
                                 widths=list(widths or [1] * len(head)), center=tuple(center)))

    def kv(self, rows, cols=1):
        """이름·값 표. cols=2 면 한 줄에 두 쌍."""
        self.blocks.append(Block("kv", rows=[[str(a), str(b)] for a, b in rows], width=cols))

    def figure(self, path: Path, caption, width=1.0):
        self._figure += 1
        self.blocks.append(Block("figure", f"그림 {self._n[0]}-{self._figure}. {caption}", path=path, width=width))

    def figures(self, pairs):
        """그림 여러 개를 한 줄에 둘씩."""
        for k in range(0, len(pairs), 2):
            row = []
            for path, caption in pairs[k:k + 2]:
                self._figure += 1
                row.append((path, f"그림 {self._n[0]}-{self._figure}. {caption}"))
            self.blocks.append(Block("figures", items=row))

    # 빈칸: 지어내지 않고 남긴다
    def missing(self, where: str, what: str, fix: str, shared: bool = False) -> str:
        """shared: 여러 자리에 나오지만 명세에는 한 번만 적으면 되는 것 (함수 인자의 의미)"""
        g = Gap(self.name, where, what, fix)
        if shared:
            for old in self.gaps:
                if (old.what, old.fix) == (what, fix):
                    old.more += old.where != where
                    return MISSING
        if g not in self.gaps:
            self.gaps.append(g)
        return MISSING

    def closing(self):
        self.h1("확인할 것")
        self.p("명세에서 찾지 못한 내용입니다. 이 문서를 직접 수정하지 말고, '수정할 곳'에 적힌 명세를 채운 뒤 문서를 다시 만듭니다."
               if self.gaps else "명세에서 찾지 못한 내용이 없습니다. 내용이 맞는지는 검토자가 일부 항목을 골라 명세와 비교합니다.")
        if self.gaps:
            self.table("명세에 없는 내용", ["번호", "위치", "빠진 내용", "수정할 곳"],
                       [[i, g.place, g.what, g.fix] for i, g in enumerate(self.gaps, 1)], [0.5, 2, 3, 3], (0,))
