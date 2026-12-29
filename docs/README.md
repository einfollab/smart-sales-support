# 문서 안내와 현황표

## 폴더
| 폴더 | 내용 | 작성하거나 수정하는 사람 |
|---|---|---|
| domain/ | 용어정리, 업무개요 | 수강생 |
| design/ | 디자인 표준. 섹션 11에서 테이블설계서 초안을 저장한다 | 사람이 확정한다 |
| mockup/ | 완성한 목업(목업.html), 화면-목록.md, 화면-항목-정의.md | 수강생 |
| guides/ | 특정한 작업을 할 때 읽는 방법. 이름과 코딩 규칙, 명세를 바꾸는 순서, 목업을 명세로 정리하는 방법(섹션 9부터) | 사람이 확정한다 |
| received/ | 고객사에서 받은 문서 | 수정하지 않는다 |
| requirements/ | 명세 초안. 업무마다 파일 하나(고객사관리.md, 영업일지관리.md, 결재.md). 코드를 만들 때는 쓰지 않는다 | 수강생 |
| approved/ | 승인한 명세 업무이름-v번호.md. 같은 업무는 버전 번호가 가장 높은 파일을 쓴다 | 승인한 뒤에만 추가하고, 추가한 파일은 수정하지 않는다 |
| plans/ | 구현 계획 업무이름-v번호-plan.md. 어떤 파일을 어떤 순서로 만들지 적는다 | AI가 작성하고 사람이 확인한다 |
| contracts/ | 계약 문서. 서비스 함수의 이름, 입력, 결과, 오류 코드 | 사람이 확정한다 |
| common/결재상태.md | 일지 상태와 상태를 바꿀 수 있는 사람 | 사람이 확정한다 |
| design.md | 테이블설계서 | 승인한 뒤에만 수정한다 |
| scenarios/ | 화면 테스트 시나리오 | 사람이 확정한다 |
| examples/ | 명세에 새 기능을 추가한 예시 | 수정하지 않는다 |
| 산출물설명/ | 문서 앞부분에 들어가는 설명과 실습안내.md | 사람이 확인한다 |
| generated/ | 프로그램이 만든 문서 | 직접 수정하지 않는다. 명세를 수정하고 다시 만든다 |
| verification/ | 검증 결과 업무이름-v번호-result.md. 실제로 실행한 검사와 코드 검사의 판정을 적는다 | 실행한 뒤 작성한다 |
| checklists/ | 비교점검표 | 수강생 |
| legacy/ | 교육용으로 만든 기존 시스템 설계 문서 | 수정하지 않는다 |
| prompts/ | 실습에서 쓰는 프롬프트 | 수정하지 않는다 |
| CHK.md | 미결 기록 | 누구나 추가하고, 결정은 담당자가 한다 |
| worklog.md | 작업 기록 | 수강생 |

기준: 화면의 모양은 목업, 동작과 권한은 승인본을 따릅니다. 승인본과 다른 문서가 다르면 승인본이 맞습니다.

## 현황표
한 줄에 업무 하나를 적습니다. 업무마다 명세, 계획, 검증 결과 파일이 하나씩 있습니다. 상태는 사람이 적습니다. 계획, 테스트, 검증 결과 칸은 구현이 끝났을 때 AI가 적고 사람이 확인합니다.
이 시작 지점까지의 코드는 강사가 준비한 것이라 계획 파일이 없습니다. 직접 만든 계획은 자기 브랜치의 docs/plans에 있습니다.

| 업무 | 기능 | 먼저 만들 업무 | 상태 | 승인본 | 승인 (사람, 날짜) | 계획 | 테스트 | 검증 결과 | 관련 미결 |
|---|---|---|---|---|---|---|---|---|---|
| 고객사관리 | REQ-C02 고객사 등록, REQ-C01 고객사 목록과 상세, REQ-C03 고객사 수정과 사용 중지, REQ-C05 고객사 삭제 | — | 완료 | approved/고객사관리-v1.md | 영업지원팀장, 2026-09-21 | — | tests/test_reqC02_create.py, tests/test_reqC01_list.py, tests/test_reqC03_update.py, tests/test_reqC03_journal.py, tests/test_reqC05_delete.py | verification/고객사관리-v1-result.md |  |
| 영업일지관리 | REQ-03 영업일지 작성, REQ-01 영업일지 목록과 상세, REQ-04 영업일지 수정, REQ-12 영업일지 삭제 | 고객사관리 | 완료 | approved/영업일지관리-v2.md | 영업팀장, 2026-10-12 | — | tests/test_req03_create.py, tests/test_req01_list.py, tests/test_req04_edit.py, tests/test_req12_delete.py | verification/영업일지관리-v2-result.md |  |
| 결재 | REQ-05 영업일지 상신, REQ-06 영업일지 회수, REQ-07 영업일지 결재와 결재 대기 목록, REQ-08 영업일지 반려 | 영업일지관리 | 완료 | approved/결재-v2.md | 영업팀장, 2026-10-05 | — | tests/test_req05_submit.py, tests/test_req06_withdraw.py, tests/test_req07_approve.py, tests/test_req08_reject.py | verification/결재-v2-result.md | CHK-16 (REQ-05) |
| 공지사항 | REQ-N01 공지 목록과 상세, REQ-N02 공지 등록, REQ-N03 공지 삭제 | — | 승인, 구현 전 | approved/공지사항-v1.md | 영업지원팀장, 2026-10-12 | — | tests/test_reqN01_notice.py, tests/test_ui_notice.py | — |  |
| 일정관리 | REQ-S01 내 일정 목록과 상세, REQ-S02 일정 등록, REQ-S03 일정 삭제 | — | 승인, 구현 전 | approved/일정관리-v1.md | 영업팀장, 2026-10-12 | — | tests/test_reqS01_schedule.py, tests/test_ui_schedule.py | — |  |

## 문서 생성 명령
| 할 일 | 명령 |
|---|---|
| 문서 다섯 가지 만들기 | `python scripts/gen_docs.py` |
| 문서 하나만 만들기 | `python scripts/gen_docs.py --only 프로세스설계서` |
| 문서가 최신인지 확인하기 | `python scripts/gen_docs.py --check` |
