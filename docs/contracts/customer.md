# 계약: 고객사관리 서비스 (app/services/customer_service.py)

화면과 테스트가 호출하는 함수의 이름, 입력, 결과를 정한 문서입니다. 업무 규칙은 승인본(docs/approved의 고객사관리)에 있습니다.
모든 함수는 첫 번째 입력으로 DB 연결(conn)을 받습니다. actor_emp_no는 요청한 사원의 사번입니다.
권한은 이 함수들 안에서 검사합니다. 화면에서 버튼을 숨겨도 다시 검사합니다.

## 함수
| 함수 | 요구사항 | 반환값 |
|---|---|---|
| customers(conn, actor_emp_no, keyword="", active_yn=None) | REQ-C01 | list[dict]. active_yn은 None(전체), "Y", "N". 다른 값이면 ReadError(E-INPUT, "사용 여부를 선택해 주십시오.") |
| customer_detail(conn, cust_id, actor_emp_no) | REQ-C01 | dict. 없는 고객사이면 None |
| create_customer(conn, actor_emp_no, name, biz_reg_no, busi_area=None, addr=None, now=None) | REQ-C02 | CustSaveResult |
| update_customer(conn, cust_id, actor_emp_no, name, busi_area, addr, active_yn, now=None) | REQ-C03 | CustSaveResult |
| delete_customer(conn, cust_id, actor_emp_no) | REQ-C05 | CustSaveResult |
| can_manage(user) | 화면용 | bool. 등록, 수정, 삭제 버튼을 보여 줄지 정한다 |

`now`는 'YYYY-MM-DD HH:MM:SS' 글자입니다. 테스트에서 시각을 고정할 때만 넣습니다.
화면 `/customers/new`의 입력란 이름은 name, biz_no, area, addr입니다. 수정하는 칸은 name, area, addr, active입니다.
화면은 서비스 모듈을 `service`라는 이름으로 가져옵니다.

## 화면에 넘기는 값의 이름
| 함수 | 이름 |
|---|---|
| customers | 고객사ID, 고객사명, 사업자등록번호, 업종, 사용("사용 중" 또는 "사용 중지"). 값이 없으면 "" |
| customer_detail | 고객사 테이블의 컬럼 이름(C_CUST_ID, S_CUST_NM, C_BIZ_REG_NO, S_CUST_BUSI_AREA, S_CUST_ADDR, C_ACTIVE_YN) + 사용 |

## 결과
| 이름 | 항목 |
|---|---|
| CustSaveResult | ok, code, message, cust_id (성공했을 때만) |
| ReadError (예외) | code, message. app/services/common.py에 있고 영업일지와 함께 쓴다 |

message에는 승인본의 화면 문구를 그대로 넣습니다. 화면은 message를 그대로 보여 줍니다.

## 실패 코드
| code | 언제 | 처리 |
|---|---|---|
| E-INPUT | 입력이 규칙에 맞지 않거나 사업자등록번호가 중복됨 | 아무것도 저장하지 않는다 |
| E-NOTFOUND | 고객사가 없음 | |
| E-AUTH | 등록, 수정, 삭제를 요청한 사람이 재직 중인 팀장이 아님. 조회를 요청한 사람이 없거나 퇴사함 | |
| E-STATE | 영업일지가 있는 고객사를 삭제하려고 함 | 삭제하지 않는다 |
| E-SAVE | 저장하는 중에 DB 오류가 남 | 저장 전으로 되돌린다. 로그에 고객사명을 남기지 않는다 |
| E-READ | 조회하는 중에 DB 오류가 남 | 빈 목록을 반환하지 않고 ReadError를 발생시킨다 |

판정 순서: 요청한 사람 → 입력 → 대상이 있나 → 중복 또는 영업일지 → 저장.
같은 사업자등록번호를 두 사람이 동시에 등록하면 유일 인덱스가 하나를 막는다. 막힌 요청은 E-INPUT "이미 등록된 사업자등록번호입니다."로 답한다.

## 저장소 (app/repository/cust_repo.py): 서비스만 호출한다
| 함수 | 하는 일 |
|---|---|
| search(conn, keyword, active_yn) | 이름의 일부와 사용 여부로 찾은 고객사. 고객사명 순서 |
| find(conn, cust_id) | 고객사 하나 |
| find_by_biz_reg_no(conn, biz_reg_no) | 사업자등록번호가 같은 고객사 |
| next_cust_id(conn) | 'C'와 숫자 5자리 중 가장 큰 번호의 다음 |
| insert(conn, cust_id, name, biz_reg_no, busi_area, addr, now) | 등록 |
| update(conn, cust_id, name, busi_area, addr, active_yn, now) | 수정. 바뀐 행 수를 반환 |
| count_journals(conn, cust_id) | 이 고객사로 쓴 영업일지 수 |
| delete(conn, cust_id) | 삭제. 삭제한 행 수를 반환 |

테스트는 저장 중 오류를 만들 때 이 이름들을 사용합니다. 이름을 바꾸면 테스트도 함께 바꿔야 합니다.
