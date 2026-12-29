# 계약: 공지사항 서비스 (app/services/notice_service.py)

화면과 테스트가 호출하는 함수의 이름, 입력, 결과를 정한 문서입니다. 업무 규칙은 승인본(docs/approved의 공지사항)에 있습니다.
모든 함수는 첫 번째 입력으로 DB 연결(conn)을 받습니다. actor_emp_no는 요청한 사원의 사번입니다.

## 함수
| 함수 | 요구사항 | 반환값 |
|---|---|---|
| notices(conn, actor_emp_no) | REQ-N01 | list[dict]. 공지ID, 제목, 작성자, 등록일시 |
| notice_detail(conn, notice_id, actor_emp_no) | REQ-N01 | dict. 공지 테이블의 컬럼 이름 + S_EMP_NM(작성자 이름). 없으면 None |
| create_notice(conn, actor_emp_no, title, content, now=None) | REQ-N02 | NoticeResult |
| delete_notice(conn, notice_id, actor_emp_no) | REQ-N03 | NoticeResult |
| can_create(user) | 화면용 | bool. 등록 버튼을 보여 줄지 정한다 |

`now`는 'YYYY-MM-DD HH:MM:SS' 글자입니다. 테스트에서 시각을 고정할 때만 넣습니다.
주소는 `/notices/`, `/notices/new`, `/notices/(공지 ID)`, `/notices/(공지 ID)/delete`입니다. 등록 화면의 입력란 이름은 title, content입니다.
저장소는 app/repository/notice_repo.py에 만들고, 목록을 읽는 함수의 이름은 list_all로 합니다. 공지 ID는 'N' 뒤에 숫자 9자리를 붙입니다.

## 결과와 실패 코드
NoticeResult는 ok, code, message, notice_id(성공했을 때만)입니다. message에는 승인본의 화면 문구를 그대로 넣습니다.

| code | 언제 |
|---|---|
| E-AUTH | 등록하거나 삭제할 수 있는 사람이 아님. 조회를 요청한 사람이 없거나 퇴사함(ReadError) |
| E-INPUT | 입력이 규칙에 맞지 않음 |
| E-NOTFOUND | 공지가 없음 |
| E-SAVE | 저장하는 중에 DB 오류가 남. "저장하지 못했습니다. 잠시 후 다시 시도해 주십시오." |
| E-READ | 조회하는 중에 DB 오류가 남. 빈 목록을 반환하지 않고 ReadError를 발생시킨다 |

등록의 판정 순서: 요청한 사람 → 입력 → 저장. 삭제의 판정 순서: 공지가 있나 → 등록한 사람인가 → 삭제.
