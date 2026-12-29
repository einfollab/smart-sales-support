# 테이블 정의서 (생성 시안)

> `python scripts/gen_table_doc.py` 가 실제 DB 를 읽어 만든 **시안**이다. 손으로 수정하지 않는다: 틀린 곳은 마이그레이션·design.md·생성기를 수정하고 다시 만든다.
> DB 가 알려 주는 것(타입·NULL·기본값·키·CHECK)만 적었다. 업무 의미·보관 기간·개인정보 여부는 사람이 확인한다.

## 출처
- DB: 빈 임시 DB 에 `db/migrations` 를 처음부터 적용 (데모 데이터 없음)
- 적용 기록: V001 V001__org_and_codes.sql (80964e8be626b6bd), V002 V002__sign_status_codes.sql (bc11f479a019e74c), V003 V003__journal.sql (33779daa056b0c12), V004 V004__dept_head.sql (54d9d8c8d1ff5437)
- 마이그레이션 파일을 마지막으로 바꾼 커밋: (커밋 없음)
- 한글 이름: `docs/design.md` (마지막으로 바꾼 커밋: (커밋 없음))

| 작성 | 검토 | 승인 |
|---|---|---|
| (사람이 확인한 뒤) | | |

## 표 목록
| 표 | 한글 이름 | 칸 수 | PK | FK 수 | 인덱스 수 |
|---|---|---|---|---|---|
| TB_BUSI_REPT | 영업일지 | 10 | C_BUSI_REPT_ID | 3 | 2 |
| TB_CUST_INFO | 고객사 | 8 | C_CUST_ID | 0 | 1 |
| TB_DEPT | 부서 | 3 | C_DEPT_NO | 1 | 0 |
| TB_EMP | 사원 | 6 | C_EMP_NO | 0 | 0 |
| TB_GRP_CODE | (이름 없음: design.md 확인) | 2 | C_GROUP_CD | 0 | 0 |
| TB_SIGN_HIST | 결재 이력 | 7 | C_SIGN_HIST_ID | 2 | 1 |
| TB_SPEC_CODE | (이름 없음: design.md 확인) | 4 | C_GROUP_CD, C_SPEC_CD | 1 | 0 |

## TB_BUSI_REPT 영업일지
PK 이름: PK_TB_BUSI_REPT

| 순번 | 칸 | 한글 이름 | 타입 | NULL | 기본값 | PK | FK (→ 표.칸) | CHECK |
|---|---|---|---|---|---|---|---|---|
| 1 | C_BUSI_REPT_ID | 일지 ID | CHAR(10) | NOT NULL |  | 1 |  | `length(C_BUSI_REPT_ID) = 10` |
| 2 | C_INST_EMP_NO | 작성자 | CHAR(5) | NOT NULL |  |  | TB_EMP.C_EMP_NO (FK_TB_BUSI_REPT_1) |  |
| 3 | C_DEPT_NO | 작성할 때의 부서 | CHAR(5) | NOT NULL |  |  |  | `length(C_DEPT_NO) = 5` |
| 4 | C_CUST_ID | 고객사 | CHAR(6) | NOT NULL |  |  | TB_CUST_INFO.C_CUST_ID (FK_TB_BUSI_REPT_2) |  |
| 5 | S_TITLE | 제목 | VARCHAR(200) | 허용 |  |  |  |  |
| 6 | S_BUSI_REPT | 내용 | VARCHAR(4000) | NOT NULL |  |  |  |  |
| 7 | C_SIGN_STAT_CD | 결재 상태 | CHAR(3) | NOT NULL | '010' |  |  | `C_SIGN_STAT_CD IN ('010', '020', '030', '040', '050')` |
| 8 | C_SIGNER_EMP_NO | 결재자 | CHAR(5) | 허용 |  |  | TB_EMP.C_EMP_NO (FK_TB_BUSI_REPT_3) |  |
| 9 | D_INST_DT | 작성일시 | TIMESTAMP | NOT NULL |  |  |  |  |
| 10 | D_UPD_DT | 수정하거나 상태를 바꾼 일시 | TIMESTAMP | 허용 |  |  |  |  |

| 인덱스 | 컬럼 | 유일 | 종류 |
|---|---|---|---|
| IX_TB_BUSI_REPT_1 | C_INST_EMP_NO, D_INST_DT |  | 인덱스 |
| IX_TB_BUSI_REPT_2 | C_SIGNER_EMP_NO, C_SIGN_STAT_CD |  | 인덱스 |
| sqlite_autoindex_TB_BUSI_REPT_1 | C_BUSI_REPT_ID | 유일 | PK |

## TB_CUST_INFO 고객사
PK 이름: PK_TB_CUST_INFO

| 순번 | 칸 | 한글 이름 | 타입 | NULL | 기본값 | PK | FK (→ 표.칸) | CHECK |
|---|---|---|---|---|---|---|---|---|
| 1 | C_CUST_ID | 고객사 ID | CHAR(6) | NOT NULL |  | 1 |  | `length(C_CUST_ID) = 6` |
| 2 | S_CUST_NM | 고객사명 | VARCHAR(100) | NOT NULL |  |  |  |  |
| 3 | C_BIZ_REG_NO | 사업자등록번호 | CHAR(10) | 허용 |  |  |  | `C_BIZ_REG_NO IS NULL OR (length(C_BIZ_REG_NO) = 10 AND C_BIZ_REG_NO NOT GLOB '*[^0-9]*')` |
| 4 | S_CUST_BUSI_AREA | 업종 | VARCHAR(50) | 허용 |  |  |  |  |
| 5 | S_CUST_ADDR | 주소 | VARCHAR(200) | 허용 |  |  |  |  |
| 6 | C_ACTIVE_YN | 사용 여부 | CHAR(1) | NOT NULL | 'Y' |  |  | `C_ACTIVE_YN IN ('Y', 'N')` |
| 7 | D_INST_DT | 등록일시 | TIMESTAMP | 허용 |  |  |  |  |
| 8 | D_UPD_DT | 수정일시 | TIMESTAMP | 허용 |  |  |  |  |

| 인덱스 | 컬럼 | 유일 | 종류 |
|---|---|---|---|
| IX_TB_CUST_INFO_1 | C_BIZ_REG_NO | 유일 | 인덱스 |
| sqlite_autoindex_TB_CUST_INFO_1 | C_CUST_ID | 유일 | PK |

## TB_DEPT 부서
PK 이름: PK_TB_DEPT

| 순번 | 칸 | 한글 이름 | 타입 | NULL | 기본값 | PK | FK (→ 표.칸) | CHECK |
|---|---|---|---|---|---|---|---|---|
| 1 | C_DEPT_NO | (이름 없음: design.md 확인) | CHAR(5) | NOT NULL |  | 1 |  | `length(C_DEPT_NO) = 5` |
| 2 | S_DEPT_NM | (이름 없음: design.md 확인) | VARCHAR(50) | NOT NULL |  |  |  |  |
| 3 | C_UP_DEPT_NO | (이름 없음: design.md 확인) | CHAR(5) | 허용 |  |  | TB_DEPT.C_DEPT_NO (FK_TB_DEPT_1) |  |

| 인덱스 | 컬럼 | 유일 | 종류 |
|---|---|---|---|
| sqlite_autoindex_TB_DEPT_1 | C_DEPT_NO | 유일 | PK |

## TB_EMP 사원
PK 이름: PK_TB_EMP

| 순번 | 칸 | 한글 이름 | 타입 | NULL | 기본값 | PK | FK (→ 표.칸) | CHECK |
|---|---|---|---|---|---|---|---|---|
| 1 | C_EMP_NO | (이름 없음: design.md 확인) | CHAR(5) | NOT NULL |  | 1 |  | `length(C_EMP_NO) = 5` |
| 2 | S_EMP_NM | (이름 없음: design.md 확인) | VARCHAR(50) | NOT NULL |  |  |  |  |
| 3 | C_DEPT_NO | (이름 없음: design.md 확인) | CHAR(5) | NOT NULL |  |  |  | `length(C_DEPT_NO) = 5` |
| 4 | C_LEADER_YN | (이름 없음: design.md 확인) | CHAR(1) | NOT NULL | 'N' |  |  | `C_LEADER_YN IN ('Y', 'N')` |
| 5 | C_ACTIVE_YN | (이름 없음: design.md 확인) | CHAR(1) | NOT NULL | 'Y' |  |  | `C_ACTIVE_YN IN ('Y', 'N')` |
| 6 | C_HEAD_YN | (이름 없음: design.md 확인) | CHAR(1) | NOT NULL | 'N' |  |  | `C_HEAD_YN IN ('Y', 'N')` |

| 인덱스 | 컬럼 | 유일 | 종류 |
|---|---|---|---|
| sqlite_autoindex_TB_EMP_1 | C_EMP_NO | 유일 | PK |

## TB_GRP_CODE (이름 없음: design.md 확인)
PK 이름: PK_TB_GRP_CODE

| 순번 | 칸 | 한글 이름 | 타입 | NULL | 기본값 | PK | FK (→ 표.칸) | CHECK |
|---|---|---|---|---|---|---|---|---|
| 1 | C_GROUP_CD | (이름 없음: design.md 확인) | CHAR(4) | NOT NULL |  | 1 |  | `length(C_GROUP_CD) = 4` |
| 2 | S_GROUP_NM | (이름 없음: design.md 확인) | VARCHAR(50) | NOT NULL |  |  |  |  |

| 인덱스 | 컬럼 | 유일 | 종류 |
|---|---|---|---|
| sqlite_autoindex_TB_GRP_CODE_1 | C_GROUP_CD | 유일 | PK |

## TB_SIGN_HIST 결재 이력
PK 이름: PK_TB_SIGN_HIST

| 순번 | 칸 | 한글 이름 | 타입 | NULL | 기본값 | PK | FK (→ 표.칸) | CHECK |
|---|---|---|---|---|---|---|---|---|
| 1 | C_SIGN_HIST_ID | 이력 ID | CHAR(10) | NOT NULL |  | 1 |  | `length(C_SIGN_HIST_ID) = 10` |
| 2 | C_BUSI_REPT_ID | 영업일지 | CHAR(10) | NOT NULL |  |  | TB_BUSI_REPT.C_BUSI_REPT_ID (FK_TB_SIGN_HIST_1) |  |
| 3 | C_BEFORE_STAT_CD | 바뀌기 전 상태 | CHAR(3) | NOT NULL |  |  |  | `C_BEFORE_STAT_CD IN ('010', '020', '030', '040', '050')` |
| 4 | C_AFTER_STAT_CD | 바뀐 뒤 상태 | CHAR(3) | NOT NULL |  |  |  | `C_AFTER_STAT_CD IN ('010', '020', '030', '040', '050')` |
| 5 | C_ACT_EMP_NO | 처리한 사람 | CHAR(5) | NOT NULL |  |  | TB_EMP.C_EMP_NO (FK_TB_SIGN_HIST_2) |  |
| 6 | S_REASON | 반려 사유 | VARCHAR(1000) | 허용 |  |  |  |  |
| 7 | D_ACT_DT | 처리일시 | TIMESTAMP | NOT NULL |  |  |  |  |

| 인덱스 | 컬럼 | 유일 | 종류 |
|---|---|---|---|
| IX_TB_SIGN_HIST_1 | C_BUSI_REPT_ID, D_ACT_DT |  | 인덱스 |
| sqlite_autoindex_TB_SIGN_HIST_1 | C_SIGN_HIST_ID | 유일 | PK |

## TB_SPEC_CODE (이름 없음: design.md 확인)
PK 이름: PK_TB_SPEC_CODE

| 순번 | 칸 | 한글 이름 | 타입 | NULL | 기본값 | PK | FK (→ 표.칸) | CHECK |
|---|---|---|---|---|---|---|---|---|
| 1 | C_GROUP_CD | (이름 없음: design.md 확인) | CHAR(4) | NOT NULL |  | 1 | TB_GRP_CODE.C_GROUP_CD (FK_TB_SPEC_CODE_1) |  |
| 2 | C_SPEC_CD | (이름 없음: design.md 확인) | CHAR(3) | NOT NULL |  | 2 |  | `length(C_SPEC_CD) = 3` |
| 3 | S_CODE_NM | (이름 없음: design.md 확인) | VARCHAR(50) | NOT NULL |  |  |  |  |
| 4 | N_SORT_ORD | (이름 없음: design.md 확인) | INTEGER | NOT NULL | 0 |  |  |  |

| 인덱스 | 컬럼 | 유일 | 종류 |
|---|---|---|---|
| sqlite_autoindex_TB_SPEC_CODE_1 | C_GROUP_CD, C_SPEC_CD | 유일 | PK |

## 확인할 것
- design.md 에서 한글 이름을 찾지 못한 컬럼 15개: design.md 에 컬럼 표가 없거나 '의미' 열이 없다. 추측해서 채우지 말고 design.md 를 보완할지 정한다:
  - TB_DEPT: C_DEPT_NO, S_DEPT_NM, C_UP_DEPT_NO
  - TB_EMP: C_EMP_NO, S_EMP_NM, C_DEPT_NO, C_LEADER_YN, C_ACTIVE_YN, C_HEAD_YN
  - TB_GRP_CODE: C_GROUP_CD, S_GROUP_NM
  - TB_SPEC_CODE: C_GROUP_CD, C_SPEC_CD, S_CODE_NM, N_SORT_ORD
- FK 가 없는 연결(컬럼 이름이 다른 테이블의 키와 같지만 FK 가 선언되지 않은 것)은 이 문서에 표시되지 않는다. 그림에 없어도 관계가 있을 수 있다.
