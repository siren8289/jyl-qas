# JYL-QAS V3.1 — Vibe Coding QA & Security Automation Standard

| Item | Value |
|---|---|
| Framework | Jung Ye Lim QA & Security Automation Standard |
| Author / Maintainer | 정예림 (Jung Ye Lim) |
| GitHub | https://github.com/siren8289 |
| Version | V3.1 (3.1.0) |
| Revised Date | 2026-12-02 |
| Timezone | Asia/Seoul |
| License | All Rights Reserved |

**Copyright © 2026 Jung Ye Lim (정예림). All rights reserved.**

본 문서의 저작권 보호 대상인 창작적 표현과 구성은 관련 법령에 따라 보호된다. 법령이 허용하는 경우를 제외하고 사전 서면 허락 없는 무단 복제, 재배포, 저작권 표시 삭제, 제3자 명의 재출판, 상업적 이용·판매, 2차적저작물 제작 및 저작권 보호 대상 문서의 무단 데이터셋·AI 학습 활용을 허용하지 않는다. 외부 표준, 오픈소스, 제3자 저작물의 권리는 각각의 권리자에게 귀속되며 일반적 아이디어·방법론·기술 원칙에 독점권을 주장하지 않는다. `LICENSE` 참조.

## 1. 목적 및 상시 적용
No Test, No Completion. No Evidence, No PASS. No Silent Failure. No Unverified Deployment. Evidence over Assumption.

모든 신규 기능 개발, 수정, 유지보수, 버그 수정, 리팩터링, UI/API/DB/인프라/배포 설정·의존성 변경마다 TC 추가/갱신 및 자동 검증을 수행한다. 사용자가 매번 QA를 요청할 필요가 없어야 한다. 대상 프로젝트에 `AGENTS.md`, `qa-policy.md`를 상시 적용하고 지원되는 AI 환경에 공통 `SKILL.md`를 연결한다. 문서 작성만으로 자동 실행되었다고 보고하지 않는다. 로컬 Hook/변경 감시와 GitHub Actions를 실제 연결하고 검증한다.

## 2. Four-Domain Dual Verification
| AREA | TOOL_A | TOOL_B | Scope |
|---|---|---|---|
| 01_unit_integration | JUnit / pytest / Vitest | Testcontainers 또는 독립 API/DB 블랙박스 | 함수 결과, 분기, 서비스·DB 실제 연동 |
| 02_web_api | Playwright | Schemathesis(OpenAPI 필요) / Postman CLI | UI 흐름, HTTP 상태·본문·오류·권한 |
| 03_security_quality | CodeQL | Semgrep | 취약 패턴, 비밀정보·인가 누락, 정적 분석 |
| 04_infra_deploy | Docker Compose 설정·상태·healthcheck | curl 외부 HTTP 스모크; 성능 요구 시 k6 추가 | 준비 상태, 실제 요청, 배포·성능 기준 |

기술 스택과 적용 가능성을 확인한다. DB 의존성이 없는 로직에 Testcontainers를 억지로 적용하지 않는다. 동일 명령 반복 또는 이름만 실행하는 것은 교차 검증이 아니다. 적용 가능한 필수 경로가 하나뿐이면 사유와 대체 계획을 risk.md에 기록하고 최종 PASS 금지. CodeQL·Semgrep 정적 분석은 실제 동작 검사를 대체하지 않는다. 필요 시 Secret/Dependency Scanning, DAST 추가. k6는 승인된 격리 환경에서만 실행한다.

## 3. Atomic Test Case Design
파일과 실제 호출 관계를 확인하고 `Requirement → Feature → UI/API → Service/Function → DB/Dependency → Exception/State → TC → Evidence`를 연결한 목록을 생성·갱신한다. 변경 파일과 연결된 기능부터 확인한다.

각 기능은 다음 해당 조건을 독립적으로 PASS/FAIL 판정할 수 있는 원자적 TC로 분리한다.

1. 입력: 정상값, 형식 오류, 누락, null, 빈 문자열, 공백, 잘못된 자료형, 길이 초과, 특수문자, 한글·유니코드, 중복.
2. 경계: 최소·최대 및 바로 안팎, 0·음수·큰 수, 날짜·시간·타임존 경계.
3. 처리·분기: if/else, 성공/실패, 계산·변환, 조건 조합, 중복 요청·멱등성.
4. 출력: 반환값·응답 본문·상태 코드·오류 메시지·화면 표시·정렬/검색/페이지네이션.
5. 상태·데이터: CRUD, 롤백, 재시도, 캐시, 상태 전이, 동시성.
6. 인증·권한: 로그인 실패, 인증 누락, 권한 없는 역할, 사용자 간 접근, 토큰·세션 만료.
7. 외부 장애: DB 연결 실패, 네트워크 단절, 타임아웃, 외부 API 오류, 부분 실패·복구.
8. 보안·운영: 입력 검증, 민감정보 노출, 최소 권한, 비밀키, 헬스체크, 배포 환경 차이.
9. 회귀: 호출자·피호출자, 관련 UI/API, 이전 실패 TC.

제외 항목은 사유를 남긴다. 근거 없는 기대값·정책은 추측하지 않고 RISK로 등록한다. 단순히 ‘정상 동작 확인’이라는 기대 결과는 금지한다.

TC 필수 필드: `TC_ID`, `FEATURE_ID`, `REQUIREMENT_ID`, `AREA`, `SECTION`, `SCENARIO`, `PRECONDITION`, `INPUT`, `STEPS`, `EXPECTED_RESULT`, `TOOL_A`, `COMMAND_A`, `TOOL_B`, `COMMAND_B`, `CODE_FILE`, `FUNCTION`, `RISK_LEVEL`(필요 시). 동일 TC의 ID는 재실행 시 유지한다.

## 4. Development Lifecycle
1. 변경 전 요구사항 및 영향 함수·API·DB·화면을 확인하고 기존 TC와 매핑한다.
2. 신규 TC는 실행 이전에 `qa/input/testcases.tsv`에 생성한다. 기존 TC를 보존하고 필요한 TC만 추가·수정한다.
3. 기능과 함께 테스트 코드, 픽스처, 독립 검증 명령을 작성한다.
4. 변경 범위의 1차·2차 검증을 실제로 실행하고 개별 상태·원본 로그·증거를 수집한다.
5. FAIL/RISK 발견 시 코드를 다시 수정하기 전에 보고서와 이력을 저장하고 사용자에게 알린다. 승인 범위 내에서 수정한다.
6. 수정 TC와 관련 회귀 TC를 두 경로로 재검증한다.
7. 신규 기능의 필수 TC 및 두 경로 결과가 없으면 완료로 보고하지 않는다.
8. PR/배포 전 전체 회귀·보안·배포 검증을 실행하고 필수 CI 검사 실패 및 미해결 HIGH/CRITICAL 위험이 있으면 병합/배포를 차단한다.

## 5. Directory & Artifacts
파일·폴더·Excel 탭·컬럼명·TC ID는 영어, 설명·원인·보고서 본문은 한국어. 날짜는 Asia/Seoul YYYY-MM-DD.

```
project/
├── AGENTS.md
├── qa-policy.md
├── skills/jyl-qas/SKILL.md
├── .github/workflows/qa.yml
└── qa/
    ├── master_test_sheet.xlsx
    ├── input/testcases.tsv
    ├── config/test_map.json
    ├── scripts/
    ├── history/execution_log.tsv
    └── results/
        ├── 01_unit_integration/
        ├── 02_web_api/
        ├── 03_security_quality/
        └── 04_infra_deploy/
            └── deployment/YYYY-MM-DD/
                ├── test_sheet.xlsx
                ├── pass.md
                ├── fail.md
                ├── risk.md
                ├── results.tsv
                └── evidence/
```

정확한 결과 경로: `qa/results/{area}/{section}/{YYYY-MM-DD}/`. 실제 관련 TC가 실행된 영역·섹션만 날짜 폴더를 생성한다. Skill 위치는 AI 환경에 맞게 조정한다.

- master_test_sheet.xlsx: 제공된 6열 입력·제출 양식. 실행 후 Test_Cases 탭의 결과 칸만 갱신하고 다른 탭·수식은 보존한다. Excel 원본 배포나 공개 업로드는 자료 이용 조건을 따른다.
- testcases.tsv: TC 정의 원본. test_map.json: 실제 명령 매핑.
- test_sheet.xlsx: 날짜·영역·섹션별 상세 결과.
- pass.md: 검증 목적, 두 도구, 기대/실제 결과, 증거.
- fail.md: 입력, 재현 단계, 오류, 실패 위치, 원인 후보, 수정 및 재검증.
- risk.md: 미검증/예외 누락/잠재 보안 위험, 심각도·가능성·영향·권장 조치·상태.
- results.tsv: TC별 A/B 및 최종 결과를 RUN_ID별 누적.
- execution_log.tsv: 여러 날짜·섹션의 전체 실행 이력을 append-only 저장.

기존 이력 삭제·덮어쓰기 금지. Excel은 최신 상태로 갱신 가능. TSV 동시 기록 시 잠금, 파일 갱신 시 원자적 저장, CI 결과의 영속적 보관 및 보존 기간 확인.

## 6. Execution Status & Risk
| Status | Definition |
|---|---|
| PASS | 두 필수 경로 각각 실행, 모든 필수 단언 통과, 증거 존재 |
| FAIL | 하나 이상의 필수 단언 실제 실패; 다른 경로 상태 별도 기록 |
| BLOCKED | 선행 환경/의존성/요구사항 문제로 검증 불가 |
| ERROR | 도구 실행/설정/결과 수집 오류 |
| NOT_RUN | 테스트 코드/매핑 부재 등으로 미실행 |

종료 코드만으로 통과 판정하지 않고 필수 단언 실행과 결과를 확인한다. RISK는 실행 상태와 별개 위험 등록부. 심각도는 CRITICAL(중대 침해·데이터 손실·서비스 마비), HIGH(핵심 기능 장애·권한 위반·중요 정합성 훼손), MEDIUM(일부 기능·사용자 경험 영향), LOW(제한적 영향·개선 필요)로 구분한다.

위험 필드: RISK_ID, FEATURE_ID, RELATED_TC_ID, SEVERITY, LIKELIHOOD, IMPACT, DESCRIPTION, ROOT_CAUSE, RECOMMENDATION, OWNER, STATUS, DETECTED_AT, RESOLVED_AT. 원인 후보와 확정 원인을 구분한다.

risks.tsv는 별도 위험 등록부다. 미해결 HIGH·CRITICAL을 최종 게이트에 반영하지만 등록부를 risk.md에 복사하지 않는다. FAIL/ERROR는 fail.md에, PASS가 아닌 결과는 risk.md에 기록한다. 로컬 커밋·푸시는 실패 증거 저장도 허용하며, 엄격한 합격 판정은 CI와 PR/배포에서 적용한다.

## 7. Evidence & Traceability
RUN_ID, TC_ID, FEATURE_ID, REQUIREMENT_ID, STARTED_AT, FINISHED_AT(KST), TOOL_A/B, COMMAND_A/B, STATUS_A/B, FINAL_STATUS, EXPECTED_RESULT, ACTUAL_RESULT, LOG_PATH, SCREENSHOT_PATH, TRACE_PATH, GIT_SHA, CODE_FILE, FUNCTION, LINE_NUMBER, ISSUE_ID, RISK_ID를 기록한다. 확인 불가능한 코드 위치는 UNKNOWN, 해당 없는 증거 유형은 N/A(필요 시 사유). 존재하지 않는 증거를 생성했다고 보고하지 않는다. 인증정보, 토큰, 비밀키, 개인정보를 로그에 남기지 않는다.

## 8. Automation & AI Context Optimization
- QA Agent 1개, 공통 QA Skill 1개. 실행·판정·리포트·Excel은 결정적 스크립트로 처리한다.
- 최초 실제 명령 확인 후 test_map.json에 A/B 명령을 연결한다. 매번 명령을 추측하지 않는다.
- 로컬 개발 완료/파일 변경 후 관련 TC를 Hook/감시로 자동 실행하고, commit/push 전 검사도 프로젝트에 맞게 연결한다. 디바운스 및 QA 결과 경로 감시 제외로 중복·재귀 실행을 방지한다.
- GitHub Actions push/pull_request 필수 검사, 필요 시 workflow_dispatch/schedule. Branch Protection/Ruleset의 required status checks를 별도 설정한다. 실제 실행·실패 차단을 검증하고 실패 증거도 보관한다.
- 무거운 전체 E2E·보안·부하 검사는 PR·배포 전/정기 검사로 구분한다. 운영 DB·서비스의 파괴적·고부하 테스트 금지.
- AI는 신규 TC 설계, 복잡한 영향 분석, 원인 불명 FAIL/RISK 분석, 커버리지 보완에만 필요한 문맥을 사용한다. 전체 코드·TSV 반복 입력 금지.
- 변경 감지, TC 검색, 명령 실행, 결과 수집, 판정, 로그, Excel, 이력, Quality Gate는 실행기가 처리한다.
- 실제 Hook/감시·CI 검증 전에는 매 작업 자동화 완료라고 주장하지 않는다.

## 9. Quality Gate & Report
완료 조건: 요구사항 및 영향 분석, 원자적 TC 등록, 실제 테스트·명령 연결, 두 독립 검증 경로의 실행 증거와 모든 필수 단언 PASS, 회귀 PASS, 5개 결과 파일과 전체 Excel 반영, append-only 이력 보존, 미해결 HIGH/CRITICAL 위험 없음, PR/배포 시 필수 CI 통과. 자동화 자체의 완료 조건은 Hook/감시 작동, Actions 실제 실행, 실패 병합 차단, 배포 차단, 영속 이력 보존 확인까지 포함한다.

작업 종료 보고(한국어): Framework/Version, RUN_ID, Git SHA, 변경 기능, 신규·수정 TC 수, 영역별 실행 개수, A/B 개별 상태, PASS/FAIL/BLOCKED/ERROR/NOT_RUN 수, 미해결 RISK, 파일·증거 경로, Quality Gate 및 완료/미완료. 미달 항목은 완료가 아닌 미완료로 명시한다.

## 10. Attribution
프레임워크 전용 정책, 직접 작성한 실행 스크립트·테스트 템플릿, 보고서, Excel Metadata 및 배포 문서에 JYL-QAS V3.1, Copyright © 2026 Jung Ye Lim, GitHub 및 LICENSE 정보를 유지한다. 기존 프로젝트와 제3자 코드의 저작권 및 라이선스를 변경하지 않는다. 버전 변경 이력을 관리한다.

## 11. Official References
- ISTQB CTFL v4.0.1: https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf
- OWASP ASVS: https://asvs.owasp.org/
- OWASP WSTG: https://wstg.owasp.org/
- pytest parameterization: https://docs.pytest.org/en/stable/how-to/parametrize.html
- Playwright assertions: https://playwright.dev/docs/test-assertions
- Docker Compose readiness: https://docs.docker.com/compose/how-tos/startup-order/
- GitHub Actions triggers: https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow
- GitHub protected branches: https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches
- k6 thresholds: https://grafana.com/docs/k6/latest/using-k6/thresholds/

공식문서를 참고한 프로젝트 맞춤 운영정책이며 네 영역, 두 도구 필수, 파일 구조·보고 형식은 외부 표준의 의무 규정이나 공식 인증이 아니다.

**Quality by Design. Security by Default. Evidence by Execution.**

Copyright © 2026 Jung Ye Lim (정예림). All rights reserved.
