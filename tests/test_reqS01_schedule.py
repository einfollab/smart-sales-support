"""REQ-S01 목록과 상세, REQ-S02 등록, REQ-S03 삭제: 일정관리의 수용 기준

기준: docs/approved/일정관리-v1.md의 REQ-S01, REQ-S02, REQ-S03
계약: docs/contracts/schedule.md
사람이 확정한 파일이다. 구현을 통과시키려고 수정하지 않는다. 변경할 때는 [TEST]를 붙여 따로 커밋한다.
"""
import importlib
import sqlite3

import pytest

from app.repository.db import connect
from app.services import schedule_service as service
from app.services.common import ReadError

NOW = "2027-01-15 09:00:00"
어제, 오늘, 내일 = "2027-01-14", "2027-01-15", "2027-01-16"


def 고장(*a, **k):
    raise sqlite3.OperationalError("테스트가 일부러 낸 오류")


def 일정을_만든다(conn, 번호, 날짜, 시각="10:00", 사원="E0001", 제목="고객사 방문"):
    conn.execute("INSERT INTO TB_SCHEDULE (C_SCHED_ID, C_EMP_NO, D_SCHED_DT, C_START_TM, S_TITLE, D_INST_DT)"
                 " VALUES (?, ?, ?, ?, ?, ?)", (번호, 사원, 날짜, 시각, 제목, NOW))
    return 번호


def 저장된_일정(db_path):
    c = connect(db_path)
    try:
        return [dict(r) for r in c.execute("SELECT * FROM TB_SCHEDULE ORDER BY C_SCHED_ID")]
    finally:
        c.close()


def test_AC_S01_1_오늘과_그_뒤의_내_일정만_빠른_순서로_나온다(conn):
    일정을_만든다(conn, "S000000001", 어제)
    c = 일정을_만든다(conn, "S000000002", 내일)
    b = 일정을_만든다(conn, "S000000003", 오늘, "15:00")
    a = 일정을_만든다(conn, "S000000004", 오늘, "08:00")
    일정을_만든다(conn, "S000000005", 오늘, 사원="E0002")
    rows = service.my_schedules(conn, "E0001", now=NOW)
    assert [r["일정ID"] for r in rows] == [a, b, c]
    assert rows[0] == {"일정ID": a, "날짜": 오늘, "시각": "08:00", "제목": "고객사 방문"}


def test_AC_S01_2_앞으로_할_일정이_없으면_빈_목록이다(conn):
    일정을_만든다(conn, "S000000001", 어제)
    assert service.my_schedules(conn, "E0001", now=NOW) == []


def test_AC_S01_3_조회에_실패하면_빈_목록이_아니라_오류로_알린다(conn, monkeypatch):
    monkeypatch.setattr(importlib.import_module("app.repository.schedule_repo"), "list_from", 고장)
    with pytest.raises(ReadError) as e:
        service.my_schedules(conn, "E0001", now=NOW)
    assert (e.value.code, e.value.message) == ("E-READ", "일정을 불러오지 못했습니다. 잠시 후 다시 시도해 주십시오.")


@pytest.mark.parametrize("요청자", ["E0002", "E0010", "E0030"], ids=["다른_사원", "팀장", "본부장"])
def test_AC_S01_4_다른_사람은_상세를_볼_수_없다(conn, 요청자):
    일정을_만든다(conn, "S000000001", 내일)
    assert service.schedule_detail(conn, "S000000001", "E0001")["S_TITLE"] == "고객사 방문"
    assert service.schedule_detail(conn, "S000000001", 요청자) is None


def test_AC_S02_1_내_일정으로_저장된다(conn, db_path):
    r = service.create_schedule(conn, "E0001", 내일, "09:30", " 고객사 방문 ", now=NOW)
    assert r.ok and r.message == "일정을 등록했습니다." and r.sched_id == "S000000001"
    row, = 저장된_일정(db_path)
    assert (row["C_EMP_NO"], row["D_SCHED_DT"], row["C_START_TM"], row["S_TITLE"]) == ("E0001", 내일, "09:30", "고객사 방문")


@pytest.mark.parametrize("날짜, 시각, 제목", [("", "09:30", "방문"), (내일, "", "방문"), (내일, "09:30", "  "),
                                       (내일, "09:30", "가" * 101)])
def test_AC_S02_2_비어_있거나_101자이면_거부된다(conn, db_path, 날짜, 시각, 제목):
    r = service.create_schedule(conn, "E0001", 날짜, 시각, 제목, now=NOW)
    assert (r.code, r.message) == ("E-INPUT", "날짜, 시각, 제목을 입력해 주십시오. 제목은 100자까지입니다.")
    assert 저장된_일정(db_path) == []


@pytest.mark.parametrize("날짜, 시각", [("2027-02-30", "09:30"), ("2027/01/16", "09:30"), (내일, "25:00"), (내일, "9:30")])
def test_AC_S02_3_없는_날짜나_다른_형식은_거부된다(conn, db_path, 날짜, 시각):
    r = service.create_schedule(conn, "E0001", 날짜, 시각, "방문", now=NOW)
    assert (r.code, r.message) == ("E-INPUT", "날짜는 2027-01-15, 시각은 09:30처럼 입력해 주십시오.")
    assert 저장된_일정(db_path) == []


def test_AC_S02_4_지난_날짜는_거부되고_오늘은_된다(conn, db_path):
    r = service.create_schedule(conn, "E0001", 어제, "09:30", "방문", now=NOW)
    assert (r.code, r.message) == ("E-INPUT", "지난 날짜에는 일정을 등록할 수 없습니다.")
    assert service.create_schedule(conn, "E0001", 오늘, "09:30", "방문", now=NOW).ok
    assert len(저장된_일정(db_path)) == 1


def test_AC_S02_5_같은_시각에는_한_사람이_하나만_등록한다(conn, db_path):
    일정을_만든다(conn, "S000000001", 내일)
    r = service.create_schedule(conn, "E0001", 내일, "10:00", "회의", now=NOW)
    assert (r.code, r.message) == ("E-INPUT", "같은 시각에 등록한 일정이 있습니다.")
    assert service.create_schedule(conn, "E0002", 내일, "10:00", "회의", now=NOW).ok
    assert len(저장된_일정(db_path)) == 2


def test_AC_S03_1_내_일정을_삭제한다(conn, db_path):
    일정을_만든다(conn, "S000000001", 내일)
    r = service.delete_schedule(conn, "S000000001", "E0001")
    assert r.ok and r.message == "일정을 삭제했습니다." and 저장된_일정(db_path) == []


@pytest.mark.parametrize("요청자", ["E0002", "E0010"], ids=["다른_사원", "팀장"])
def test_AC_S03_2_다른_사람의_일정은_없는_일정처럼_안내한다(conn, db_path, 요청자):
    일정을_만든다(conn, "S000000001", 내일)
    r = service.delete_schedule(conn, "S000000001", 요청자)
    assert (r.code, r.message) == ("E-NOTFOUND", "일정을 찾을 수 없습니다.")
    assert len(저장된_일정(db_path)) == 1
