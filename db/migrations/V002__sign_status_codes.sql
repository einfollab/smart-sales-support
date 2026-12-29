-- V002 결재 상태 코드 (코드정의서 기준)
-- 결재의 마지막 상태는 '완료'다. '승인'이라고 쓰지 않는다 ('승인'은 사람이 AI 작업을 허락할 때만 쓴다).

INSERT INTO TB_GRP_CODE (C_GROUP_CD, S_GROUP_NM) VALUES ('SIGN', '결재 상태');

INSERT INTO TB_SPEC_CODE (C_GROUP_CD, C_SPEC_CD, S_CODE_NM, N_SORT_ORD) VALUES
    ('SIGN', '010', '신규', 1),
    ('SIGN', '020', '상신', 2),
    ('SIGN', '030', '회수', 3),
    ('SIGN', '040', '반려', 4),
    ('SIGN', '050', '완료', 5);
