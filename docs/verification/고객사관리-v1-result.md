# 고객사관리 v1 검증 결과

기준: docs/approved/고객사관리-v1.md

| 기능 | 명령 | 결과 |
|---|---|---|
| REQ-C02 고객사 등록 | `pytest tests/test_reqC02_create.py` | 22 passed, 0 failed |
| REQ-C01 고객사 목록과 상세 | `pytest tests/test_reqC01_list.py` | 17 passed, 0 failed |
| REQ-C03 고객사 수정과 사용 중지 | `pytest tests/test_reqC03_update.py` | 7 passed, 0 failed |
| REQ-C03 고객사 수정과 사용 중지 | `pytest tests/test_reqC03_journal.py` | 2 passed, 0 failed |
| REQ-C05 고객사 삭제 | `pytest tests/test_reqC05_delete.py` | 8 passed, 0 failed |

강사가 시작 지점을 만들 때 실행한 결과입니다. 브라우저로 직접 확인하는 검사는 미실행입니다.
