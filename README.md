# JYL-QAS 3.2.2

**정예림 (Jung Ye Lim)의 QA & Security Automation Standard**

이전 버전 원문 보관 + Python 표준 라이브러리로 실행하는 QA 설치본입니다. 정책은 V3.1을 유지하고 실행 도구는 3.2.2입니다. Copyright © 2026 Jung Ye Lim. All Rights Reserved.

## 버전별 자료

| 버전 | 구성 | 사용 |
|---|---|---|
| [초기 TSV 스타터](docs/versions/initial-tsv/) | 당시 ZIP, SETUP_PROMPT 원본 | 당시 패키지 보관. 현재 설치에는 3.2 권장 |
| [V2.5](docs/versions/v2.5/) | 원문 전문 포함 PDF, 추출 텍스트 | AI 에이전트에 원문을 전달하는 정책 버전 |
| [V3.0](docs/versions/v3.0/) | 지침 MD, 공식문서 가이드, PoC 명세 | 4영역·원자적 TC·이중 검증 정책 |
| [V3.1](docs/versions/v3.1/) | 기존 `jyl-qas-v3.1.0.zip` 원본 | 저작권·작성자·증거·완료 기준 정책 |
| [V3.2](docs/versions/v3.2/) | 현재 저장소 설치/실행 도구 | 아래 명령으로 설치·검증 |
| [V3.2.2 상세 변경점](3.2.2/) | 최초 7개 피드백 적용 결과, 설치·업데이트, 검증 범위 | Excel 기반 최신 설치 안내 |

[변경 이력](CHANGELOG.md) · [출처 및 원본 SHA-256](docs/versions/manifest.json) · [정책](qa-policy.md) · [도구 연결](docs/ADAPTERS.md) · [검증 현황](docs/VALIDATION.md)

V1.0·V2.0은 채팅/메모 검색에서 원문을 찾지 못했으므로 만들지 않았습니다. 초기 TSV 스타터에 임의의 버전 번호를 부여하지 않았습니다. 이전 ZIP에 포함된 결과는 당시 예시이며 이번 실행 결과가 아닙니다.

## 내려받고 자체 실행

Python **3.10 이상**과 Git이 필요합니다. Mac/Linux에서는 `python3`, Windows에서는 `py`를 사용할 수 있습니다. 외부 Python 패키지 설치는 필요 없습니다. Windows에서 IANA 시간대 데이터가 없다면 `py -m pip install tzdata`가 필요합니다.

1. GitHub의 **Code → Download ZIP**으로 내려받고 압축을 풉니다. 또는:

```bash
git clone https://github.com/siren8289/jyl-qas.git
cd jyl-qas
python3 qa/scripts/run.py
```

이 명령은 프레임워크의 단위 검증과 별도 프로세스 검증을 실행합니다. 실제 서비스의 UI/API/보안/배포 검증은 대상 프로젝트 연결 후 수행합니다.

Git Hook도 쓰려면 저장소 루트에서:

```bash
# ZIP으로 받았다면 먼저 git init
python3 setup.py --self
```

## 내 프로젝트에 설치

```bash
# jyl-qas 폴더에서 실행. 대상 폴더는 별도로 존재하는 프로젝트입니다.
python3 setup.py --target /absolute/path/to/my-project
```

대상 프로젝트가 아직 Git 저장소가 아니면 먼저 대상 폴더에서 `git init`을 실행합니다. 로컬 안내 Hook 없이 파일만 설치하려면 `--no-hooks`를 추가합니다. 공백이 있는 경로는 따옴표로 감싸세요.

설치 내용:

- `AGENTS.md`·`CLAUDE.md`에 정책 추가, 기존 내용 보존
- `qa-policy.md`, 공통 QA 지침, `.agents/skills/`·`.claude/skills/` 프로젝트별 연결
- 실행기·변경 감시기·실행 명령 설정·위험 등록부
- `pre-commit`·`pre-push` Hook 및 GitHub Actions

**설치 후 제공받은 Excel의 사본을 `qa/master_test_sheet.xlsx`에 놓으세요.** 로컬 커밋·푸시는 허용되며, CI 통과에는 실제 테스트 매핑이 필요합니다.

> [!WARNING]
> **주의:** `qa/master_test_sheet.xlsx`를 폴더에 넣지 않으면, 기존 `qa/input/testcases.tsv`가 남아 있는 프로젝트(또는 본 저장소)에서는 실행기가 **TSV 입력으로 자동 전환해 검증**합니다. (두 파일이 모두 없으면 Excel 파일을 배치하라는 오류로 중단됩니다.) Excel 기준으로 검증하려면 반드시 `qa/master_test_sheet.xlsx`를 먼저 배치하세요.

> qa-policy.md를 읽고 Excel에 프로젝트 TC를 작성한 뒤, qa/config/test_map.json에 Excel ID별 독립 A/B 검증을 연결해 주세요. 입력 TSV는 만들지 마세요. 실행 후 미실행 항목과 남은 위험을 구분해 보고해 주세요.

기존 정책·실행기·Hook과 충돌하면 설치가 중단됩니다. 기존 LICENSE는 보존됩니다. 에이전트 지침은 동작을 유도하며, 실행 강제는 Hook·감시·CI가 담당합니다. 모든 AI 제품의 자동 인식을 보장하지 않습니다.

## 평소 사용

대상 프로젝트 루트에서:

```bash
python3 qa/scripts/run.py       # 전체 회귀 및 이중 검증
python3 qa/scripts/watch.py     # 파일 변경 후 자동 실행, Ctrl+C 종료
```

### Excel 입력과 실행 명령

1. 제공받아 다운로드한 양식의 사본을 `qa/master_test_sheet.xlsx`에 놓습니다. `Test_Cases` 시트의 6열(ID·분류·목적·절차·기대 결과·결과)은 그대로 두고 이 프로젝트에 맞게 TC를 작성합니다. 실행 전 결과 칸을 비워두지 말고 `NOT_RUN`으로 입력합니다.
2. 실행기는 Excel에 있는 행만 TC로 읽습니다. 입력 TSV의 작성이나 ID 이중 등록은 필요 없습니다. 기존 프로젝트에 `qa/input/testcases.tsv`가 있더라도 Excel을 놓으면 TSV는 읽지 않습니다. **반대로 `qa/master_test_sheet.xlsx`를 넣지 않으면 기존 `qa/input/testcases.tsv`가 있을 때 호환 모드로 TSV 자동 검증이 수행되므로**, Excel 기반 검증을 원한다면 반드시 `qa/master_test_sheet.xlsx`를 배치해야 합니다. (Excel과 TSV가 모두 없으면 실행이 차단됩니다.)
3. `qa/config/test_map.json`에는 Excel ID별 A/B 명령을 연결합니다. 필요하면 같은 항목의 `metadata`에 `REQUIREMENT_ID`, `FEATURE_ID`, `AREA`, `SECTION`을 적습니다. 명령 미연결은 `NOT_RUN`, 영역 미지정은 `unclassified`로 기록합니다. A/B는 같은 TC의 독립 검증 두 경로입니다.
4. 실행하면 `Test_Cases`의 결과 칸만 갱신합니다. 기존 시트·열·서식과 Summary 수식은 유지합니다. 요약 수치는 Excel에서 파일을 열어 재계산합니다. FAIL/ERROR는 `fail.md`에, PASS가 아닌 결과는 `risk.md`에도 기록합니다. `risks.tsv`는 별도 등록부이며 미해결 HIGH·CRITICAL은 게이트에만 반영합니다.

감시는 실행 중인 동안만 작동합니다. 로컬 Hook은 안내만 하고 결과 파일을 바꾸거나 커밋·푸시를 차단하지 않습니다. 검증은 스테이징 전에 수동 실행하거나 감시를 이용하세요. 이전 버전 Hook이 남아 있으면 새 설치 명령을 다시 실행해 JYL-QAS 관리 Hook을 갱신합니다.  신규 TC의 의미와 기대 결과는 AI/개발자가 요구사항을 근거로 설계해야 합니다. 이 도구가 임의로 TC를 생성하지 않습니다.

출력: 제공 양식이 있는 경우 해당 Excel의 결과 칸, `qa/results/{area}/{section}/{KST-date}/`의 Excel·pass.md·fail.md·risk.md·results.tsv, `qa/history/execution_log.tsv`, 원본 로그. 같은 날 재실행해도 RUN_ID와 과거 이력이 유지됩니다.

A/B 중 FAIL·ERROR·BLOCKED·NOT_RUN이 있거나 미해결 HIGH/CRITICAL 위험이 있으면 종료 코드가 0이 아닙니다. 명령 성공만으로 PASS를 기록하지 않습니다. 단언 결과 JSON이 필요합니다. [연결 규약](docs/ADAPTERS.md)을 확인하세요.

## GitHub 연결

설치된 프로젝트를 GitHub에 올리면 push/PR/수동 실행 시 `JYL-QAS / quality-gate`가 실행됩니다. 실패해도 결과를 Actions Artifact로 90일 보관합니다. 장기 보존은 만료 전에 별도 보관해야 합니다. 다른 CI 실행의 이력은 각각의 Artifact에 있으며 자동 합쳐지지 않습니다.

Settings → Branches 또는 Rulesets에서 `quality-gate`를 필수 검사로 지정해야 서버에서 병합을 차단합니다. 배포 workflow에는 이 검사를 `needs`로 연결하세요. 파일 설치만으로 원격 보호 설정이나 배포 차단이 활성화되지는 않습니다.

팀 저장소에는 확인한 결과 MD·TSV·팀 결과 Excel을 커밋하고 README에서 링크할 수 있습니다. 원본 제공 양식 그대로의 재게시와 고객 정보·토큰·내부 데이터를 포함한 자료 공개는 금지합니다. 자동 수집한 원본 로그는 기본 제외되므로 필요한 증거만 별도로 익명화해 제출하거나 허용된 Actions Artifact 링크를 사용하세요. 기존 프로젝트에 상위 경로/전역 ignore가 있으면 `git check-ignore -v <파일>`로 확인하세요.

## 제거 및 한계

기존 Hook을 덮어쓰지 않습니다. 제거할 때는 `# JYL-QAS managed hook`이 있는 Hook만 제거하고 프로젝트별로 추가한 파일과 정책 블록을 검토하세요. QA 산출물은 실행 증거이므로 임의 삭제하지 마세요.

현재 실행기는 안전하게 전체 TC를 재실행합니다. 변경 영향 기반 부분 실행, CodeQL/Semgrep/Playwright/Docker의 서비스별 연결은 프로젝트별 설정입니다. 명령은 shell=False로 실행하지만 저장소의 등록 명령 자체는 코드 실행이므로 신뢰하는 프로젝트에서만 사용합니다. 비밀값을 INPUT/명령 인자로 기록하지 마세요. 로그 마스킹은 보조 수단입니다.
