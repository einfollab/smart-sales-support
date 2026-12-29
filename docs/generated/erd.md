# ERD (생성 시안)

> `python scripts/gen_table_doc.py --erd` 가 DB 에 **선언된 FK** 로 그린다. FK 없이 이어지는 관계는 그리지 않는다.

```mermaid
erDiagram
    TB_EMP ||--o{ TB_BUSI_REPT : "C_INST_EMP_NO"
    TB_CUST_INFO ||--o{ TB_BUSI_REPT : "C_CUST_ID"
    TB_EMP |o--o{ TB_BUSI_REPT : "C_SIGNER_EMP_NO"
    TB_DEPT |o--o{ TB_DEPT : "C_UP_DEPT_NO"
    TB_BUSI_REPT ||--o{ TB_SIGN_HIST : "C_BUSI_REPT_ID"
    TB_EMP ||--o{ TB_SIGN_HIST : "C_ACT_EMP_NO"
    TB_GRP_CODE ||--o{ TB_SPEC_CODE : "C_GROUP_CD"
    TB_BUSI_REPT {
        CHAR_10 C_BUSI_REPT_ID PK
        CHAR_5 C_INST_EMP_NO FK
        CHAR_5 C_DEPT_NO
        CHAR_6 C_CUST_ID FK
        VARCHAR_200 S_TITLE
        VARCHAR_4000 S_BUSI_REPT
        CHAR_3 C_SIGN_STAT_CD
        CHAR_5 C_SIGNER_EMP_NO FK
        TIMESTAMP D_INST_DT
        TIMESTAMP D_UPD_DT
    }
    TB_CUST_INFO {
        CHAR_6 C_CUST_ID PK
        VARCHAR_100 S_CUST_NM
        CHAR_10 C_BIZ_REG_NO
        VARCHAR_50 S_CUST_BUSI_AREA
        VARCHAR_200 S_CUST_ADDR
        CHAR_1 C_ACTIVE_YN
        TIMESTAMP D_INST_DT
        TIMESTAMP D_UPD_DT
    }
    TB_DEPT {
        CHAR_5 C_DEPT_NO PK
        VARCHAR_50 S_DEPT_NM
        CHAR_5 C_UP_DEPT_NO FK
    }
    TB_EMP {
        CHAR_5 C_EMP_NO PK
        VARCHAR_50 S_EMP_NM
        CHAR_5 C_DEPT_NO
        CHAR_1 C_LEADER_YN
        CHAR_1 C_ACTIVE_YN
        CHAR_1 C_HEAD_YN
    }
    TB_GRP_CODE {
        CHAR_4 C_GROUP_CD PK
        VARCHAR_50 S_GROUP_NM
    }
    TB_SIGN_HIST {
        CHAR_10 C_SIGN_HIST_ID PK
        CHAR_10 C_BUSI_REPT_ID FK
        CHAR_3 C_BEFORE_STAT_CD
        CHAR_3 C_AFTER_STAT_CD
        CHAR_5 C_ACT_EMP_NO FK
        VARCHAR_1000 S_REASON
        TIMESTAMP D_ACT_DT
    }
    TB_SPEC_CODE {
        CHAR_4 C_GROUP_CD PK,FK
        CHAR_3 C_SPEC_CD PK
        VARCHAR_50 S_CODE_NM
        INTEGER N_SORT_ORD
    }
```
