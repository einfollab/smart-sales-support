"""그림 그리기 (Pillow). 전이표와 FK 에서 위치를 계산해 그린다. 사람이 좌표를 정하지 않는다."""
from __future__ import annotations

import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

NAVY, BLUE, GRAY, LIGHT, INK, LINE, RED = "#1f4e79", "#1f5fa8", "#5a6872", "#eaf1f8", "#222222", "#8a97a3", "#a84b00"
FONTS = ["C:/Windows/Fonts/malgun.ttf", "/System/Library/Fonts/AppleSDGothicNeo.ttc",
         "/usr/share/fonts/truetype/nanum/NanumGothic.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"]
BOLDS = ["C:/Windows/Fonts/malgunbd.ttf", "/System/Library/Fonts/AppleSDGothicNeo.ttc",
         "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"]


class NoFont(Exception):
    """한글 글꼴을 못 찾음. 환경 변수 SSS_DOC_FONT 에 글꼴 파일 위치를 넣는다."""


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    for f in [os.environ.get("SSS_DOC_FONT", "")] + (BOLDS if bold else FONTS):
        if f and Path(f).exists():
            return ImageFont.truetype(f, size, index=1 if "NotoSansCJK" in f else 0)
    raise NoFont("한글 글꼴을 찾지 못했습니다. 환경 변수 SSS_DOC_FONT 에 글꼴 파일(.ttf) 위치를 넣어 주십시오.")


class Canvas:
    def __init__(self, w: int, h: int):
        self.im = Image.new("RGB", (int(w), int(h)), "white")
        self.d = ImageDraw.Draw(self.im)

    def text(self, xy, s, size=26, color=INK, bold=False, anchor="mm", bg=None):
        f, lines = font(size, bold), s.split("\n")
        lh = int(size * 1.35)
        x, y = xy
        y0 = y - lh * (len(lines) - 1) / 2 if anchor[1] == "m" else y
        if bg:
            w = max(f.getlength(t) for t in lines)
            left = x - w / 2 if anchor[0] == "m" else x
            self.d.rectangle([left - 6, y0 - lh / 2, left + w + 6, y0 + lh * (len(lines) - 0.5)], fill=bg)
        for i, t in enumerate(lines):
            self.d.text((x, y0 + i * lh), t, font=f, fill=color, anchor=anchor)

    def box(self, cx, cy, w, h, title, sub="", fill="white", line=NAVY, color=INK, r=14, lw=3, size=28):
        self.d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], r, fill=fill, outline=line, width=lw)
        if sub:
            self.text((cx, cy - 17), title, size, color, True)
            self.text((cx, cy + 21), sub, 22, color if fill == NAVY else GRAY)
        else:
            self.text((cx, cy), title, size, color, True)

    def arrow(self, pts, color=NAVY, w=3, dash=False, head=True):
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if not dash:
                self.d.line([x1, y1, x2, y2], fill=color, width=w)
                continue
            n = max(abs(x2 - x1), abs(y2 - y1))
            ux, uy, t = (x2 - x1) / (n or 1), (y2 - y1) / (n or 1), 0
            while t < n:
                e = min(t + 14, n)
                self.d.line([x1 + ux * t, y1 + uy * t, x1 + ux * e, y1 + uy * e], fill=color, width=w)
                t += 24
        if head:
            (x1, y1), (x, y) = pts[-2], pts[-1]
            if abs(x - x1) >= abs(y - y1):
                s = 1 if x > x1 else -1
                self.d.polygon([(x, y), (x - 17 * s, y - 9), (x - 17 * s, y + 9)], fill=color)
            else:
                s = 1 if y > y1 else -1
                self.d.polygon([(x, y), (x - 9, y - 17 * s), (x + 9, y - 17 * s)], fill=color)

    def save(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.im.save(path)
        return path


def _main_path(edges, start):
    """코드가 커지는 방향으로만 갈 때 가장 긴 길 = 정상 흐름."""
    best: list[str] = []

    def go(s, path):
        nonlocal best
        if (len(path), path[-1]) > (len(best), best[-1] if best else ""):
            best = path
        for e in edges:
            if e.before == s and e.after > s:
                go(e.after, path + [e.after])
    go(start, [start])
    return best


def state_diagram(flow, path: Path) -> Path:
    main = _main_path(flow.edges, flow.starts[0][2])
    used = {e.before for e in flow.edges} | {e.after for e in flow.edges} | {s[2] for s in flow.starts}
    lone = [s for s in sorted(used) if s not in main and not any(s in (e.before, e.after) for e in flow.edges)]
    side = [s for s in sorted(used) if s not in main and s not in lone]
    gap, W, H, left, bw, bh = 390, 0, 0, 330, 200, 92
    up, down = side[0:1] if len(side) > 1 else [], side[1:] if len(side) > 1 else side
    rewind = any(e.before in main and e.after in main and e.after < e.before for e in flow.edges)     # 되돌아가는 화살표
    top = 90 + (210 if up else 100 if rewind else 0)
    y0 = top + 20
    pos = {s: (left + 100 + i * gap, y0) for i, s in enumerate(main)}
    for k, s in enumerate(up + down):
        hub = next(e.before for e in flow.edges if e.after == s)
        pos[s] = (pos[hub][0], y0 - 215 if s in up else y0 + 215 * (k + 1 - len(up)))
    for k, s in enumerate(lone):
        pos[s] = (left + 100, y0 + 215 * (k + 1))
    W = max(x for x, _ in pos.values()) + 170
    H = max(y for _, y in pos.values()) + 90
    c = Canvas(W, H)
    for label, who, s in flow.starts:
        x, y = pos[s]
        c.d.ellipse([20, y - 14, 48, y + 14], fill=INK)
        c.arrow([(50, y), (x - bw / 2 - 2, y)])
        c.text(((50 + x - bw / 2) / 2, y - 38), label.split(" (")[0] + f"\n({who})", 22, GRAY)
    final = {s for s in used if not any(e.before == s for e in flow.edges)}
    for e in flow.edges:
        (x1, y1), (x2, y2) = pos[e.before], pos[e.after]
        lab = f"{e.action}\n({e.actor})"
        if y1 == y2 and x2 > x1:
            c.arrow([(x1 + bw / 2, y1), (x2 - bw / 2 - 2, y2)])
            c.text(((x1 + x2) / 2, y1 - 38), lab, 22, BLUE)
        elif y1 == y2:
            yb = y1 - bh / 2 - 60
            c.arrow([(x1, y1 - bh / 2), (x1, yb), (x2, yb), (x2, y2 - bh / 2 - 2)], RED)
            c.text(((x1 + x2) / 2, yb), lab.replace("\n", " "), 22, RED, bg="white")
        else:
            s = 1 if y2 > y1 else -1
            back = e.before in side
            dx = 40 if back else -40
            c.arrow([(x1 + dx, y1 + s * bh / 2), (x2 + dx, y2 - s * (bh / 2 + 2))], RED if back else NAVY)
            c.text((x1 + dx + (16 if back else -16), (y1 + y2) / 2 - 14), lab, 22, RED if back else BLUE,
                   anchor="lm" if back else "rm")
    for s, (x, y) in pos.items():
        end = s in final
        c.box(x, y, bw, bh, flow.states[s][0], s, NAVY if end else LIGHT, NAVY, "white" if end else INK)
    return c.save(path)


def swimlane(flow, path: Path) -> Path:
    """누가 무엇을 하나: 행 = 하는 사람, 상자 = 행동. 전이표의 칸을 차례로 잇는다."""
    acts: dict[tuple, dict] = {}
    for label, who, s in flow.starts:
        acts[("0", label)] = {"name": label.split(" (")[0], "who": who, "before": set(), "after": {s}, "col": 0}
    depth = {s: 0 for _, _, s in flow.starts}
    for _ in range(9):
        for e in flow.edges:
            if e.before in depth:
                depth.setdefault(e.after, depth[e.before] + 1)
    for e in flow.edges:
        a = acts.setdefault((e.actor, e.action), {"name": e.action, "who": e.actor, "before": set(), "after": set(), "col": 9})
        a["before"].add(e.before)
        a["after"].add(e.after)
        a["col"] = min(a["col"], depth[e.before] + 1)
    lanes = list(dict.fromkeys(a["who"] for a in acts.values()))
    final = {s for s in depth if not any(e.before == s for e in flow.edges)}
    cols = max(a["col"] for a in acts.values()) + 2
    cell: dict[tuple, list] = {}
    for a in acts.values():
        cell.setdefault((a["who"], a["col"]), []).append(a)
    rows = {w: max(len(v) for (lw, _), v in cell.items() if lw == w) for w in lanes}
    bw, bh, cw, rh, lx, ytop = 210, 92, 330, 128, 170, 70
    y, lane_y = ytop, {}
    for w in lanes:
        lane_y[w] = (y, y + rows[w] * rh + 56)
        y = lane_y[w][1]
    c = Canvas(lx + cols * cw + 10, y + 70)
    for i, w in enumerate(lanes):
        a, b = lane_y[w]
        c.d.rectangle([10, a, lx + cols * cw, b], fill="#f7f9fb" if i % 2 else "white", outline=LINE, width=2)
        c.d.rectangle([10, a, lx - 10, b], fill=NAVY)
        c.text(((lx) / 2, (a + b) / 2), w if len(w) < 5 or " " not in w else w.replace(" ", "\n"), 26, "white", True)
    for (w, col), v in cell.items():
        a0, b0 = lane_y[w]
        for k, a in enumerate(v):
            a["xy"] = (lx + col * cw + cw / 2, (a0 + b0) / 2 + (k - (len(v) - 1) / 2) * rh)
    ends = []
    for a in acts.values():
        x1, y1 = a["xy"]
        for b in acts.values():
            if a is b or not (a["after"] & b["before"]):
                continue
            x2, y2 = b["xy"]
            if x2 > x1:
                mid = x2 - bw / 2 - 42
                c.arrow([(x1 + bw / 2, y1), (mid, y1), (mid, y2), (x2 - bw / 2 - 2, y2)])
            else:
                over = a["who"] == b["who"]                       # 같은 사람이면 그 줄 안에서, 아니면 표 아래로 돌아간다
                ych = min(y1, y2) - bh / 2 - 28 if over else y + 34
                off = 18
                sgn = -1 if over else 1
                c.arrow([(x1 + off, y1 + sgn * bh / 2), (x1 + off, ych), (x2 + off, ych), (x2 + off, y2 + sgn * (bh / 2 + 2))],
                        RED, dash=True)
                c.text(((x1 + x2) / 2 + off, ych), "다시", 22, RED, bg="white")
        for s in sorted(a["after"] & final):
            ends.append((a, s))
    for a, s in ends:
        x, yy = a["xy"]
        ex = x + cw
        c.arrow([(x + bw / 2, yy), (ex - bw / 2 - 2, yy)])
        c.box(ex, yy, bw, 74, f"{flow.states[s][0]} {s}", fill=NAVY, color="white", r=37, size=26)
    for a in acts.values():
        x, yy = a["xy"]
        aft = "·".join(f"{flow.states[s][0]} {s}" for s in sorted(a["after"]))
        c.box(x, yy, bw, bh, a["name"], "→ " + aft, "white" if a["col"] else LIGHT)
    return c.save(path)


def erd(tables: list[dict], tname, path: Path) -> Path:
    """선언된 FK 로 그리는 관계도. 왼쪽이 부모, 오른쪽이 자식."""
    parents = {t["name"]: sorted({c["fk"].split(".")[0] for c in t["cols"] if c["fk"]} - {t["name"]}) for t in tables}

    def depth(n):
        return 1 + max((depth(p) for p in parents[n]), default=-1)
    level = {n: depth(n) for n in parents}
    cols: dict[int, list[str]] = {}
    for t in tables:
        cols.setdefault(level[t["name"]], []).append(t["name"])
    order = {n: i for i, n in enumerate(cols[0])}
    for k in range(1, max(cols) + 1):                                    # 부모 높이의 평균 순서로 놓아 선이 덜 엇갈리게
        cols[k].sort(key=lambda n: sum(order[p] for p in parents[n]) / len(parents[n]))
        order.update({n: i * len(cols[0]) / len(cols[k]) for i, n in enumerate(cols[k])})
    bw, cw, info = 400, 640, {t["name"]: t for t in tables}
    height = {n: 78 + 34 * (sum(1 for c in info[n]["cols"] if c["pk"]) + sum(1 for c in info[n]["cols"] if c["fk"] and not c["pk"])) for n in info}
    tot = {k: sum(height[n] + 44 for n in v) for k, v in cols.items()}
    H = max(tot.values()) + 50
    c = Canvas(len(cols) * cw - (cw - bw) + 40, H)
    pos = {}
    for k, v in cols.items():
        y = 25 + (H - 50 - tot[k]) / 2
        for n in v:
            pos[n] = (20 + k * cw, y)
            y += height[n] + 44
    palette = [NAVY, "#a84b00", "#1b7f3b", "#6a3fa0", "#5a6872", "#b00020", "#1f5fa8"]
    kids = [p for p in pos if any(p in v for v in parents.values())]
    for n in sorted(parents, key=lambda n: pos[n][1]):
        x2, y2 = pos[n]
        for p in parents[n]:
            x1, y1 = pos[p]
            i = kids.index(p)
            fk = [r for r in info[n]["cols"] if r["fk"].startswith(p + ".")]
            listed = [r["name"] for r in info[n]["cols"] if r["pk"]] + [r["name"] for r in info[n]["cols"] if r["fk"] and not r["pk"]]
            for r in fk:
                yb = y2 + 92 + 34 * listed.index(r["name"])
                if level[n] - level[p] > 1:                          # 두 칸 이상 건너뛰는 선은 표 뒤로 지나가므로 글자로 적는다
                    continue
                yo = y1 + 40
                lane = x1 + bw + 40 + i * 24
                c.arrow([(x1 + bw, yo), (lane, yo), (lane, yb), (x2 - 2, yb)], palette[i % len(palette)])
                c.d.ellipse([lane - 5, yb - 5, lane + 5, yb + 5], fill=palette[i % len(palette)])
    for n, (x, y) in pos.items():
        h = height[n]
        c.d.rounded_rectangle([x, y, x + bw, y + h], 10, fill="white", outline=NAVY, width=3)
        c.d.rounded_rectangle([x, y, x + bw, y + 70], 10, fill=NAVY)
        c.d.rectangle([x, y + 55, x + bw, y + 70], fill=NAVY)
        c.text((x + 14, y + 21), tname(n), 24, "white", True, "lm")
        c.text((x + 14, y + 50), n, 19, "#d5e2ef", False, "lm")
        yy = y + 92
        cs = [r for r in info[n]["cols"] if r["pk"]] + [r for r in info[n]["cols"] if r["fk"] and not r["pk"]]
        for r in cs:
            tag = "PK" + ("·FK" if r["fk"] else "") if r["pk"] else "FK"
            c.text((x + 14, yy), tag, 18, RED if r["pk"] else BLUE, True, "lm")
            c.text((x + 84, yy), r["name"], 20, INK, False, "lm")
            if r["fk"] and level[n] - level[r["fk"].split(".")[0]] > 1:
                c.text((x + bw - 12, yy), "→ " + tname(r["fk"].split(".")[0]), 18, GRAY, False, "rm")
            yy += 34
    return c.save(path)


def screen_flow(screens, path: Path) -> Path:
    """화면 이동. 왼쪽 메뉴 화면 → 오른쪽 상세 화면."""
    by = {s.id: s for s in screens}
    start = screens[0]
    first = [s for s in screens[1:] if not any(s.id in o.goes for o in screens[1:]) or s.id == start.goes[0]]
    second = [s for s in screens[1:] if s not in first]
    rh, bw, bh = 118, 300, 84
    n = max(len(first), len(second))
    c = Canvas(1560, n * rh + 90)
    y0 = 60
    yf = lambda i, k: y0 + (n - k) * rh / 2 + i * rh + rh / 2 - 20  # noqa: E731
    p1 = {s.id: (800, yf(i, len(first))) for i, s in enumerate(first)}
    p2 = {s.id: (1380, yf(i, len(second))) for i, s in enumerate(second)}
    cy = yf((len(first) - 1) / 2, len(first))
    c.text((800, 26), "메뉴로 가는 화면", 24, GRAY, True)
    c.text((1380, 26), "작성 · 상세 화면", 24, GRAY, True)
    for sid, (x, y) in p1.items():
        c.arrow([(170 + bw / 2, cy), (520, cy), (520, y), (x - bw / 2 - 2, y)])
    pal = [NAVY, "#a84b00", "#1b7f3b", "#6a3fa0", "#b00020", BLUE]
    for i, s in enumerate(first):
        x1, y1 = p1[s.id]
        lane = 985 + i * 34
        for g in s.goes:
            if g in p2:
                x2, y2 = p2[g]
                off = (i - len(first) / 2) * 11
                c.arrow([(x1 + bw / 2, y1), (lane, y1), (lane, y2 + off), (x2 - bw / 2 - 2, y2 + off)], pal[i % 6])
    c.box(170, cy, bw, bh, by[start.id].name, start.id, LIGHT)
    for d in (p1, p2):
        for sid, (x, y) in d.items():
            c.box(x, y, bw, bh, by[sid].name, sid, "white", size=25)
    return c.save(path)
