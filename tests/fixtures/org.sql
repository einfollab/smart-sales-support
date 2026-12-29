-- 테스트용 가상 조직. 데모 데이터(db/seed)와 따로 관리한다.
-- 테스트는 이 조직을 읽기만 하고, 일지는 테스트마다 새로 만든다.
INSERT INTO TB_EMP (C_EMP_NO, S_EMP_NM, C_DEPT_NO, C_LEADER_YN, C_ACTIVE_YN) VALUES
    ('E0001', '김영업', 'D0001', 'N', 'Y'),
    ('E0002', '이영업', 'D0001', 'N', 'Y'),
    ('E0010', '박팀장', 'D0001', 'Y', 'Y'),
    ('E0020', '최팀장', 'D0002', 'Y', 'Y');
-- 영업본부(D0100)에 영업1팀과 영업2팀, 특판본부(D0200)에 특판팀이 있다. 정본부장은 영업본부의 본부장이다.
INSERT INTO TB_DEPT (C_DEPT_NO, S_DEPT_NM, C_UP_DEPT_NO) VALUES
    ('D0100', '영업본부', NULL), ('D0001', '영업1팀', 'D0100'), ('D0002', '영업2팀', 'D0100'),
    ('D0200', '특판본부', NULL), ('D0003', '특판팀', 'D0200');
INSERT INTO TB_EMP (C_EMP_NO, S_EMP_NM, C_DEPT_NO, C_LEADER_YN, C_HEAD_YN, C_ACTIVE_YN) VALUES
    ('E0003', '강영업', 'D0002', 'N', 'N', 'Y'),
    ('E0004', '윤특판', 'D0003', 'N', 'N', 'Y'),
    ('E0030', '정본부장', 'D0100', 'N', 'Y', 'Y');
