-- V004 부서와 본부장 (docs/design.md 1절)
-- 인사시스템에서 받는 데이터에 본부장이 추가되어 만든다. 본부장은 팀장이 아니므로 C_LEADER_YN은 N이다.
-- 상위 부서가 비어 있으면 본부, 적혀 있으면 그 본부에 속한 팀이다.

CREATE TABLE TB_DEPT (
    C_DEPT_NO     CHAR(5)     NOT NULL CHECK (length(C_DEPT_NO) = 5),
    S_DEPT_NM     VARCHAR(50) NOT NULL,
    C_UP_DEPT_NO  CHAR(5),
    CONSTRAINT PK_TB_DEPT PRIMARY KEY (C_DEPT_NO),
    CONSTRAINT FK_TB_DEPT_1 FOREIGN KEY (C_UP_DEPT_NO) REFERENCES TB_DEPT (C_DEPT_NO)
);

ALTER TABLE TB_EMP ADD COLUMN C_HEAD_YN CHAR(1) NOT NULL DEFAULT 'N' CHECK (C_HEAD_YN IN ('Y', 'N'));
