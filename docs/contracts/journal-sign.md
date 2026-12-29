# 계약: 영업일지와 결재 서비스 (app/services/journal_service.py)

화면과 테스트가 호출하는 함수의 이름, 입력, 결과를 정한 문서입니다. 업무 규칙은 승인본(docs/approved의 영업일지관리와 결재)에 있습니다.
모든 함수는 첫 번째 입력으로 DB 연결(conn)을 받습니다. actor_emp_no는 요청한 사원의 사번입니다.
권한은 이 함수들 안에서 검사합니다. 화면에서 버튼을 숨겨도 다시 검사합니다.

## 함수
| 함수 | 요구사항 | 반환값 |
|---|---|---|
| active_customers(conn) | REQ-03 | list[dict]. 사용 중인 고객사 |
| create(conn, actor_emp_no, cust_id, title, content, now=None) | REQ-03 | SaveResult |
| my_journals(conn, actor_emp_no) | REQ-01 | list[dict] |
| team_journals(conn, actor_emp_no) | REQ-01 v2 | list[dict]. 본부장이 아니면 None |
| journal_detail(conn, journal_id, actor_emp_no) | REQ-01 | dict. 일지가 없거나 볼 수 없는 사람이면 None |
| edit(conn, journal_id, actor_emp_no, title, content, now=None) | REQ-04 | SaveResult |
| delete(conn, journal_id, actor_emp_no) | REQ-12 | SaveResult |
| submit(conn, journal_id, actor_emp_no, now=None) | REQ-05 | SignResult. 결재자도 함께 저장한다 |
| withdraw(conn, journal_id, actor_emp_no, now=None) | REQ-06 | SignResult |
| approve(conn, journal_id, actor_emp_no, now=None) | REQ-07 | SignResult |
| reject(conn, journal_id, actor_emp_no, reason=None, now=None) | REQ-08 v2 | SignResult. reason은 필수 입력, 500자까지. 비어 있으면 E-INPUT |
| sign_inbox(conn, actor_emp_no) | REQ-07 | list[dict]. 내가 결재자인 상신 상태의 일지 |
| can_edit(detail, actor_emp_no), can_delete(detail, actor_emp_no), can_submit(detail, actor_emp_no), can_withdraw(detail, actor_emp_no), can_approve(detail, actor_emp_no), can_reject(detail, actor_emp_no) | 화면용 | bool. 버튼을 보여 줄지 정할 때만 쓴다 |

`now`는 'YYYY-MM-DD HH:MM:SS' 글자입니다. 테스트에서 시각을 고정할 때만 넣습니다.
상신, 회수, 결재, 반려의 상태 규칙은 `docs/common/결재상태.md`의 표를 따르고, 코드에서는 `app/services/sign_rules.py` 한 곳에 둡니다.
화면은 서비스 모듈을 `service`라는 이름으로 가져옵니다.

## 화면에 넘기는 값의 이름
| 함수 | 이름 |
|---|---|
| active_customers | 고객사ID, 고객사명 |
| my_journals | 일지ID, 제목(없으면 "(제목 없음)"), 고객사, 상태(이름), 작성일시 |
| team_journals | 일지ID, 제목(없으면 "(제목 없음)"), 작성자, 고객사, 상태(이름), 작성일시. 신규 상태는 뺀다 |
| journal_detail | 영업일지 테이블의 컬럼 이름 + S_CUST_NM(고객사명), S_EMP_NM(작성자 이름), 상태명, 이력(목록. 한 줄: 처리, 처리자, 사유, 시각), 반려상태(bool), 최근반려사유(없으면 None) |
| sign_inbox | 일지ID, 제목(없으면 "(제목 없음)"), 작성자, 고객사, 상신일시. 먼저 상신한 순서 |

이력의 '처리'는 "신규 → 상신"처럼 이전 상태와 다음 상태의 이름을 적습니다.

## 결과
| 이름 | 항목 |
|---|---|
| SaveResult | ok, code, message, journal_id (성공했을 때만) |
| SignResult | ok, code, message, status (성공했을 때 바뀐 상태) |
| ReadError (예외) | code, message. app/services/common.py에 있다 |

message에는 승인본의 화면 문구를 그대로 넣습니다. 화면은 message를 그대로 보여 줍니다.

## 실패 코드
| code | 언제 | 처리 |
|---|---|---|
| E-INPUT | 입력이 규칙에 맞지 않음 | 아무것도 저장하지 않는다 |
| E-NOTFOUND | 일지가 없음 | |
| E-AUTH | 할 수 있는 사람이 아님 | 결과에 일지의 내용을 넣지 않는다 |
| E-STATE | 지금 상태에서 할 수 없음. 처리하는 사이에 상태가 바뀜. 상신할 때 결재자를 정할 수 없음 | 상태, 결재자, 이력이 그대로다 |
| E-SAVE | 저장하는 중에 DB 오류가 남 | 저장 전으로 되돌린다. 로그에 제목, 내용, 사유를 남기지 않는다 |
| E-READ | 조회하는 중에 DB 오류가 남 | 빈 목록을 반환하지 않고 ReadError를 발생시킨다 |

판정 순서: 입력 → 일지가 있나 → 할 수 있는 사람인가 → 지금 상태에서 할 수 있나 → (상신) 결재자 → 저장.

## 저장소 (app/repository/journal_repo.py): 서비스만 호출한다
| 함수 | 하는 일 |
|---|---|
| find_customer(conn, cust_id), list_active_customers(conn) | 고객사 하나, 사용 중인 고객사 목록 |
| next_journal_id(conn) | 'R'과 숫자 9자리 중 가장 큰 번호의 다음 |
| insert_journal(conn, journal_id, emp_no, dept_no, cust_id, title, content, now) | 신규 상태로 저장 |
| find(conn, journal_id) | 일지 하나. 고객사명과 작성자 이름을 함께 읽는다 |
| list_by_writer(conn, emp_no) | 내가 쓴 일지, 최근에 작성한 순서 |
| update_text(conn, journal_id, before, title, content, now) | 상태가 before일 때만 제목과 내용을 수정한다. 바뀐 행 수를 반환 |
| delete(conn, journal_id, before) | 상태가 before일 때만 삭제한다. 삭제한 행 수를 반환 |
| status_names(conn) | 상태 코드와 이름 |
| update_status(conn, journal_id, before, after, now, signer_emp_no=None) | 상태가 before일 때만 after로 바꾼다. 바뀐 행 수를 반환 |
| insert_sign_hist(conn, journal_id, before, after, actor, reason, now) | 결재 이력 1건 저장 |
| list_sign_hist(conn, journal_id) | 결재 이력, 처리한 순서 |
| list_waiting_for_signer(conn, signer_emp_no) | 결재할 일지, 먼저 상신한 순서 |

부서의 사원을 찾는 함수는 `app/repository/emp_repo.py`의 list_dept(conn, dept_no)입니다. 팀장인지는 `app/services/permission.py`의 is_leader(emp)로 확인합니다.
테스트는 저장 중 오류를 만들 때 이 이름들을 사용합니다. 이름을 바꾸면 테스트도 함께 바꿔야 합니다.
