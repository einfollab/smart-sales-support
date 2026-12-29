# 스마트영업지원시스템

영업사원이 고객사와 영업일지를 관리하는 웹 프로그램입니다. 지금은 로그인까지 만들어져 있습니다.
화면은 Flask와 HTML, DB는 SQLite, 테스트는 pytest로 만듭니다.

## 폴더
| 폴더 | 내용 |
|---|---|
| `app/ui` | 화면 (Flask Blueprint와 HTML 템플릿) |
| `app/services` | 업무 처리 |
| `app/repository` | DB 조회와 저장 |
| `db/migrations` | 테이블을 만드는 SQL. 새 테이블은 다음 번호의 파일을 추가한다 |
| `tests` | 자동 테스트 |
| `docs/received` | 고객사에서 받은 문서 |

## 실행과 테스트 (가상환경을 켠 터미널에서)
```bash
python db/migrate.py --with-demo     # DB를 만들고 데모 사원을 넣는다. SQL 파일을 추가했을 때도 다시 실행한다
python -m app.main                   # 브라우저에서 http://127.0.0.1:5050 으로 접속한다. 종료는 Ctrl+C
python -m pytest                     # 전체 테스트를 실행한다
```

## 자주 묻는 질문
- **파이썬 파일을 수정했는데 화면이 바뀌지 않는다**: Ctrl+C로 앱을 종료하고 다시 실행합니다. HTML과 CSS는 브라우저를 새로 고침하면 바로 반영됩니다.
- **5050 포트를 이미 사용하고 있다는 오류가 나온다**: 다른 포트로 실행합니다. PowerShell `$env:SSS_PORT=5051` / macOS·Linux `export SSS_PORT=5051`
- **한글이 깨진다**: PowerShell `$env:PYTHONUTF8=1` / 명령 프롬프트(cmd) `set PYTHONUTF8=1`

현재 지점: `step/06-start`
