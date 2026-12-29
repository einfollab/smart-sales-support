# 스마트영업지원시스템 실습 저장소

명세 기반 개발(SDD) 과정에서 사용하는 실습 저장소입니다.
화면은 Flask와 HTML, DB는 SQLite, 테스트는 pytest와 Playwright로 만듭니다.

## 브랜치와 시작 지점의 이름
| 이름 | 의미 | 예 |
|---|---|---|
| `step/섹션번호-start` | 그 섹션의 실습을 시작할 때의 상태. 앞 섹션의 실습을 끝내지 못했어도 여기에서 시작할 수 있다 | `step/08-start` |
| `practice-섹션번호` | 내가 작업하고 커밋하는 브랜치. `practice-06`은 섹션 13, 14, 15에서 결과를 비교할 때 다시 열므로 삭제하지 않는다 | `practice-08` |

```bash
git switch -c practice-08 step/08-start     # 섹션 8의 시작 지점에서 새 브랜치를 만든다
```

섹션을 시작할 때 위 명령을 입력하면 폴더의 파일이 그 섹션의 시작 상태로 바뀝니다. 하던 작업은 먼저 커밋합니다.
명령의 끝에 시작 지점을 적으므로 지금 어느 브랜치에 있어도 됩니다. main으로 먼저 옮기지 않습니다.
섹션 3의 시작 지점에는 파일이 56개 있습니다. 이후 시작 지점에는 앞 섹션에서 만든 파일이 더 들어 있습니다.

## 처음 한 번만 하는 준비
```bash
python -m venv .venv          # macOS·Linux: python3 -m venv .venv
# 가상환경 켜기  Windows(PowerShell): .venv\Scripts\Activate.ps1   macOS·Linux: source .venv/bin/activate
pip install -r requirements.txt
python db/migrate.py --with-demo     # DB를 만들고 데모 사원을 넣는다
```

## 실행과 테스트 (가상환경을 켠 터미널에서)
```bash
python -m app.main                   # 브라우저에서 http://127.0.0.1:5050 으로 접속한다. 종료는 Ctrl+C
python -m pytest                     # 전체 테스트를 실행한다
```

## 섹션 3의 예제
섹션 3의 시작 지점에는 Python과 Flask의 기본 동작을 설명하는 작은 예제가 `examples` 폴더에 있습니다. 우리가 만드는 프로그램에서는 사용하지 않으며, 섹션 6부터는 이 폴더가 없습니다.
```bash
python examples/hello.py             # 터미널에 인사말이 나온다
python examples/hello_flask.py       # 브라우저에서 http://127.0.0.1:5001/hello 와 /hi 로 접속한다. 종료는 Ctrl+C
```

## AI 개발 도구가 읽는 파일
| 파일 | 내용 |
|---|---|
| `AGENTS.md` | AI가 지킬 개발 규칙. Claude Code와 Codex가 새 대화를 시작할 때 읽는다. 섹션 6의 시작 지점에는 이 파일이 없다 |
| `.claude/settings.json` | Claude Code의 설정. 승인본(docs/approved)을 AI가 수정하지 못하게 막는다 |
| `.claude/skills` | 반복하는 일을 적어 둔 스킬. 섹션 20에서 직접 만든다 |

이 폴더에 `CLAUDE.md`를 만들면 Claude Code가 `AGENTS.md`를 읽지 않으므로 만들지 않습니다.

## 나중에 설치하는 도구
```bash
pip install pytest-playwright==0.10.0                               # 섹션 16 화면 테스트
playwright install chromium
pip install python-docx==1.2.0 openpyxl==3.1.5 pillow==13.0.0       # 섹션 18 문서 자동 생성
```

## 섹션별 시작 지점
| 파트 | 섹션 | 실습 내용 | 시작 지점 |
|---|---|---|---|
| 1 | 3~5 | 실행과 첫 커밋, AI 도구 사용법, 되돌리기 | `step/03-start` |
| 2 | 6 | 명세 없이 만들어 보기. 규칙 파일이 없는 상태로 시작한다 | `step/06-start` |
| 2 | 7 | 지시문과 개발 표준 | `step/07-start` |
| 3 | 8 | 말로 화면 목업 만들기 | `step/08-start` |
| 3 | 9 | 목업을 명세로 정리하기 | `step/09-start` |
| 3 | 10 | 명세를 맞추고 승인하기 | `step/10-start` |
| 3 | 11 | 테이블설계서 만들기 | `step/11-start` |
| 4 | 12 | 테스트를 확인하고 고객사 등록 만들기 | `step/12-start` |
| 4 | 13 | 고객사관리 만들기 | `step/13-start` |
| 4 | 14 | 영업일지관리 만들기 | `step/14-start` |
| 4 | 15 | 상신, 회수, 결재, 반려 만들기 | `step/15-start` |
| 4 | 16 | Playwright 화면 테스트 | `step/16-start` |
| 5 | 17 | 반려 사유를 필수로 바꾸기 | `step/17-start` |
| 5 | 18 | 명세로 문서 다섯 가지 만들기 | `step/18-start` |
| 5 | 19 | 유지보수: 본부장의 영업일지 조회 | `step/19-start`, 실습 19-4는 `step/19-wrong` |
| 5 | 20 | 변경 범위를 찾는 스킬 만들기 | `step/20-start` |
| 5 | 21 | 공지사항과 일정관리를 동시에 만들기 (강사 시연) | `step/21-start` |
| 5 | 22 | 개인 실습 (영업비용, 근태, 나의메뉴, 영업정보, 시스템) | `step/22-start` |

섹션 1은 강사의 시연을 보는 시간이고, 섹션 2에서는 프로그램을 설치합니다.
섹션 12의 시작 지점에는 섹션 12~15에서 통과시킬 테스트가 미리 들어 있습니다. 그래서 처음에는 많은 테스트가 실패합니다. 섹션을 끝낼 때마다 실패하는 테스트가 줄어듭니다.

## 자주 묻는 질문
- **시작 지점을 바꾼 뒤 화면에 오류가 나온다**: DB 구조가 달라졌기 때문입니다. 실행 중인 앱을 종료하고 `data/local.db`의 이름을 바꾼 다음 `python db/migrate.py --with-demo`를 다시 실행합니다.
- **파이썬 파일을 수정했는데 화면이 바뀌지 않는다**: Ctrl+C로 앱을 종료하고 다시 실행합니다. HTML과 CSS는 브라우저를 새로 고침하면 바로 반영됩니다.
- **5050 포트를 이미 사용하고 있다는 오류가 나온다**: 다른 포트로 실행합니다. PowerShell `$env:SSS_PORT=5051` / macOS·Linux `export SSS_PORT=5051`
- **한글이 깨진다**: PowerShell `$env:PYTHONUTF8=1` / 명령 프롬프트(cmd) `set PYTHONUTF8=1`
- **시작 지점에 앞 섹션의 결과가 들어 있다**: 모두 같은 상태에서 시작하려고 앞 섹션의 결과 예시를 넣었습니다. 내가 만든 결과는 내 브랜치에 그대로 남아 있습니다.

현재 지점: `step/13-start`
