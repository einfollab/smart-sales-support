-- 데모 데이터 (로컬 실행용). 테스트와 운영에는 넣지 않는다.
-- 여러 번 적용할 수 있으므로 이미 있는 데이터는 덮어쓰거나(사원·고객사) 건너뛴다(일지·이력).
-- 이 파일을 수정하면 다음 `python db/migrate.py --with-demo` 때 다시 적용된다.
-- 처음 상태로 돌리려면 data/local.db 를 지우고 다시 실행한다.

-- 사원: 영업1팀(D0001) 김영업·이영업·박팀장, 영업2팀(D0002) 최팀장

INSERT INTO TB_EMP (C_EMP_NO, S_EMP_NM, C_DEPT_NO, C_LEADER_YN, C_ACTIVE_YN) VALUES
    ('E0001', '김영업', 'D0001', 'N', 'Y'),
    ('E0002', '이영업', 'D0001', 'N', 'Y'),
    ('E0010', '박팀장', 'D0001', 'Y', 'Y'),
    ('E0020', '최팀장', 'D0002', 'Y', 'Y')
ON CONFLICT (C_EMP_NO) DO UPDATE SET
    S_EMP_NM = excluded.S_EMP_NM, C_DEPT_NO = excluded.C_DEPT_NO,
    C_LEADER_YN = excluded.C_LEADER_YN, C_ACTIVE_YN = excluded.C_ACTIVE_YN;

-- 조직: 영업본부(D0100) 아래에 영업1팀과 영업2팀, 특판본부(D0200) 아래에 특판팀이 있다. 정본부장은 영업본부의 본부장이다
INSERT INTO TB_DEPT (C_DEPT_NO, S_DEPT_NM, C_UP_DEPT_NO) VALUES
    ('D0100', '영업본부', NULL), ('D0001', '영업1팀', 'D0100'), ('D0002', '영업2팀', 'D0100'),
    ('D0200', '특판본부', NULL), ('D0003', '특판팀', 'D0200')
ON CONFLICT (C_DEPT_NO) DO UPDATE SET S_DEPT_NM = excluded.S_DEPT_NM, C_UP_DEPT_NO = excluded.C_UP_DEPT_NO;
INSERT INTO TB_EMP (C_EMP_NO, S_EMP_NM, C_DEPT_NO, C_LEADER_YN, C_HEAD_YN, C_ACTIVE_YN) VALUES
    ('E0003', '강영업', 'D0002', 'N', 'N', 'Y'),
    ('E0004', '윤특판', 'D0003', 'N', 'N', 'Y'),
    ('E0030', '정본부장', 'D0100', 'N', 'Y', 'Y')
ON CONFLICT (C_EMP_NO) DO UPDATE SET
    S_EMP_NM = excluded.S_EMP_NM, C_DEPT_NO = excluded.C_DEPT_NO, C_LEADER_YN = excluded.C_LEADER_YN,
    C_HEAD_YN = excluded.C_HEAD_YN, C_ACTIVE_YN = excluded.C_ACTIVE_YN;

-- 고객사: 사용 중 4곳, 사용 중지(C_ACTIVE_YN='N') 1곳. 사업자등록번호는 교육용 가상 번호다.
-- 새한유통과 한양상사는 영업일지가 없어 삭제할 수 있고, 나머지는 일지가 있어 삭제할 수 없다.
INSERT INTO TB_CUST_INFO (C_CUST_ID, S_CUST_NM, C_ACTIVE_YN, C_BIZ_REG_NO, S_CUST_BUSI_AREA, S_CUST_ADDR,
                          D_INST_DT) VALUES
    ('C00001', '한빛전자', 'Y', '1018100001', '전자부품', '서울 금천구 가산디지털1로 1', '2026-01-05 09:00:00'),
    ('C00002', '미래물산', 'Y', '2208100002', '도소매', '경기 시흥시 목감로 2', '2026-01-05 09:00:00'),
    ('C00003', '대한정밀', 'Y', '1348100003', '정밀기계', NULL, '2026-02-10 09:00:00'),
    ('C00004', '새한유통', 'Y', '3098100004', '유통', '인천 남동구 남동대로 3', '2026-03-02 09:00:00'),
    ('C00009', '(거래 중지) 한양상사', 'N', '6058100009', NULL, NULL, '2018-03-02 09:00:00')
ON CONFLICT (C_CUST_ID) DO UPDATE SET
    S_CUST_NM = excluded.S_CUST_NM, C_ACTIVE_YN = excluded.C_ACTIVE_YN, C_BIZ_REG_NO = excluded.C_BIZ_REG_NO,
    S_CUST_BUSI_AREA = excluded.S_CUST_BUSI_AREA, S_CUST_ADDR = excluded.S_CUST_ADDR, D_INST_DT = excluded.D_INST_DT;

-- 김영업의 일지: 신규 1건, 반려 1건, 상신 2건, 완료 3건
-- 이영업은 일지가 없다. '데이터 없음' 화면을 확인할 때 사용한다
-- 결재자는 영업1팀 팀장 박팀장(E0010)이다. 박팀장으로 로그인하면 '결재 대기'에 2건이 나온다. 최팀장은 결재할 일지가 없다
-- D_UPD_DT는 마지막 상태 변경 일시이고, 결재 이력의 마지막 시각과 같다
INSERT INTO TB_BUSI_REPT (C_BUSI_REPT_ID, C_INST_EMP_NO, C_DEPT_NO, C_CUST_ID, S_TITLE,
                          S_BUSI_REPT, C_SIGN_STAT_CD, C_SIGNER_EMP_NO, D_INST_DT, D_UPD_DT) VALUES
    ('R000000001', 'E0001', 'D0001', 'C00001', '신제품 소개 방문', '구매팀 과장 면담. 샘플 3종 전달.', '010', NULL, '2026-09-21 10:00:00', NULL),
    ('R000000002', 'E0001', 'D0001', 'C00002', '분기 계약 갱신 협의', '단가 3% 인상안 설명. 다음 주 회신 예정.', '040', 'E0010', '2026-09-22 14:00:00', '2026-09-22 17:00:00'),
    ('R000000003', 'E0001', 'D0001', 'C00003', '납품 일정 조율', '10월 납기 2주 앞당김 요청 접수.', '020', 'E0010', '2026-09-23 11:00:00', '2026-09-23 12:00:00'),
    ('R000000004', 'E0001', 'D0001', 'C00001', '불량 건 사후 방문', '교체품 전달 완료.', '050', 'E0010', '2026-09-15 16:00:00', '2026-09-16 09:00:00'),
    ('R000000005', 'E0001', 'D0001', 'C00002', '견적 재요청 대응', '수량 20% 늘린 견적 요청. 내일까지 회신.', '020', 'E0010', '2026-09-24 15:00:00', '2026-09-24 16:00:00'),
    ('R000000006', 'E0001', 'D0001', 'C00001', '정기 점검 방문', '설비 점검 결과 공유. 특이 사항 없음.', '050', 'E0010', '2026-09-11 10:00:00', '2026-09-11 17:00:00'),
    ('R000000007', 'E0001', 'D0001', 'C00003', '샘플 회수', '지난달 샘플 3종 회수.', '050', 'E0010', '2026-09-12 14:00:00', '2026-09-12 18:00:00')
ON CONFLICT (C_BUSI_REPT_ID) DO NOTHING;

-- 다른 팀의 일지: 영업2팀 강영업의 완료 일지, 특판팀 윤특판의 완료 일지. 실습에서 만든 일지와 겹치지 않게 번호를 띄웠다
INSERT INTO TB_BUSI_REPT (C_BUSI_REPT_ID, C_INST_EMP_NO, C_DEPT_NO, C_CUST_ID, S_TITLE,
                          S_BUSI_REPT, C_SIGN_STAT_CD, C_SIGNER_EMP_NO, D_INST_DT, D_UPD_DT) VALUES
    ('R000000101', 'E0003', 'D0002', 'C00002', '물류 창고 이전 협의', '11월 이전 일정 공유.', '050', 'E0020', '2026-09-18 10:00:00', '2026-09-18 17:00:00'),
    ('R000000102', 'E0004', 'D0003', 'C00003', '특판 단가 협의', '행사 단가 요청 접수.', '050', NULL, '2026-09-19 10:00:00', '2026-09-19 17:00:00')
ON CONFLICT (C_BUSI_REPT_ID) DO NOTHING;

-- 결재 이력: 반려(R000000002)는 박팀장이 사유를 남겼다
INSERT INTO TB_SIGN_HIST (C_SIGN_HIST_ID, C_BUSI_REPT_ID, C_BEFORE_STAT_CD, C_AFTER_STAT_CD,
                          C_ACT_EMP_NO, S_REASON, D_ACT_DT) VALUES
    ('H000000001', 'R000000002', '010', '020', 'E0001', NULL, '2026-09-22 15:00:00'),
    ('H000000002', 'R000000002', '020', '040', 'E0010', '인상 근거 자료를 첨부해 주십시오.', '2026-09-22 17:00:00'),
    ('H000000003', 'R000000003', '010', '020', 'E0001', NULL, '2026-09-23 12:00:00'),
    ('H000000004', 'R000000004', '010', '020', 'E0001', NULL, '2026-09-15 17:00:00'),
    ('H000000005', 'R000000004', '020', '050', 'E0010', NULL, '2026-09-16 09:00:00'),
    ('H000000006', 'R000000005', '010', '020', 'E0001', NULL, '2026-09-24 16:00:00'),
    ('H000000007', 'R000000006', '010', '020', 'E0001', NULL, '2026-09-11 12:00:00'),
    ('H000000008', 'R000000006', '020', '050', 'E0010', NULL, '2026-09-11 17:00:00'),
    ('H000000009', 'R000000007', '010', '020', 'E0001', NULL, '2026-09-12 15:00:00'),
    ('H000000010', 'R000000007', '020', '050', 'E0010', NULL, '2026-09-12 18:00:00')
ON CONFLICT (C_SIGN_HIST_ID) DO NOTHING;
