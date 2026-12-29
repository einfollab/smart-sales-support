# 추적표 (생성본)

> 이 파일은 `python scripts/trace.py` 가 만든다. **손으로 수정하지 않는다.** 틀린 줄은 원본(승인본·테스트 이름·코드 주석·검증 기록·CHK.md)을 수정하고 다시 만든다.
> 이름 규칙으로 찾은 **연결 후보**다. 테스트가 그 AC 를 정말 확인하는지, 검증 기록의 판정이 맞는지는 사람이 본다.

## 1. 요약: 요구 한 줄
| 요구 | 이름 | 최신 승인본 | 기존 버전 | AC | 테스트 이어진 AC | 테스트 함수 (실행 수) | 계약 함수 | 코드 파일 | 계획 | 검증 기록 (최신) | 걸린 미결 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| REQ-01 | 영업일지 목록과 상세 | docs/approved/영업일지관리-v2.md | v1 | 11 | 11 | 13 (23) | 3 | 3 | — | docs/verification/영업일지관리-v2-result.md | — |
| REQ-03 | 영업일지 작성 | docs/approved/영업일지관리-v2.md | — | 4 | 4 | 5 (12) | 2 | 1 | — | docs/verification/영업일지관리-v1-result.md | — |
| REQ-04 | 영업일지 수정 | docs/approved/영업일지관리-v2.md | — | 6 | 6 | 8 (15) | 1 | 1 | — | docs/verification/영업일지관리-v1-result.md | — |
| REQ-05 | 영업일지 상신 | docs/approved/결재-v2.md | — | 10 | 10 | 12 (16) | 1 | 3 | — | docs/verification/결재-v1-result.md | CHK-07 (열림)<br>CHK-16 (열림) |
| REQ-06 | 영업일지 회수 | docs/approved/결재-v2.md | — | 3 | 3 | 3 (6) | 1 | 1 | — | docs/verification/결재-v1-result.md | CHK-07 (열림) |
| REQ-07 | 영업일지 결재와 결재 대기 목록 | docs/approved/결재-v2.md | — | 7 | 7 | 8 (13) | 2 | 2 | — | docs/verification/결재-v1-result.md | CHK-07 (열림) |
| REQ-08 | 영업일지 반려 | docs/approved/결재-v2.md | v1 | 10 | 10 | 10 (21) | 1 | 1 | — | docs/verification/결재-v2-result.md | CHK-07 (열림) |
| REQ-12 | 영업일지 삭제 | docs/approved/영업일지관리-v2.md | — | 5 | 5 | 5 (9) | 1 | 1 | — | docs/verification/영업일지관리-v1-result.md | — |
| REQ-C01 | 고객사 목록과 상세 | docs/approved/고객사관리-v1.md | — | 6 | 6 | 7 (13) | 2 | 2 | — | docs/verification/고객사관리-v1-result.md | — |
| REQ-C02 | 고객사 등록 | docs/approved/고객사관리-v1.md | — | 7 | 7 | 8 (20) | 1 | 2 | — | docs/verification/고객사관리-v1-result.md | — |
| REQ-C03 | 고객사 수정과 사용 중지 | docs/approved/고객사관리-v1.md | — | 7 | 7 | 8 (10) | 1 | 2 | — | docs/verification/고객사관리-v1-result.md | — |
| REQ-C05 | 고객사 삭제 | docs/approved/고객사관리-v1.md | — | 5 | 5 | 6 (8) | 1 | 2 | — | docs/verification/고객사관리-v1-result.md | — |

## 2. 상세: 요구마다 AC 한 줄
### REQ-01 v2: 영업일지 목록과 상세
- 승인본: docs/approved/영업일지관리-v2.md (기존 버전: docs/approved/영업일지관리-v1.md)
- 계약: journal-sign.md my_journals, journal-sign.md team_journals, journal-sign.md journal_detail
- 코드: app/services/journal_service.py, app/services/permission.py, app/ui/journal.py

| AC | 테스트 (파일::함수) | 실행 수 |
|---|---|---|
| AC-01-1 | tests/test_req01_list.py::test_AC_01_1_내_일지만_최근_순서로_나온다<br>tests/test_req01_list.py::test_AC_01_1_다섯_상태_모두_내_목록에_나온다 | 1<br>5 |
| AC-01-2 | tests/test_req01_list.py::test_AC_01_2_일지가_없으면_빈_목록이다 | 1 |
| AC-01-3 | tests/test_req01_list.py::test_AC_01_3_조회에_실패하면_빈_목록이_아니라_오류로_알린다 | 1 |
| AC-01-4 | tests/test_req01_list.py::test_AC_01_4_다른_사원의_일지_상세는_반환하지_않는다<br>tests/test_req01_list.py::test_AC_01_4_팀장이라도_다른_사원의_일지_상세는_반환하지_않는다 | 1<br>2 |
| AC-01-5 | tests/test_req01_list.py::test_AC_01_5_그_일지의_결재자는_상세를_본다_다른_팀장은_못_본다 | 4 |
| AC-01-6 | tests/test_req01_list.py::test_AC_01_6_결재자여도_목록에는_내가_쓴_일지만_나온다 | 1 |
| AC-01-7 | tests/test_req01_list.py::test_AC_01_7_본부장의_목록에는_소속_팀의_일지만_최근_순서로_나온다 | 1 |
| AC-01-8 | tests/test_req01_list.py::test_AC_01_8_본부장에게_신규_일지는_보이지_않는다 | 1 |
| AC-01-9 | tests/test_req01_list.py::test_AC_01_9_다른_본부의_일지_상세는_본부장도_볼_수_없다 | 1 |
| AC-01-10 | tests/test_req01_list.py::test_AC_01_10_본부장은_소속_팀의_일지를_수정하거나_삭제할_수_없다 | 2 |
| AC-01-11 | tests/test_req01_list.py::test_AC_01_11_본부장이_아니면_소속_팀의_목록이_없다 | 2 |

### REQ-03 v1: 영업일지 작성
- 승인본: docs/approved/영업일지관리-v2.md
- 계약: journal-sign.md active_customers, journal-sign.md create
- 코드: app/services/journal_service.py

| AC | 테스트 (파일::함수) | 실행 수 |
|---|---|---|
| AC-03-1 | tests/test_req03_create.py::test_AC_03_1_작성하면_신규로_저장되고_작성자와_작성_당시_부서가_남는다<br>tests/test_req03_create.py::test_AC_03_1_제목은_없어도_된다 | 2<br>1 |
| AC-03-2 | tests/test_req03_create.py::test_AC_03_2_내용이_비어_있으면_거부되고_저장되지_않는다 | 3 |
| AC-03-3 | tests/test_req03_create.py::test_AC_03_3_없거나_사용_중지된_고객사는_거부된다 | 2 |
| AC-03-4 | tests/test_req03_create.py::test_AC_03_4_제목_200자_내용_4000자_경계 | 4 |

### REQ-04 v1: 영업일지 수정
- 승인본: docs/approved/영업일지관리-v2.md
- 계약: journal-sign.md edit
- 코드: app/services/journal_service.py

| AC | 테스트 (파일::함수) | 실행 수 |
|---|---|---|
| AC-04-1 | tests/test_req04_edit.py::test_AC_04_1_작성자가_수정하면_제목과_내용만_바뀐다 | 3 |
| AC-04-2 | tests/test_req04_edit.py::test_AC_04_2_상신과_완료는_수정할_수_없다 | 2 |
| AC-04-3 | tests/test_req04_edit.py::test_AC_04_3_작성자가_아니면_수정할_수_없다 | 2 |
| AC-04-4 | tests/test_req04_edit.py::test_AC_04_4_입력_규칙은_작성과_같다 | 3 |
| AC-04-5 | tests/test_req04_edit.py::test_AC_04_5_저장_중_오류면_그대로다<br>tests/test_req04_edit.py::test_AC_04_5_수정하는_사이_상신되면_저장하지_않는다 | 1<br>1 |
| AC-04-6 | tests/test_req04_edit.py::test_AC_04_6_상신과_완료_일지에는_수정란이_없다<br>tests/test_ui_sign.py::test_AC_04_6_반려된_일지를_수정해서_다시_상신한다 | 2<br>1 |

### REQ-05 v1: 영업일지 상신
- 승인본: docs/approved/결재-v2.md
- 계약: journal-sign.md submit
- 코드: app/services/journal_service.py, app/services/sign_rules.py, app/ui/journal.py

| AC | 테스트 (파일::함수) | 실행 수 |
|---|---|---|
| AC-05-1 | tests/test_req05_submit.py::test_AC_05_1_반려_일지를_작성자가_상신하면_상신으로_저장된다<br>tests/test_req05_submit.py::test_AC_05_1_신규_회수_일지도_상신할_수_있다 | 1<br>2 |
| AC-05-2 | tests/test_req05_submit.py::test_AC_05_2_완료_상신_일지는_거부되고_상태가_유지된다 | 2 |
| AC-05-3 | tests/test_req05_submit.py::test_AC_05_3_작성자가_아니면_거부되고_일지_내용을_반환하지_않는다 | 2 |
| AC-05-4 | tests/test_req05_submit.py::test_AC_05_4_이력_저장이_실패하면_성공으로_표시하지_않고_원래_상태다<br>tests/test_req05_submit.py::test_AC_05_4_이력_저장이_실패하면_결재자도_저장되지_않는다 | 1<br>1 |
| AC-05-5 | tests/test_req05_submit.py::test_AC_05_5_상신하면_작성_당시_부서의_팀장이_결재자로_저장된다 | 1 |
| AC-05-6 | tests/test_req05_submit.py::test_AC_05_6_팀장이_바뀌어도_저장된_결재자는_그대로이고_다시_상신하면_새로_정한다 | 1 |
| AC-05-7 | tests/test_req05_submit.py::test_AC_05_7_작성자가_부서를_옮겨도_작성_당시_부서의_팀장이_결재자다 | 1 |
| AC-05-8 | tests/test_req05_submit.py::test_AC_05_8_부서에_재직_중_팀장이_없으면_상신하지_않는다 | 2 |
| AC-05-9 | tests/test_req05_submit.py::test_AC_05_9_부서에_팀장이_둘_이상이면_상신하지_않는다 | 1 |
| AC-05-10 | tests/test_req05_submit.py::test_AC_05_10_팀장이_쓴_일지는_이번_범위에서_상신하지_않는다 | 1 |

### REQ-06 v1: 영업일지 회수
- 승인본: docs/approved/결재-v2.md
- 계약: journal-sign.md withdraw
- 코드: app/services/journal_service.py

| AC | 테스트 (파일::함수) | 실행 수 |
|---|---|---|
| AC-06-1 | tests/test_req06_withdraw.py::test_AC_06_1_상신_일지를_작성자가_회수하면_회수로_저장된다 | 1 |
| AC-06-2 | tests/test_req06_withdraw.py::test_AC_06_2_상신이_아닌_일지는_회수가_거부된다 | 4 |
| AC-06-3 | tests/test_req06_withdraw.py::test_AC_06_3_작성자가_아니면_회수가_거부된다 | 1 |

### REQ-07 v1: 영업일지 결재와 결재 대기 목록
- 승인본: docs/approved/결재-v2.md
- 계약: journal-sign.md approve, journal-sign.md sign_inbox
- 코드: app/services/journal_service.py, app/ui/sign_inbox.py

| AC | 테스트 (파일::함수) | 실행 수 |
|---|---|---|
| AC-07-1 | tests/test_req07_approve.py::test_AC_07_1_결재자가_결재하면_완료로_저장되고_이력이_남는다 | 1 |
| AC-07-2 | tests/test_req07_approve.py::test_AC_07_2_상신이_아닌_일지는_결재할_수_없다 | 4 |
| AC-07-3 | tests/test_req07_approve.py::test_AC_07_3_그_일지의_결재자가_아니면_결재할_수_없다 | 3 |
| AC-07-4 | tests/test_req07_approve.py::test_AC_07_4_이력_저장이_실패하면_성공으로_표시하지_않고_원래_상태다 | 1 |
| AC-07-5 | tests/test_req07_approve.py::test_AC_07_5_결재_대기_목록은_내가_결재자인_상신_일지만_오래된_것부터 | 1 |
| AC-07-6 | tests/test_req07_approve.py::test_AC_07_6_결재할_일지가_없으면_빈_목록이다<br>tests/test_req07_approve.py::test_AC_07_6_결재_대기_목록을_못_읽으면_오류로_알리고_원문을_전달하지_않는다 | 1<br>1 |
| AC-07-7 | tests/test_req07_approve.py::test_AC_07_7_결재자가_읽은_뒤_작성자가_먼저_회수하면_결재는_E_STATE | 1 |

### REQ-08 v2: 영업일지 반려
- 승인본: docs/approved/결재-v2.md (기존 버전: docs/approved/결재-v1.md)
- 계약: journal-sign.md reject
- 코드: app/services/journal_service.py

| AC | 테스트 (파일::함수) | 실행 수 |
|---|---|---|
| AC-08-1 | tests/test_req08_reject.py::test_AC_08_1_결재자가_사유와_함께_반려하면_반려로_저장되고_사유가_이력에_남는다 | 1 |
| AC-08-2 | tests/test_req08_reject.py::test_AC_08_2_사유가_없으면_반려하지_않고_상태와_이력이_그대로다 | 3 |
| AC-08-3 | tests/test_req08_reject.py::test_AC_08_3_사유는_1자부터_500자까지 | 4 |
| AC-08-4 | tests/test_req08_reject.py::test_AC_08_4_상신이_아닌_일지는_반려할_수_없다 | 4 |
| AC-08-5 | tests/test_req08_reject.py::test_AC_08_5_그_일지의_결재자가_아니면_반려할_수_없다 | 3 |
| AC-08-6 | tests/test_req08_reject.py::test_AC_08_6_이력_저장이_실패하면_E_SAVE이고_원래_상태다_사유는_로그에_없다 | 1 |
| AC-08-7 | tests/test_req08_reject.py::test_AC_08_7_반려된_일지는_작성자가_다시_상신할_수_있고_결재자가_다시_정해진다 | 1 |
| AC-08-8 | tests/test_req08_reject.py::test_AC_08_8_반려_상세_맨_위에_가장_최근_반려_사유가_글자_그대로_보인다 | 2 |
| AC-08-9 | tests/test_req08_reject.py::test_AC_08_9_여러_번_반려되면_맨_위에는_마지막_사유만_다시_상신하면_맨_위에_없다 | 1 |
| AC-08-10 | tests/test_req08_reject.py::test_AC_08_10_사유_없이_반려된_옛_일지도_상세가_열리고_안내가_보이며_이력은_그대로다 | 1 |

### REQ-12 v1: 영업일지 삭제
- 승인본: docs/approved/영업일지관리-v2.md
- 계약: journal-sign.md delete
- 코드: app/services/journal_service.py

| AC | 테스트 (파일::함수) | 실행 수 |
|---|---|---|
| AC-12-1 | tests/test_req12_delete.py::test_AC_12_1_작성자가_신규_일지를_삭제한다 | 1 |
| AC-12-2 | tests/test_req12_delete.py::test_AC_12_2_신규가_아닌_일지는_삭제할_수_없다 | 4 |
| AC-12-3 | tests/test_req12_delete.py::test_AC_12_3_작성자가_아니면_삭제할_수_없다 | 2 |
| AC-12-4 | tests/test_req12_delete.py::test_AC_12_4_없는_일지는_E_NOTFOUND | 1 |
| AC-12-5 | tests/test_req12_delete.py::test_AC_12_5_삭제_중_DB_오류면_E_SAVE이고_일지는_그대로다 | 1 |

### REQ-C01 v1: 고객사 목록과 상세
- 승인본: docs/approved/고객사관리-v1.md
- 계약: customer.md customers, customer.md customer_detail
- 코드: app/services/customer_service.py, app/ui/customer.py

| AC | 테스트 (파일::함수) | 실행 수 |
|---|---|---|
| AC-C01-1 | tests/test_reqC01_list.py::test_AC_C01_1_이름_일부로_검색하면_맞는_고객사만_이름순으로_나온다 | 1 |
| AC-C01-2 | tests/test_reqC01_list.py::test_AC_C01_2_사용_여부로_거른다 | 3 |
| AC-C01-3 | tests/test_reqC01_list.py::test_AC_C01_3_검색어는_앞뒤_공백을_빼고_특수_기호는_글자_그대로_찾는다 | 4 |
| AC-C01-4 | tests/test_reqC01_list.py::test_AC_C01_4_상세에는_고객사_정보가_나온다<br>tests/test_reqC01_list.py::test_AC_C01_4_없는_고객사_상세는_None | 1<br>1 |
| AC-C01-5 | tests/test_reqC01_list.py::test_AC_C01_5_조회에_실패하면_빈_목록이_아니라_오류로_알린다 | 1 |
| AC-C01-6 | tests/test_reqC01_list.py::test_AC_C01_6_없거나_퇴사한_사원에게는_목록을_주지_않는다 | 2 |

### REQ-C02 v1: 고객사 등록
- 승인본: docs/approved/고객사관리-v1.md
- 계약: customer.md create_customer
- 코드: app/services/customer_service.py, app/ui/customer.py

| AC | 테스트 (파일::함수) | 실행 수 |
|---|---|---|
| AC-C02-1 | tests/test_reqC02_create.py::test_AC_C02_1_팀장이_등록하면_사용_중으로_저장된다 | 1 |
| AC-C02-2 | tests/test_reqC02_create.py::test_AC_C02_2_사원은_등록할_수_없다<br>tests/test_reqC02_create.py::test_AC_C02_2_본부장도_등록할_수_없다 | 2<br>1 |
| AC-C02-3 | tests/test_reqC02_create.py::test_AC_C02_3_고객사명이_비어_있으면_거부된다 | 2 |
| AC-C02-4 | tests/test_reqC02_create.py::test_AC_C02_4_사업자등록번호는_숫자_10자리만_받는다 | 5 |
| AC-C02-5 | tests/test_reqC02_create.py::test_AC_C02_5_이미_있는_사업자등록번호는_거부된다 | 2 |
| AC-C02-6 | tests/test_reqC02_create.py::test_AC_C02_6_고객사명_100자_업종_50자_주소_200자_경계 | 6 |
| AC-C02-7 | tests/test_reqC02_create.py::test_AC_C02_7_저장_중_DB_오류면_E_SAVE이고_저장되지_않는다 | 1 |

### REQ-C03 v1: 고객사 수정과 사용 중지
- 승인본: docs/approved/고객사관리-v1.md
- 계약: customer.md update_customer
- 코드: app/services/customer_service.py, app/ui/customer.py

| AC | 테스트 (파일::함수) | 실행 수 |
|---|---|---|
| AC-C03-1 | tests/test_reqC03_update.py::test_AC_C03_1_팀장이_수정하면_값이_바뀌고_사업자등록번호는_그대로다 | 1 |
| AC-C03-2 | tests/test_reqC03_journal.py::test_AC_C03_2_사용_중지하면_선택_목록에서_빠지고_쓴_일지는_그대로_보인다 | 1 |
| AC-C03-3 | tests/test_reqC03_journal.py::test_AC_C03_3_사용_중지를_되살리면_선택_목록에_다시_나온다 | 1 |
| AC-C03-4 | tests/test_reqC03_update.py::test_AC_C03_4_사원은_수정할_수_없다<br>tests/test_reqC03_update.py::test_AC_C03_4_본부장도_수정할_수_없다 | 1<br>1 |
| AC-C03-5 | tests/test_reqC03_update.py::test_AC_C03_5_없는_고객사는_E_NOTFOUND | 1 |
| AC-C03-6 | tests/test_reqC03_update.py::test_AC_C03_6_입력이_잘못되면_아무것도_바꾸지_않는다 | 3 |
| AC-C03-7 | tests/test_reqC03_update.py::test_AC_C03_7_저장_중_DB_오류면_E_SAVE이고_값은_그대로다 | 1 |

### REQ-C05 v1: 고객사 삭제
- 승인본: docs/approved/고객사관리-v1.md
- 계약: customer.md delete_customer
- 코드: app/services/customer_service.py, app/ui/customer.py

| AC | 테스트 (파일::함수) | 실행 수 |
|---|---|---|
| AC-C05-1 | tests/test_reqC05_delete.py::test_AC_C05_1_팀장이_일지가_없는_고객사를_삭제한다 | 1 |
| AC-C05-2 | tests/test_reqC05_delete.py::test_AC_C05_2_사원은_삭제할_수_없다<br>tests/test_reqC05_delete.py::test_AC_C05_2_본부장도_삭제할_수_없다 | 1<br>1 |
| AC-C05-3 | tests/test_reqC05_delete.py::test_AC_C05_3_일지가_있는_고객사는_삭제하지_않는다 | 3 |
| AC-C05-4 | tests/test_reqC05_delete.py::test_AC_C05_4_없는_고객사는_E_NOTFOUND | 1 |
| AC-C05-5 | tests/test_reqC05_delete.py::test_AC_C05_5_삭제_중_DB_오류면_E_SAVE이고_고객사는_그대로다 | 1 |

## 3. 테스트 파일
| 파일 | AC 테스트 | 보조 테스트 | 그 밖의 테스트 | 머리의 기준 승인본 |
|---|---|---|---|---|
| tests/test_architecture.py | 0 | 0 | 1 | — |
| tests/test_design_standard.py | 0 | 0 | 3 | — |
| tests/test_gen_table_doc.py | 0 | 6 | 0 | — |
| tests/test_migrations.py | 0 | 0 | 11 | — |
| tests/test_permission.py | 0 | 0 | 2 | — |
| tests/test_req01_list.py | 13 | 1 | 0 | 영업일지관리-v2 |
| tests/test_req03_create.py | 5 | 4 | 0 | 영업일지관리-v1 |
| tests/test_req04_edit.py | 7 | 0 | 0 | 영업일지관리-v1 |
| tests/test_req05_submit.py | 12 | 3 | 0 | 결재-v1 |
| tests/test_req06_withdraw.py | 3 | 0 | 0 | 결재-v1 |
| tests/test_req07_approve.py | 8 | 1 | 0 | 결재-v1 |
| tests/test_req08_reject.py | 10 | 1 | 0 | 결재-v2 |
| tests/test_req12_delete.py | 5 | 0 | 2 | 영업일지관리-v1 |
| tests/test_reqC01_list.py | 7 | 2 | 2 | 고객사관리-v1 |
| tests/test_reqC02_create.py | 8 | 3 | 0 | 고객사관리-v1 |
| tests/test_reqC03_journal.py | 2 | 0 | 0 | 고객사관리-v1 |
| tests/test_reqC03_update.py | 6 | 0 | 0 | 고객사관리-v1 |
| tests/test_reqC05_delete.py | 6 | 1 | 0 | 고객사관리-v1 |
| tests/test_st10_transitions.py | 0 | 0 | 8 | — |
| tests/test_status_table.py | 0 | 0 | 3 | — |
| tests/test_ui_customer.py | 0 | 0 | 10 | 고객사관리-v1 |
| tests/test_ui_customer_edit.py | 0 | 0 | 4 | 고객사관리-v1 |
| tests/test_ui_customer_new.py | 0 | 0 | 4 | 고객사관리-v1 |
| tests/test_ui_journal.py | 0 | 0 | 11 | 영업일지관리-v1 |
| tests/test_ui_login.py | 0 | 0 | 6 | — |
| tests/test_ui_mockup.py | 0 | 0 | 1 | — |
| tests/test_ui_rules.py | 0 | 0 | 12 | — |
| tests/test_ui_sign.py | 1 | 0 | 15 | 결재-v1, 영업일지관리-v1 |

## 4. 전이표 테스트
| 전이표 | 테스트 데이터 | 줄 | 테스트 | 검증 기록 |
|---|---|---|---|---|
| ST-10 | tests/acceptance/st10_transitions.csv | 20 | tests/test_st10_transitions.py | — |

## 5. 연결이 끊어진 곳
사람이 한 줄씩 보고 **수정할 것 / 그대로 둘 것(이유)** 을 정한다. 이 표만 보고 '빠졌다'고 단정하지 않는다.

### 5.1 아래로: AC 인데 테스트 없음 (0건)
없음

### 5.2 위로: 테스트가 없는 AC 번호를 가리킴 (0건)
없음

### 5.3 위로: 코드가 승인본 없는 요구 ID 를 적음 (1건)
| 요구 ID | 코드 파일 |
|---|---|
| REQ-E04 | app/config.py |

### 5.4 위로: 요구 ID 가 하나도 없는 코드 파일 (9건)
저장소 계층(app/repository)은 서비스를 거쳐 요구에 이어지는 것이 규칙이다. 화면·서비스 파일이 여기 있으면 명세 없이 만든 것인지 본다.

| 파일 |
|---|
| app/main.py |
| app/repository/cust_repo.py |
| app/repository/db.py |
| app/repository/emp_repo.py |
| app/repository/journal_repo.py |
| app/services/auth_service.py |
| app/services/common.py |
| app/ui/common.py |
| app/ui/login.py |

### 5.5 검증 기록 없음: 최신 승인본의 결과 파일이 없음 (0건)
없음

