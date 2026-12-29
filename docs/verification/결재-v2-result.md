# 결재 v2 검증 결과

기준: docs/approved/결재-v2.md

| 기능 | 명령 | 결과 |
|---|---|---|
| REQ-05 영업일지 상신 | `pytest tests/test_req05_submit.py` | 19 passed, 0 failed |
| REQ-06 영업일지 회수 | `pytest tests/test_req06_withdraw.py` | 6 passed, 0 failed |
| REQ-07 영업일지 결재와 결재 대기 목록 | `pytest tests/test_req07_approve.py` | 14 passed, 0 failed |
| REQ-08 영업일지 반려 | `pytest tests/test_req08_reject.py` | 22 passed, 0 failed |

강사가 시작 지점을 만들 때 실행한 결과입니다. 브라우저로 직접 확인하는 검사는 섹션 16의 화면 테스트를 봅니다.
