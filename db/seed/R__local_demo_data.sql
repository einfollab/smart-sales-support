-- 데모 데이터 (로컬 실행용). 테스트와 운영에는 넣지 않는다.
-- 여러 번 적용할 수 있으므로 이미 있는 데이터는 덮어쓴다 (ON CONFLICT).

INSERT INTO TB_EMP (C_EMP_NO, S_EMP_NM, C_DEPT_NO, C_LEADER_YN, C_ACTIVE_YN) VALUES
    ('E0001', '김영업', 'D0001', 'N', 'Y'),
    ('E0002', '이영업', 'D0001', 'N', 'Y'),
    ('E0010', '박팀장', 'D0001', 'Y', 'Y'),
    ('E0020', '최팀장', 'D0002', 'Y', 'Y')
ON CONFLICT (C_EMP_NO) DO UPDATE SET
    S_EMP_NM = excluded.S_EMP_NM, C_DEPT_NO = excluded.C_DEPT_NO,
    C_LEADER_YN = excluded.C_LEADER_YN, C_ACTIVE_YN = excluded.C_ACTIVE_YN;
