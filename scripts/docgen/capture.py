"""실제 화면 캡처 (Playwright). 임시 DB 와 데모 데이터로 앱을 켜고, 항목 번호 자리에 번호표를 붙인다.
내 DB(data/local.db)는 사용하지 않는다. 브라우저가 없으면 저장소에 있는 지난 캡처를 그대로 쓴다."""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from scripts.docgen.spec import ROOT, fingerprint

OUT = ROOT / "docs/generated/산출물/그림"
META = OUT / "화면.json"
WATCH = ("app/ui/**/*.html", "app/ui/**/*.css", "app/ui/*.py", "db/seed/*.sql")

# 화면 ID → [(설명, 로그인할 사원, 주소, 펼쳐서 그 부분만 찍을 칸)]. 마지막은 필요할 때만. 버튼은 사람과 상태에 따라 보이므로 한 화면을 여러 번 찍는다
SHOTS = {
    "LG": [("처음 화면", None, "/login")],
    "JL": [("목록이 있을 때 (김영업)", "E0001", "/"), ("일지가 없을 때 (이영업)", "E0002", "/"),
           ("본부장이 볼 때 (정본부장)", "E0030", "/"),
           ],
    "NL": [("팀장이 볼 때 (박팀장)", "E0010", "/notices/")],
    "NN": [("입력 화면 (박팀장)", "E0010", "/notices/new")],
    "SL": [("일정이 없을 때 (김영업)", "E0001", "/schedules/")],
    "SN": [("입력 화면 (김영업)", "E0001", "/schedules/new")],
    "JN": [("입력 화면 (김영업)", "E0001", "/journals/new")],
    "JD": [("반려 상태를 작성자가 볼 때 (김영업)", "E0001", "/journals/R000000002"),
           ("상신 상태를 결재자가 볼 때 (박팀장)", "E0010", "/journals/R000000003"),
           ("상신 상태를 작성자가 볼 때 (김영업)", "E0001", "/journals/R000000003")],
    "SI": [("결재할 건이 있을 때 (박팀장)", "E0010", "/inbox"), ("결재할 건이 없을 때 (최팀장)", "E0020", "/inbox")],
    "CL": [("팀장이 볼 때 (박팀장)", "E0010", "/customers/"), ("찾는 고객사가 없을 때 (김영업)", "E0001", "/customers/?q=없는이름")],
    "CN": [("팀장이 볼 때 (박팀장)", "E0010", "/customers/new")],
    "CD": [("사원이 볼 때 (김영업)", "E0001", "/customers/C00001"),
           ("팀장: 고객사 정보 수정하기를 펼쳤을 때", "E0010", "/customers/C00001", 0),
           ],
}
READ_ITEMS = """() => [...document.querySelectorAll('[data-item]')].map(e => {
  const r = e.getBoundingClientRect(), tag = e.tagName.toLowerCase();
  return {id: e.dataset.item, x: r.x + scrollX, y: r.y + scrollY, w: r.width, h: r.height, tag,
          type: e.getAttribute('type') || '', required: e.required === true, max: e.getAttribute('maxlength') || '',
          min: e.getAttribute('min') || '', top: e.getAttribute('max') || ''}; })"""


def _port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _badges(png: Path, items: list[dict], scale: int):
    im = Image.open(png).convert("RGB")
    d = ImageDraw.Draw(im)
    f = ImageFont.load_default(size=13 * scale)
    r = 12 * scale
    for it in items:
        x = min(max(it["x"] * scale, r + 2), im.width - r - 2)                     # 칸의 왼쪽 위 모서리. 글자를 가리지 않게
        y = min(max(it["y"] * scale - r * 0.3, r + 2), im.height - r - 2)
        d.ellipse([x - r, y - r, x + r, y + r], fill="#c2410c", outline="white", width=scale)
        d.text((x, y), str(it["no"]), font=f, fill="white", anchor="mm")
    im.quantize(128).save(png)


def run() -> dict:
    from playwright.sync_api import sync_playwright
    scale, meta = 2, {"지문": fingerprint(*WATCH), "화면": {}}
    with tempfile.TemporaryDirectory(prefix="sss_capture_") as tmp:
        port = _port()
        env = dict(os.environ, SSS_DB_PATH=str(Path(tmp) / "shot.db"), SSS_PORT=str(port), PYTHONUTF8="1")
        subprocess.run([sys.executable, "db/migrate.py", "--with-demo"], cwd=ROOT, env=env, check=True, capture_output=True)
        app = subprocess.Popen([sys.executable, "-m", "app.main"], cwd=ROOT, env=env,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        base = f"http://127.0.0.1:{port}"
        try:
            for _ in range(150):
                try:
                    urllib.request.urlopen(base + "/login", timeout=1)
                    break
                except OSError:
                    time.sleep(0.1)
            OUT.mkdir(parents=True, exist_ok=True)
            with sync_playwright() as p:
                path = os.environ.get("E2E_BROWSER")
                browser = p.chromium.launch(args=["--lang=ko-KR"], **({"executable_path": path} if path else {}))
                for sid, shots in SHOTS.items():
                    numbers: dict[str, int] = {}
                    for k, (label, who, url, *part) in enumerate(shots, 1):
                        ctx = browser.new_context(viewport={"width": 900, "height": 500}, device_scale_factor=scale, locale="ko-KR")
                        page = ctx.new_page()
                        if who:
                            page.goto(base + "/login")
                            page.fill('[data-item="LG-01"]', who)
                            page.fill('[data-item="LG-02"]', "1234")
                            page.click('[data-item="LG-03"]')
                        page.goto(base + url)
                        if not part:                                       # 접힌 칸에 있는 항목도 그림에 나오게 펼친다
                            page.evaluate("document.querySelectorAll('details').forEach(d => { d.open = true; })")
                        found, clip = page.evaluate(READ_ITEMS), None
                        if part:
                            box = page.locator("details").nth(part[0])
                            box.evaluate("d => { d.open = true; }")
                            b = box.evaluate("d => { const r = d.getBoundingClientRect(); return [r.x, r.y + scrollY, r.width, r.height]; }")
                            clip = {"x": b[0] - 20, "y": b[1] - 12, "width": b[2] + 40, "height": b[3] + 24}
                            found = [dict(i, x=i["x"] - clip["x"], y=i["y"] - clip["y"]) for i in page.evaluate(READ_ITEMS)
                                     if b[1] <= i["y"] <= b[1] + b[3]]
                        seen, items = set(), []
                        for it in found:                                   # 직원마다 되풀이되는 칸은 처음 것만
                            if it["w"] and it["id"] not in seen:
                                seen.add(it["id"])
                                it["no"] = numbers.setdefault(it["id"], len(numbers) + 1)
                                items.append(it)
                        name = f"{sid}-{k}.png"
                        page.screenshot(path=OUT / name, full_page=True, **({"clip": clip} if clip else {}))
                        _badges(OUT / name, items, scale)
                        meta["화면"].setdefault(sid, []).append(
                            {"그림": name, "설명": label, "항목": [{k2: it[k2] for k2 in
                             ("no", "id", "tag", "type", "required", "max", "min", "top")} for it in items]})
                        ctx.close()
                browser.close()
        finally:
            app.terminate()
            app.wait(10)
    META.write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return meta


def load() -> tuple[dict, bool]:
    """(지난 캡처 자료, 지금 화면과 같은가)"""
    if not META.exists():
        return {"화면": {}}, False
    meta = json.loads(META.read_text(encoding="utf-8"))
    return meta, meta["지문"] == fingerprint(*WATCH)
