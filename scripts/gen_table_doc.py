"""테이블 정의서 시안 생성기 (섹션 18). 실제 SQLite DB 를 읽어 docs/generated/table-def.md 를 만든다.

    python scripts/gen_table_doc.py                       # 빈 임시 DB 에 db/migrations 를 적용해서 읽는다
    python scripts/gen_table_doc.py --erd                 # + docs/generated/erd.md (Mermaid erDiagram)
    python scripts/gen_table_doc.py --db 옛배치.db --out 옛배치-table-def.md   # 이미 있는 DB 파일을 읽기만 한다
    python scripts/gen_table_doc.py --check               # 쓰지 않고, 지금 파일이 최신인지만

읽는 것
  - 표·칸·타입·NULL·기본값·PK   : PRAGMA table_info
  - FK                           : PRAGMA foreign_key_list (+ 이름은 CREATE TABLE 원문의 CONSTRAINT FK_…)
  - 인덱스·유일                  : PRAGMA index_list / index_info
  - CHECK                        : sqlite_master 에 남은 CREATE TABLE **원문**에서 (칸에 붙은 것과 표에 붙은 것)
  - 한글 이름                    : docs/design.md 의 표 제목(`## 3. TB_BUSI_REPT 영업일지`)·1절 표, 칸 표('컬럼 | … | 의미')의 '의미' 칸 앞부분
    못 찾은 칸은 `(이름 없음: design.md 확인)` 으로 적는다. **지어내지 않는다.**
    --db 로 다른 DB 를 읽을 때는 design.md 를 쓰지 않는다 (같은 표 이름이 다른 의미일 수 있다: 기존 배치 DB).
    그 DB 의 설계 문서가 있으면 --design 으로 준다. 없으면 한글 이름 칸은 비운다.

지키는 것
  - 결정적 출력: 생성 시각을 넣지 않는다. 출처는 마이그레이션 적용 기록(버전·지문)과 그 파일들·design.md 를 마지막으로 바꾼 커밋.
  - --db 로 준 파일은 읽기 전용으로 연다 (바꾸지 않는다). 내 DB(data/local.db)는 기본으로 읽지 않는다.
  - 표준 라이브러리만. Windows 에서 한글이 깨지면 PowerShell 에서 $env:PYTHONUTF8=1
  - 이 파일은 "시안"이다. 작성자·검토자·승인자 칸은 사람이 확인한 뒤 채운다. 생성기가 채우지 않는다.
"""
from __future__ import annotations

import argparse
import hashlib
import re
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path("docs/generated/table-def.md")
ERD = Path("docs/generated/erd.md")
NO_NAME = "(이름 없음: design.md 확인)"

HEADING = re.compile(r"^#{2,4}\s+[\d.]*\s*(TB_[A-Z0-9_]+)\s+(\S.*)$")
CUT = re.compile(r"\s*(,|\.|\(|—|→| - )")


# ── 한글 이름 (design.md) ──────────────────────────────
def _short(text: str) -> str:
    """'의미' 칸의 앞부분만: '고객사 ID, PK' → '고객사 ID', '**작성 당시** 부서. 길이 CHECK' → '작성 당시 부서'."""
    t = text.replace("**", "").strip()
    return CUT.split(t, maxsplit=1)[0].strip()


def read_design(path: Path | None) -> tuple[dict[str, str], dict[tuple[str, str], str]]:
    tables: dict[str, str] = {}
    cols: dict[tuple[str, str], str] = {}
    if path is None or not path.exists():
        return tables, cols
    current: str | None = None
    header: list[str] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        h = HEADING.match(line)
        if line.startswith("#"):
            current = h.group(1) if h else None
            if h and "·" not in h.group(2) and not h.group(2).startswith("TB_"):
                tables.setdefault(h.group(1), _short(h.group(2)))
            header = []
            continue
        if not line.startswith("|") or line.startswith("|---"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[0] in ("컬럼", "테이블", "표"):
            header = cells
            continue
        row = dict(zip(header, cells))
        if header and header[0] in ("테이블", "표") and "의미" in row and "컬럼" not in header:   # 1절 표('표 | 의미'): 한 줄에 표 하나일 때만
            name = row[header[0]]
            if re.fullmatch(r"TB_[A-Z0-9_]+", name):
                tables.setdefault(name, _short(row["의미"]))
        elif header and header[0] == "컬럼" and "의미" in row and current:
            if re.fullmatch(r"[A-Z]_[A-Z0-9_]+", row["컬럼"]):
                cols.setdefault((current, row["컬럼"]), _short(row["의미"]))
    return tables, cols


# ── CREATE TABLE 원문에서 CHECK·제약 이름 ────────────
def _strip_comments(sql: str) -> str:
    out, i, n = [], 0, len(sql)
    while i < n:
        c = sql[i]
        if c == "'":
            j = i + 1
            while j < n and not (sql[j] == "'" and (j + 1 >= n or sql[j + 1] != "'")):
                j += 2 if sql[j] == "'" else 1
            out.append(sql[i:j + 1])
            i = j + 1
        elif sql.startswith("--", i):
            j = sql.find("\n", i)
            i = n if j < 0 else j
        elif sql.startswith("/*", i):
            j = sql.find("*/", i + 2)
            i = n if j < 0 else j + 2
        else:
            out.append(c)
            i += 1
    return "".join(out)


def _split_top(body: str) -> list[str]:
    parts, depth, cur, quote = [], 0, [], False
    for c in body:
        if c == "'":
            quote = not quote
        if not quote:
            if c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
            elif c == "," and depth == 0:
                parts.append("".join(cur).strip())
                cur = []
                continue
        cur.append(c)
    if "".join(cur).strip():
        parts.append("".join(cur).strip())
    return parts


def _checks(item: str) -> list[str]:
    found = []
    for m in re.finditer(r"\bCHECK\s*\(", item, re.I):
        depth, j = 1, m.end()
        while j < len(item) and depth:
            depth += {"(": 1, ")": -1}.get(item[j], 0)
            j += 1
        found.append(" ".join(item[m.end():j - 1].split()))
    return found


def parse_create(sql: str) -> tuple[dict[str, list[str]], list[str], dict[str, str]]:
    """칸별 CHECK, 표 CHECK, 제약 이름(PK·FK: 'PK' 또는 FK 칸 목록 → 이름)."""
    sql = _strip_comments(sql or "")
    start = sql.find("(")
    end = sql.rfind(")")
    col_checks: dict[str, list[str]] = {}
    table_checks: list[str] = []
    names: dict[str, str] = {}
    if start < 0 or end < start:
        return col_checks, table_checks, names
    for item in _split_top(sql[start + 1:end]):
        head = item.split(None, 1)[0].upper() if item.split() else ""
        if head in ("CONSTRAINT", "PRIMARY", "FOREIGN", "UNIQUE", "CHECK"):
            m = re.match(r"CONSTRAINT\s+(\w+)\s+(.*)$", item, re.I | re.S)
            cname, rest = (m.group(1), m.group(2)) if m else ("", item)
            if re.match(r"PRIMARY\s+KEY", rest, re.I) and cname:
                names["PK"] = cname
            fk = re.match(r"FOREIGN\s+KEY\s*\(([^)]*)\)", rest, re.I)
            if fk and cname:
                names[",".join(c.strip().strip('"') for c in fk.group(1).split(","))] = cname
            if re.match(r"CHECK", rest, re.I):
                table_checks += [f"{cname}: {c}" if cname else c for c in _checks(rest)]
        else:
            col = item.split(None, 1)[0].strip('"[]`')
            col_checks[col] = _checks(item)
    return col_checks, table_checks, names


# ── DB 읽기 ────────────────────────────────────────────
def read_schema(conn: sqlite3.Connection) -> list[dict]:
    tables = []
    rows = conn.execute("SELECT name, sql FROM sqlite_master WHERE type = 'table' "
                        "AND name NOT LIKE 'sqlite_%' AND name <> 'schema_history' ORDER BY name").fetchall()
    for name, sql in rows:
        col_checks, table_checks, names = parse_create(sql)
        fks: dict[str, tuple[str, str, str]] = {}
        groups: dict[int, list] = {}
        for r in conn.execute(f'PRAGMA foreign_key_list("{name}")'):
            groups.setdefault(r[0], []).append(r)
        for rs in groups.values():
            frm = ",".join(r[3] for r in rs)
            to = ",".join(r[4] or "?" for r in rs)
            fks[frm] = (rs[0][2], to, names.get(frm, ""))
        cols = []
        for cid, cname, ctype, notnull, dflt, pk in conn.execute(f'PRAGMA table_info("{name}")'):
            fk = fks.get(cname)
            # SQLite 는 INTEGER 가 아닌 PK 칸에 NOT NULL 이 없으면 NULL 을 막지 않는다 (기존 동작) → 선언 그대로 적는다
            cols.append({"no": cid + 1, "name": cname, "type": ctype or "", "notnull": bool(notnull),
                         "default": "" if dflt is None else str(dflt), "pk": pk,
                         "fk": f"{fk[0]}.{fk[1]}" + (f" ({fk[2]})" if fk[2] else "") if fk else "",
                         "check": col_checks.get(cname, [])})
        multi_fk = [(frm, v) for frm, v in sorted(fks.items()) if "," in frm]
        idx = []
        for _, iname, unique, origin, _partial in sorted(conn.execute(f'PRAGMA index_list("{name}")'), key=lambda r: r[1]):
            icols = [r[2] for r in conn.execute(f'PRAGMA index_info("{iname}")')]
            kind = {"pk": "PK", "u": "UNIQUE 제약", "c": "인덱스"}.get(origin, origin)
            idx.append((iname, ", ".join(icols), "유일" if unique else "", kind))
        tables.append({"name": name, "cols": cols, "table_checks": table_checks, "multi_fk": multi_fk,
                       "pk_name": names.get("PK", ""), "indexes": idx})
    return tables


def _git_last(paths: list[str]) -> str:
    try:
        p = subprocess.run(["git", "log", "-1", "--format=%h %ad", "--date=short", "--", *paths],
                           cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        return p.stdout.strip() or "(커밋 없음)"
    except OSError:
        return "(git 없음)"


def _history(conn: sqlite3.Connection) -> list[tuple[str, str, str]]:
    try:
        return [tuple(r) for r in conn.execute(
            "SELECT version, file, checksum FROM schema_history WHERE version NOT LIKE 'R%' ORDER BY version")]
    except sqlite3.Error:
        return []


# ── 쓰기 ───────────────────────────────────────────────
def render(tables: list[dict], source: list[str], tnames: dict, cnames: dict, use_design: bool) -> str:
    L: list[str] = []
    w = L.append

    def cname(t: str, c: str) -> str:
        return cnames.get((t, c), NO_NAME) if use_design else ""

    def tname(t: str) -> str:
        return tnames.get(t, NO_NAME) if use_design else ""

    w("# 테이블 정의서 (생성 시안)")
    w("")
    w("> `python scripts/gen_table_doc.py` 가 실제 DB 를 읽어 만든 **시안**이다. 손으로 수정하지 않는다: 틀린 곳은 마이그레이션·design.md·생성기를 수정하고 다시 만든다.")
    w("> DB 가 알려 주는 것(타입·NULL·기본값·키·CHECK)만 적었다. 업무 의미·보관 기간·개인정보 여부는 사람이 확인한다.")
    w("")
    w("## 출처")
    for s in source:
        w(f"- {s}")
    w("")
    w("| 작성 | 검토 | 승인 |")
    w("|---|---|---|")
    w("| (사람이 확인한 뒤) | | |")
    w("")
    missing = [(t["name"], c["name"]) for t in tables for c in t["cols"] if use_design and (t["name"], c["name"]) not in cnames]
    w("## 표 목록")
    w("| 표 | 한글 이름 | 칸 수 | PK | FK 수 | 인덱스 수 |")
    w("|---|---|---|---|---|---|")
    for t in tables:
        pk = ", ".join(c["name"] for c in sorted(t["cols"], key=lambda c: c["pk"]) if c["pk"])
        nfk = sum(1 for c in t["cols"] if c["fk"]) + len(t["multi_fk"])
        nidx = sum(1 for i in t["indexes"] if i[3] == "인덱스")
        w(f"| {t['name']} | {tname(t['name'])} | {len(t['cols'])} | {pk or '없음'} | {nfk} | {nidx} |")
    w("")
    for t in tables:
        w(f"## {t['name']} {tname(t['name'])}".rstrip())
        if t["pk_name"]:
            w(f"PK 이름: {t['pk_name']}")
            w("")
        w("| 순번 | 칸 | 한글 이름 | 타입 | NULL | 기본값 | PK | FK (→ 표.칸) | CHECK |")
        w("|---|---|---|---|---|---|---|---|---|")
        for c in t["cols"]:
            chk = "<br>".join(f"`{x}`" for x in c["check"])
            null = "NOT NULL" if c["notnull"] else ("허용 (PK 인데 NOT NULL 없음)" if c["pk"] and c["type"].upper() != "INTEGER" else "허용")
            w(f"| {c['no']} | {c['name']} | {cname(t['name'], c['name'])} | {c['type']} | {null} "
              f"| {c['default']} | {c['pk'] or ''} | {c['fk']} | {chk} |")
        w("")
        for frm, (to_t, to_c, n) in t["multi_fk"]:
            w(f"- 여러 칸 FK: ({frm}) → {to_t} ({to_c}) {n}".rstrip())
        for tc in t["table_checks"]:
            w(f"- 표 CHECK: `{tc}`")
        if t["multi_fk"] or t["table_checks"]:
            w("")
        if t["indexes"]:
            w("| 인덱스 | 컬럼 | 유일 | 종류 |")
            w("|---|---|---|---|")
            for iname, icols, uniq, kind in t["indexes"]:
                w(f"| {iname} | {icols} | {uniq} | {kind} |")
        w("")
    w("## 확인할 것")
    if not use_design:
        w("- 한글 이름: 설계 문서를 읽지 않았다 (비워 둠). 이 DB 의 용어 자료가 있으면 `--design` 으로 준다.")
    elif missing:
        w(f"- design.md 에서 한글 이름을 찾지 못한 컬럼 {len(missing)}개: design.md 에 컬럼 표가 없거나 '의미' 열이 없다. 추측해서 채우지 말고 design.md 를 보완할지 정한다:")
        by_t: dict[str, list[str]] = {}
        for tn, cn in missing:
            by_t.setdefault(tn, []).append(cn)
        for tn in sorted(by_t):
            w(f"  - {tn}: {', '.join(by_t[tn])}")
    else:
        w("- design.md 에서 모든 컬럼의 한글 이름을 찾았다.")
    loose = [f"{t['name']}.{c['name']}" for t in tables for c in t["cols"]
             if c["pk"] and not c["notnull"] and c["type"].upper() != "INTEGER"]
    if loose:
        w(f"- PK 인데 NOT NULL 이 없는 컬럼 {len(loose)}개: {', '.join(loose)}: SQLite 는 INTEGER 가 아닌 PK 에 NULL 을 막지 않는다. 실제 데이터에 NULL 키가 있는지 확인한다.")
    w("- FK 가 없는 연결(컬럼 이름이 다른 테이블의 키와 같지만 FK 가 선언되지 않은 것)은 이 문서에 표시되지 않는다. 그림에 없어도 관계가 있을 수 있다.")
    return "\n".join(L) + "\n"


def render_erd(tables: list[dict]) -> str:
    L = ["# ERD (생성 시안)", "",
         "> `python scripts/gen_table_doc.py --erd` 가 DB 에 **선언된 FK** 로 그린다. FK 없이 이어지는 관계는 그리지 않는다.", "",
         "```mermaid", "erDiagram"]
    for t in tables:
        pk_cols = [c["name"] for c in t["cols"] if c["pk"]]
        for c in t["cols"]:
            if c["fk"]:
                to = c["fk"].split(".")[0]
                left = "|o" if not c["notnull"] else "||"
                right = "o|" if pk_cols == [c["name"]] else "o{"     # FK 칸이 곧 PK 면 1:1 (근태 = 일지 한 건)
                L.append(f'    {to} {left}--{right} {t["name"]} : "{c["name"]}"')
        for frm, (to_t, _to_c, _n) in t["multi_fk"]:
            L.append(f'    {to_t} ||--o{{ {t["name"]} : "{frm}"')
    for t in tables:
        L.append(f"    {t['name']} {{")
        for c in t["cols"]:
            typ = re.sub(r"[^A-Za-z0-9_]", "_", c["type"] or "ANY").strip("_") or "ANY"
            keys = ",".join(k for k, on in (("PK", c["pk"]), ("FK", c["fk"])) if on)
            L.append(f"        {typ} {c['name']}" + (f" {keys}" if keys else ""))
        L.append("    }")
    L += ["```", ""]
    return "\n".join(L)


def build(db: Path | None, design: Path | None) -> tuple[str, str, list[dict]]:
    """db 가 None 이면 임시 DB 에 마이그레이션을 적용해서 읽는다."""
    use_design = design is not None
    tnames, cnames = read_design(design)
    if db is None:
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from db.migrate import migrate    # noqa: E402  (저장소의 적용기를 그대로 쓴다)
        with tempfile.TemporaryDirectory(prefix="sss_tabledoc_") as tmp:
            conn = sqlite3.connect(Path(tmp) / "gen.db")
            try:
                migrate(conn)
                tables, hist = read_schema(conn), _history(conn)
            finally:
                conn.close()
        source = ["DB: 빈 임시 DB 에 `db/migrations` 를 처음부터 적용 (데모 데이터 없음)",
                  "적용 기록: " + ", ".join(f"{v} {f} ({c})" for v, f, c in hist),
                  f"마이그레이션 파일을 마지막으로 바꾼 커밋: {_git_last(['db/migrations'])}"]
    else:
        conn = sqlite3.connect(f"file:{db.resolve().as_posix()}?mode=ro", uri=True)
        try:
            tables, hist = read_schema(conn), _history(conn)
        finally:
            conn.close()
        digest = hashlib.sha256(db.read_bytes()).hexdigest()[:16]
        source = [f"DB: `{db.name}` (읽기 전용으로 열었다, 파일 지문 {digest})",
                  "적용 기록: " + (", ".join(f"{v} {f}" for v, f, _ in hist) if hist else "없음 (schema_history 표가 없다)")]
    if use_design:
        rel = design.resolve().relative_to(ROOT).as_posix() if design.resolve().is_relative_to(ROOT) else design.name
        source.append(f"한글 이름: `{rel}`" + (f" (마지막으로 바꾼 커밋: {_git_last([rel])})" if design.resolve().is_relative_to(ROOT) else ""))
    else:
        source.append("한글 이름: 읽지 않음")
    return render(tables, source, tnames, cnames, use_design), render_erd(tables), tables


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="테이블 정의서 시안 (docs/generated/table-def.md)")
    p.add_argument("--db", help="읽을 SQLite 파일 (없으면 빈 임시 DB 에 마이그레이션 적용)")
    p.add_argument("--design", help="한글 이름을 읽을 설계 문서 (기본: --db 가 없을 때만 docs/design.md). 'none' 이면 읽지 않음")
    p.add_argument("--out", help="쓸 파일 (기본: docs/generated/table-def.md)")
    p.add_argument("--erd", action="store_true", help="docs/generated/erd.md (Mermaid) 도 쓴다")
    p.add_argument("--check", action="store_true", help="쓰지 않고 지금 파일과 같은지만 본다")
    a = p.parse_args(argv)
    db = Path(a.db) if a.db else None
    if db is not None and not db.exists():
        print(f"DB 파일이 없습니다: {db}")
        return 1
    if a.design == "none":
        design = None
    elif a.design:
        design = Path(a.design)
    else:
        design = None if db is not None else ROOT / "docs" / "design.md"
    text, erd, tables = build(db, design)
    out = Path(a.out) if a.out else ROOT / OUT
    if a.check:
        same = out.exists() and out.read_text(encoding="utf-8") == text
        print(f"{out.name} 최신" if same else f"[경고] {out.name} 가 지금 DB 구조와 다르다. python scripts/gen_table_doc.py 로 다시 만든다")
        return 0 if same else 1
    for path, body in [(out, text)] + ([(out.parent / ERD.name, erd)] if a.erd else []):
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="\n") as f:
            f.write(body)
        print(f"저장: {path}")
    n_cols = sum(len(t["cols"]) for t in tables)
    print(f"테이블 {len(tables)}개, 컬럼 {n_cols}개" + (f", '{NO_NAME}' {text.count(NO_NAME)}곳" if design else ", 한글 이름 읽지 않음"))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
