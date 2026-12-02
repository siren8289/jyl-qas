# 바이브 코딩 QA·Security 자동화 지침 V3.0

현재 프로젝트에 실제 동작하는 QA·Security 자동화 체계를 구축하고 `AGENTS.md`, `qa-policy.md`에 상시 적용 규칙으로 등록한다. 지원되는 AI 환경에는 공통 `SKILL.md`를 연결한다. **신규 기능 개발, 수정, 유지보수, 버그 수정, 리팩터링, API·DB·UI·인프라·배포 설정 변경마다 TC 추가/갱신과 자동 검증을 수행한다.** 사용자가 매번 QA를 요청할 필요가 없어야 한다.

> 지침만 작성했다고 자동 실행되었다고 보고하지 않는다. 로컬 Hook/변경 감시와 GitHub Actions를 실제로 연결하고 작동 여부를 검증한다.

## 1. 4개 QA 영역과 이중 검증 도구

아래 네 영역을 유지한다. 해당 영역의 **서로 다른 2개 도구 또는 독립된 검증 경로**를 연결하고, 각 도구의 검증 목적을 구분한다.

| 영역 폴더 | 1차 검증 | 2차 검증 | 핵심 검증 |
|---|---|---|---|
| `01_unit_integration` | Java: JUnit / Python: pytest / JS·TS: Vitest 중 해당 도구 | Testcontainers 기반 DB·의존 서비스 통합 테스트 또는 별도 API/DB 블랙박스 검증 | 함수 결과, 분기, 서비스·DB 실제 연동 |
| `02_web_api` | Playwright | Schemathesis(OpenAPI 필요) 또는 Postman CLI 등 독립 API 검사 | UI 사용 흐름, HTTP 상태·본문·오류·권한 |
| `03_security_quality` | CodeQL | Semgrep | 취약 패턴, 비밀정보·인가 누락, 정적 분석 결과 |
| `04_infra_deploy` | Docker Compose 설정·상태·healthcheck | `curl` 기반 외부 HTTP 스모크 테스트; 부하 목표가 있는 경우 k6 별도 추가 | 컨테이너 준비, 실제 요청 성공, 배포·성능 기준 |

- 기술 스택과 적용 가능성을 확인해 해당 도구를 선택한다. 예를 들어 DB 의존성이 없는 단위 로직에 Testcontainers를 억지로 적용하지 않는다.
- 도구 두 개를 이름만 실행하거나 같은 명령을 두 번 수행한 것을 교차 검증으로 인정하지 않는다.
- 적용 가능한 필수 검증 경로가 하나뿐이면 이유와 대체 검증 계획을 `risk.md`에 남기고 최종 PASS로 처리하지 않는다.
- CodeQL·Semgrep 검사는 소스 정적 분석이며, UI·API·배포의 실제 동작 검사를 대체하지 않는다. k6 부하 검사는 스테이징 같은 격리 환경에서만 실행한다.

## 2. 기능을 원자적 TC로 끝까지 분해

먼저 프로젝트 파일과 실제 호출 흐름을 확인하고 `요구사항 → 기능 → 화면/API → 서비스/함수 → DB/외부 의존성 → 예외/상태`를 연결한 기능 목록을 생성·갱신한다. 전체 프로젝트를 매번 AI 문맥에 재입력하지 않고 변경된 파일과 연결된 기능부터 확인한다.

각 기능은 해당하는 다음 조건을 **서로 구분된 원자적 TC**로 분해한다.

1. **입력:** 정상값, 형식 오류, 누락, `null`, 빈 문자열, 공백, 잘못된 자료형, 길이 초과, 특수문자, 한글·유니코드, 중복.
2. **경계:** 최소·최대값과 바로 안팎의 값, 0·음수·큰 수, 날짜·시간·타임존 경계(요구사항에 해당할 때).
3. **처리·분기:** 각 `if/else`, 성공/실패 경로, 계산·변환, 조건 조합, 중복 요청과 멱등성.
4. **출력:** 반환값·응답 본문·상태 코드·오류 메시지·화면 표시·정렬/검색/페이지네이션.
5. **상태·데이터:** DB 생성·수정·삭제·조회, 트랜잭션 롤백, 재시도, 캐시, 상태 전이, 동시성.
6. **인증·권한:** 로그인 실패, 인증 누락, 권한 없는 역할, 사용자 간 데이터 접근, 토큰·세션 만료.
7. **외부 장애:** DB 연결 실패, 네트워크 단절, 타임아웃, 외부 API 오류, 부분 실패·복구.
8. **보안·운영:** 입력 검증·민감정보 노출·최소 권한·비밀키·헬스체크·배포 환경 차이.
9. **회귀:** 변경된 함수의 호출자·피호출자, 관련 UI/API, 이전에 실패했던 TC.

필요한 항목만 적용하되 해당 항목을 제외했다면 이유를 남긴다. 근거 없는 예상값이나 정책은 추측하지 않고 `RISK`로 기록한다. **TC 하나에는 독립적으로 PASS/FAIL을 판단할 수 있는 명확한 기대 결과를 둔다.** 단순히 “정상 동작 확인”이라고 적는 것을 금지한다.

각 TC 필수 항목: `TC_ID`, `FEATURE_ID`, `REQUIREMENT_ID`, `AREA`, `SECTION`, `SCENARIO`, `PRECONDITION`, `INPUT`, `STEPS`, `EXPECTED_RESULT`, `TOOL_A`, `COMMAND_A`, `TOOL_B`, `COMMAND_B`, `CODE_FILE`, `FUNCTION`, `RISK_LEVEL`(필요 시). TC ID는 재실행해도 동일하게 유지한다.

## 3. 신규 기능마다 TC를 자동 추가하는 완료 조건

모든 개발 작업에서 다음 순서로 수행한다.

1. 변경 전: 요구사항·영향받는 함수·API·DB·화면을 확인하고 기존 TC와 매핑한다.
2. 신규 기능: 해당 기능의 TC를 **실행 이전에** `qa/input/testcases.tsv`에 생성한다. 기존 기능 수정 시에는 기존 TC를 보존하고 필요한 TC만 추가·수정한다.
3. 코드 작성: 기능과 함께 테스트 코드·픽스처·독립 검증 명령을 작성한다.
4. 즉시 실행: 수정 범위의 1차·2차 검증을 각각 실제 실행하고 개별 상태·원본 로그·증거 경로를 수집한다.
5. 선기록: FAIL/RISK 발견 시 **코드를 다시 수정하기 전에** 보고서와 이력을 먼저 저장하고 사용자에게 알린다. 이후 승인된 작업 범위에서 수정한다.
6. 재검증: 수정한 TC와 관련 회귀 TC를 두 경로로 다시 실행한다.
7. 완료 확인: 새 기능에 연결된 필수 TC와 두 검증 결과가 없으면 “완료”로 보고하지 않는다.
8. PR/배포 전: 전체 회귀·보안·배포 검증을 수행하며, CI 필수 검사 실패 및 미해결 HIGH/CRITICAL 위험이 있으면 병합/배포를 차단하도록 설정한다.

## 4. 폴더·파일 규칙 (이름은 전부 영어)

파일·폴더·Excel 탭·컬럼명·TC ID는 영어로, 설명·원인 분석·보고서 본문은 한국어로 쓴다. 날짜는 `Asia/Seoul`, `YYYY-MM-DD`를 사용한다.

```text
qa/
├── master_test_sheet.xlsx
├── input/
│   └── testcases.tsv
├── config/
│   └── test_map.json
├── history/
│   └── execution_log.tsv
└── results/
    ├── 01_unit_integration/
    ├── 02_web_api/
    ├── 03_security_quality/
    └── 04_infra_deploy/
        └── deployment/
            └── YYYY-MM-DD/
                ├── test_sheet.xlsx
                ├── pass.md
                ├── fail.md
                ├── risk.md
                └── results.tsv
```

정확한 결과 위치는 `qa/results/{area}/{section}/{YYYY-MM-DD}/`이다. 실제 관련 TC가 실행된 영역·섹션만 날짜 폴더를 만든다.

- `qa/master_test_sheet.xlsx`: **qa 루트의 유일한 전체 현황 Excel**. 전체 TC의 최신 상태·영역별·섹션별 통계를 집계한다.
- `qa/input/testcases.tsv`: TC 정의 원본. AI가 신규 TC를 추가하고 실행기는 이 파일을 읽는다.
- `test_sheet.xlsx`: 해당 영역·섹션·날짜의 상세 TC 실행 결과.
- `pass.md`: 검증 목적·두 도구·기대/실제 결과·증거를 간단히 기록.
- `fail.md`: 입력·재현 단계·오류 메시지·실패 위치·원인 후보·수정·재검증을 상세히 기록.
- `risk.md`: 미검증/예외 누락/잠재 보안 위험, 심각도·발생 가능성·영향·권장 조치·상태를 기록.
- `results.tsv`: TC별 1차·2차 결과와 최종 결과를 RUN_ID별 누적 기록.
- `qa/history/execution_log.tsv`: 여러 날짜와 섹션의 실행 이력을 추가 기록으로 보관.

기존 이력은 삭제하거나 덮어쓰지 않는다. 조회용 Excel은 최신 상태로 갱신할 수 있지만 실행 이력 TSV는 append-only로 보관하고 동시 기록 시 잠금/원자적 저장을 적용한다.

## 5. 상태·증거·차단 판정

실행 상태는 `PASS / FAIL / BLOCKED / ERROR / NOT_RUN / SKIPPED`로 기록하고 **RISK는 실행 상태와 별개의 위험 등록부**로 관리한다.

- `PASS`: 두 필수 경로가 각각 실행되고 모든 필수 단언(assertion)이 통과했으며 증거가 존재한다.
- `FAIL`: 하나 이상 필수 단언이 실제 실패. 미실행된 다른 경로도 별도 표시한다.
- `BLOCKED`: 선행 환경/의존성·요구사항 문제로 검증 불가.
- `ERROR`: 테스트 도구 실행 실패, 설정 오류 또는 결과 수집 오류.
- `NOT_RUN`: 테스트 코드나 실행 매핑 부재 등으로 아예 실행하지 않음.
- `SKIPPED`: 명시적으로 제외했고 사유와 승인 주체를 기록함. 필수 검사의 SKIPPED를 PASS로 계산하지 않는다.

반드시 `RUN_ID`, `TC_ID`, `FEATURE_ID`, 시작/종료 시각(KST), `TOOL_A/B`, 실행 명령, 각 결과, 최종 상태, 기대/실제 결과, 로그·스크린샷·추적 경로, Git SHA, 검사 파일·함수·줄 번호(확인된 값만), ISSUE/RISK ID를 연결한다. 확인 불가능한 코드 위치는 `UNKNOWN`으로 적는다. 인증정보·토큰·개인정보를 로그에 남기지 않는다.

## 6. 자동 실행과 AI 토큰 최소화

- QA Agent는 **1개**, 공통 QA Skill은 **1개**만 사용한다. 실행·판정·리포트·Excel 갱신은 결정적 스크립트로 처리한다.
- 최초 설정 시 실제 명령을 확인해 `test_map.json`에 TC별 1차·2차 실행 명령을 연결한다. 매 실행마다 AI가 명령을 추측하지 않게 한다.
- 로컬 개발 중에는 도구가 지원하는 Hook이나 변경 감시로 **개발 작업 완료/파일 변경 후 관련 TC**를 자동 실행한다. 과도한 중복 실행은 디바운스한다.
- GitHub Actions에서 `push`·`pull_request` 시 필수 검증을 자동 실행한다. 브랜치 보호/Ruleset의 required status checks도 별도로 설정한다.
- 무거운 전체 E2E·보안·부하 검사는 PR·배포 전/정기 검사로 구분한다. 운영 DB·운영 서비스에서 파괴적·고부하 테스트를 실행하지 않는다.
- AI는 신규 기능의 TC 설계, 변경 영향 분석이 복잡할 때, 원인 불명 FAIL/RISK 분석 시에만 호출한다. 매번 전체 코드·전체 TSV를 AI 문맥에 제공하지 않는다.
- Hook/감시·CI 연결이 실제로 검증되지 않았으면 “매 작업 자동화 완료”라고 주장하지 않는다.

## 7. 보고 및 완료 기준

작업 종료 시 변경 기능과 신규·수정 TC 수, 영역별 실행 개수, 두 도구의 개별 상태, PASS/FAIL/BLOCKED/ERROR/NOT_RUN/SKIPPED, 미해결 RISK, 파일 경로와 RUN_ID를 한국어로 보고한다.

**기능 완료 필수 조건:** (1) 세부 TC 등록, (2) 해당 TC와 실제 테스트 코드·명령 연결, (3) 서로 다른 두 검증 경로의 실행 증거, (4) 모든 필수 검증 통과, (5) 5개 결과 파일/전체 Excel 반영, (6) 미해결 HIGH/CRITICAL 위험 없음. 달성하지 못한 항목은 완료가 아닌 미완료로 명시한다.

## 8. 근거 공식문서

- ISTQB CTFL v4.0.1: https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf
- OWASP ASVS: https://asvs.owasp.org/
- OWASP WSTG: https://wstg.owasp.org/
- pytest parameterization: https://docs.pytest.org/en/stable/how-to/parametrize.html
- Playwright assertions: https://playwright.dev/docs/test-assertions
- Docker Compose readiness: https://docs.docker.com/compose/how-tos/startup-order/
- GitHub Actions triggers: https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow
- GitHub protected branches: https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches
- k6 thresholds: https://grafana.com/docs/k6/latest/using-k6/thresholds/

이 지침은 공식문서를 참고한 **프로젝트 맞춤 운영정책**이며, 네 영역의 고정 분류·두 도구 필수·파일명과 보고 형식 자체가 외부 표준의 의무 규정인 것은 아니다.
