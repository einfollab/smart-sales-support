"""브라우저 테스트 준비 파일. 시나리오마다 빈 DB를 만들고 앱을 실행한 뒤, 끝나면 앱을 종료한다. 내 DB(data/local.db)는 사용하지 않는다."""
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest
from playwright.sync_api import expect

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.repository.db import connect  # noqa: E402
from db.migrate import migrate  # noqa: E402
from tests.helpers import 번호_있는_고객사를_만든다  # noqa: E402

expect.set_options(timeout=10_000)          # 느린 PC에서도 실행되도록 10초까지 기다린다. 화면이 준비되면 바로 다음으로 진행한다


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args):
    """이미 설치된 다른 브라우저를 사용하려면 환경 변수 E2E_BROWSER 에 실행 파일 경로를 넣는다."""
    path = os.environ.get("E2E_BROWSER")
    return {**browser_type_launch_args, **({"executable_path": path} if path else {})}


@pytest.fixture
def db(tmp_path):
    path = tmp_path / "e2e.db"
    conn = connect(path)
    migrate(conn)
    conn.executescript((ROOT / "tests" / "fixtures" / "org.sql").read_text(encoding="utf-8"))
    번호_있는_고객사를_만든다(conn, "C00001", "테스트상사01", "1111111111")
    conn.close()
    return path


@pytest.fixture
def app_url(db, tmp_path):
    with socket.socket() as s:                              # 사용하지 않는 포트를 하나 찾는다
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = dict(os.environ, SSS_DB_PATH=str(db), SSS_PORT=str(port), PYTHONUTF8="1")
    with open(tmp_path / "app.log", "w", encoding="utf-8") as log:
        app = subprocess.Popen([sys.executable, "-m", "app.main"], cwd=ROOT, env=env, stdout=log, stderr=log)
        url = f"http://127.0.0.1:{port}"
        try:
            for _ in range(150):
                try:
                    urllib.request.urlopen(url + "/login", timeout=1)
                    break
                except OSError:
                    time.sleep(0.1)
            else:
                pytest.fail("앱이 실행되지 않았습니다:\n" + (tmp_path / "app.log").read_text(encoding="utf-8"))
            yield url
        finally:
            app.terminate()
            app.wait(10)


@pytest.fixture
def page(new_context, app_url):
    """시나리오마다 새 브라우저 창을 연다. page.goto("/login")처럼 경로만 입력하면 된다."""
    return new_context(base_url=app_url).new_page()
