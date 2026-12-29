# 테이블 설계: 고객사, 영업일지, 결재 이력

실습 11-2의 초안을 검토해 확정한 설계입니다. 테이블은 `db/migrations/V003__journal.sql`에서 만듭니다.

## 1. 테이블
| 테이블 | 의미 | 만드는 파일 |
|---|---|---|
| TB_EMP | 사원. 실제로는 인사시스템에서 받고, 실습에서는 가상 데이터를 쓴다 | V001 |
| TB_DEPT | 부서. 팀이면 상위 본부가 적혀 있다. 인사시스템에서 받는다 | V004 |
| TB_GRP_CODE, TB_SPEC_CODE | 공통코드 | V001, V002 |
| TB_CUST_INFO | 고객사 | V003 |
| TB_BUSI_REPT | 영업일지 | V003 |
| TB_SIGN_HIST | 결재 이력 | V003 |
| TB_NOTICE | 공지 | V005 |
| TB_SCHEDULE | 일정 | V005 |

## 2. TB_CUST_INFO 고객사
| 컬럼 | 타입 | 필수 | 의미 | 근거 |
|---|---|---|---|---|
| C_CUST_ID | CHAR(6) | ○ | 고객사 ID. 기본키 | |
| S_CUST_NM | VARCHAR(100) | ○ | 고객사명 | REQ-C02 |
| C_BIZ_REG_NO | CHAR(10) | | 사업자등록번호. 숫자 10자리, 중복 금지 | REQ-C02 |
| S_CUST_BUSI_AREA | VARCHAR(50) | | 업종 | REQ-C02 |
| S_CUST_ADDR | VARCHAR(200) | | 주소 | REQ-C02 |
| C_ACTIVE_YN | CHAR(1) | ○ | 사용 여부. Y 또는 N, 기본값 Y | REQ-C03 |
| D_INST_DT | TIMESTAMP | | 등록일시 | REQ-C02 |
| D_UPD_DT | TIMESTAMP | | 수정일시 | REQ-C03 |

사업자등록번호는 새로 등록할 때 서비스에서 필수로 검사합니다. 이전 시스템에서 옮긴 고객사는 번호를 모를 수 있어 테이블에서는 비워 둘 수 있게 했습니다.

## 3. TB_BUSI_REPT 영업일지
| 컬럼 | 타입 | 필수 | 의미 | 근거 |
|---|---|---|---|---|
| C_BUSI_REPT_ID | CHAR(10) | ○ | 일지 ID. 기본키 | |
| C_INST_EMP_NO | CHAR(5) | ○ | 작성자. TB_EMP를 참조 | REQ-03 |
| C_DEPT_NO | CHAR(5) | ○ | 작성할 때의 부서 | CHK-06 |
| C_CUST_ID | CHAR(6) | ○ | 고객사. TB_CUST_INFO를 참조 | REQ-03, REQ-C05 |
| S_TITLE | VARCHAR(200) | | 제목. 선택 입력 | CHK-02 |
| S_BUSI_REPT | VARCHAR(4000) | ○ | 내용 | REQ-03 |
| C_SIGN_STAT_CD | CHAR(3) | ○ | 결재 상태. 010~050, 기본값 010 | 결재상태.md |
| C_SIGNER_EMP_NO | CHAR(5) | | 결재자. 상신할 때 저장하므로 그 전에는 비어 있다 | CHK-03 |
| D_INST_DT | TIMESTAMP | ○ | 작성일시 | REQ-03 |
| D_UPD_DT | TIMESTAMP | | 수정하거나 상태를 바꾼 일시 | REQ-04 |

방문 위치와 시작·종료 시각은 CHK-09가 결정되지 않아 만들지 않습니다.

## 4. TB_SIGN_HIST 결재 이력
| 컬럼 | 타입 | 필수 | 의미 | 근거 |
|---|---|---|---|---|
| C_SIGN_HIST_ID | CHAR(10) | ○ | 이력 ID. 기본키 | |
| C_BUSI_REPT_ID | CHAR(10) | ○ | 영업일지. TB_BUSI_REPT를 참조 | |
| C_BEFORE_STAT_CD | CHAR(3) | ○ | 바뀌기 전 상태 | 결재상태.md |
| C_AFTER_STAT_CD | CHAR(3) | ○ | 바뀐 뒤 상태 | 결재상태.md |
| C_ACT_EMP_NO | CHAR(5) | ○ | 처리한 사람 | REQ-05~08 |
| S_REASON | VARCHAR(1000) | | 반려 사유 | REQ-08 |
| D_ACT_DT | TIMESTAMP | ○ | 처리일시 | REQ-05~08 |

상태가 바뀔 때마다 한 건을 저장합니다. 보관 기간은 정하지 않았습니다(CHK-07).

## 5. 인덱스
| 이름 | 컬럼 | 용도 |
|---|---|---|
| IX_TB_CUST_INFO_1 (유일) | C_BIZ_REG_NO | 사업자등록번호 중복 막기 |
| IX_TB_BUSI_REPT_1 | C_INST_EMP_NO, D_INST_DT | 내 영업일지 목록 |
| IX_TB_BUSI_REPT_2 | C_SIGNER_EMP_NO, C_SIGN_STAT_CD | 결재 대기 목록 |
| IX_TB_SIGN_HIST_1 | C_BUSI_REPT_ID, D_ACT_DT | 일지의 결재 이력 |

## 6. 설계 판단
| 판단 | 이유 |
|---|---|
| 작성할 때의 부서를 일지에 저장한다 | 사원이 부서를 옮겨도 전에 쓴 일지의 부서와 결재자가 바뀌지 않는다 (CHK-06) |
| 결재자를 일지에 저장한다 | 상신한 뒤에 팀장이 바뀌어도 그 일지의 결재자는 그대로다 (CHK-03) |
| 반려 사유는 일지에 저장하지 않고 결재 이력에 저장한다 | 여러 번 반려하면 사유도 여러 개다 |
| 본부장은 사원 테이블의 C_HEAD_YN으로 구분한다 | 본부장은 팀장이 아니다. 팀장 여부(C_LEADER_YN)와 섞으면 팀장이 하는 일까지 할 수 있게 된다 |
| 고객사에 사용 여부를 둔다 | 영업일지가 있는 고객사는 삭제하지 않고 사용 중지로 바꾼다 (CHK-05) |

## 7. SQLite에서 주의할 점
| 내용 | 처리 |
|---|---|
| VARCHAR(200)이라고 적어도 SQLite는 길이를 검사하지 않는다 | 입력 길이는 서비스에서 검사한다 |
| 외래키는 연결할 때마다 켜야 한다 | app/repository/db.py에서 `PRAGMA foreign_keys = ON`을 실행한다 |
| 날짜 타입이 없다 | 'YYYY-MM-DD HH:MM:SS' 글자로 저장한다 |

이름 규칙은 `python db/check_naming.py`로 검사합니다.

## 8. 공지사항과 일정
두 메뉴를 동시에 만들 수 있게 테이블을 먼저 확정했습니다. 서로 참조하지 않습니다.

### TB_NOTICE 공지
| 컬럼 | 타입 | 필수 | 의미 | 근거 |
|---|---|---|---|---|
| C_NOTICE_ID | CHAR(10) | ○ | 공지 ID. 기본키 | |
| S_TITLE | VARCHAR(100) | ○ | 제목 | REQ-N02 |
| S_NOTICE | VARCHAR(2000) | ○ | 내용 | REQ-N02 |
| C_INST_EMP_NO | CHAR(5) | ○ | 등록한 사람. TB_EMP를 참조 | REQ-N02, REQ-N03 |
| D_INST_DT | TIMESTAMP | ○ | 등록일시 | REQ-N02 |

### TB_SCHEDULE 일정
| 컬럼 | 타입 | 필수 | 의미 | 근거 |
|---|---|---|---|---|
| C_SCHED_ID | CHAR(10) | ○ | 일정 ID. 기본키 | |
| C_EMP_NO | CHAR(5) | ○ | 일정의 주인. TB_EMP를 참조 | REQ-S01 |
| D_SCHED_DT | DATE | ○ | 날짜. 'YYYY-MM-DD' 글자 | REQ-S02 |
| C_START_TM | CHAR(5) | ○ | 시작 시각. 'HH:MM' 글자 | REQ-S02 |
| S_TITLE | VARCHAR(100) | ○ | 제목 | REQ-S02 |
| D_INST_DT | TIMESTAMP | ○ | 등록일시 | |

유일 인덱스 IX_TB_SCHEDULE_1(C_EMP_NO, D_SCHED_DT, C_START_TM)이 한 사람이 같은 시각에 일정을 두 개 등록하는 것을 막습니다.
