# 계약: 일정관리 서비스 (app/services/schedule_service.py)

화면과 테스트가 호출하는 함수의 이름, 입력, 결과를 정한 문서입니다. 업무 규칙은 승인본(docs/approved의 일정관리)에 있습니다.
모든 함수는 첫 번째 입력으로 DB 연결(conn)을 받습니다. actor_emp_no는 요청한 사원의 사번입니다.

## 함수
| 함수 | 요구사항 | 반환값 |
|---|---|---|
| my_schedules(conn, actor_emp_no, now=None) | REQ-S01 | list[dict]. 일정ID, 날짜, 시각, 제목 |
| schedule_detail(conn, sched_id, actor_emp_no) | REQ-S01 | dict. 일정 테이블의 컬럼 이름. 없거나 다른 사람의 일정이면 None |
| create_schedule(conn, actor_emp_no, date, time, title, now=None) | REQ-S02 | ScheduleResult |
| delete_schedule(conn, sched_id, actor_emp_no) | REQ-S03 | ScheduleResult |

`now`는 'YYYY-MM-DD HH:MM:SS' 글자이고 앞의 10자리가 오늘 날짜입니다. 테스트에서 오늘을 고정할 때만 넣습니다.
주소는 `/schedules/`, `/schedules/new`, `/schedules/(일정 ID)`, `/schedules/(일정 ID)/delete`입니다. 등록 화면의 입력란 이름은 date, time, title입니다.
저장소는 app/repository/schedule_repo.py에 만들고, 목록을 읽는 함수의 이름은 list_from으로 합니다. 일정 ID는 'S' 뒤에 숫자 9자리를 붙입니다. 등록에 성공하면 목록으로 이동합니다.

## 결과와 실패 코드
ScheduleResult는 ok, code, message, sched_id(성공했을 때만)입니다. message에는 승인본의 화면 문구를 그대로 넣습니다.

| code | 언제 |
|---|---|
| E-INPUT | 입력이 규칙에 맞지 않음. 같은 시각에 내 일정이 있음 |
| E-NOTFOUND | 일정이 없거나 다른 사람의 일정임 |
| E-SAVE | 저장하는 중에 DB 오류가 남. "저장하지 못했습니다. 잠시 후 다시 시도해 주십시오." |
| E-READ | 조회하는 중에 DB 오류가 남. 빈 목록을 반환하지 않고 ReadError를 발생시킨다 |

등록의 판정 순서: 비어 있거나 길이를 넘음 → 형식 → 지난 날짜 → 같은 시각 → 저장.
