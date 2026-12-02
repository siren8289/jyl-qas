# QA Automation Lab — PRD + 기능 명세서

**문서 버전:** v0.1  | **상태:** Draft (PoC 설계 예시)  | **작성일:** 2026-11-18  
**작성자:** 정예림  | **프로젝트 목적:** 명세서 → Excel TC → AI 자동화 → 실행 결과 → 평가를 실습한다.

> **중요:** 이 문서는 개발·테스트를 위한 *설계 기준*입니다. 서비스 구현, GitHub Actions 연결, 자동화 실행은 아직 확인되지 않았습니다. Excel 결과는 전부 `NOT_RUN`입니다.

## 1. PRD: 왜 만드는가?

- **문제:** 코드를 먼저 만들면 정상 동작만 확인하고 오류·권한·데이터 검증을 놓치기 쉽다.
- **대상:** QA 자동화를 처음 배우는 개인 학습자.
- **목표:** 회원가입·로그인·할 일 CRUD를 개발하며, 명세서의 요구사항을 TC에 연결한다.
- **이번 범위:** 회원가입, 로그인, 로그아웃, 내 할 일 생성·조회·수정·삭제, 자동화 PoC, 실행 보고서.
- **제외:** 실제 결제·메일 발송·관리자 기능·운영 서비스 배포·성능 부하 시험 — N/A (초보 PoC 범위 밖).
- **제안 기술:** React + Vite(화면), FastAPI(서버/OpenAPI), SQLite(로컬 DB), pytest, Playwright, Schemathesis, CodeQL, Semgrep, Docker Compose, GitHub Actions. 실제 구현 스택에 따라 AI가 검토 후 조정한다.

## 2. 기능 명세: 무엇을 만들고 어떻게 동작하는가?

| 요구사항 | 기능 | 화면 | 규칙 | API | 성공 기준 |
|---|---|---|---|---|---|
| FR-01 | 회원가입 | SCR-02 | RULE-01, 02 | API-01 | 신규 계정 1건 생성, HTTP 201, 로그인 화면 이동 |
| FR-02 | 로그인 | SCR-03 | RULE-03 | API-02 | 유효 계정으로 HTTP 200, 세션 생성, 할 일 목록 이동 |
| FR-03 | 로그아웃 | SCR-04 | RULE-03 | API-03 | 세션 무효화, HTTP 204, 로그인 화면 이동 |
| FR-04 | 할 일 생성 | SCR-04 | RULE-04, 05 | API-05 | 내 할 일 1건 생성, HTTP 201 |
| FR-05 | 할 일 조회 | SCR-04/05 | RULE-05 | API-06, 07 | 내 할 일만 반환, HTTP 200 |
| FR-06 | 할 일 수정 | SCR-05 | RULE-04, 05 | API-08 | 수정된 값 반영, HTTP 200 |
| FR-07 | 할 일 삭제 | SCR-05 | RULE-05 | API-09 | 삭제 성공 HTTP 204, 재조회 HTTP 404 |

### UI / IA (화면 정보 구조)

| 화면 | URL | 표시 내용 | 접근 권한 |
|---|---|---|---|
| SCR-01 | `/` | 시작 화면·로그인/가입 버튼 | 누구나 |
| SCR-02 | `/signup` | 이메일·비밀번호·가입 버튼 | 비로그인 |
| SCR-03 | `/login` | 이메일·비밀번호·로그인 버튼 | 비로그인 |
| SCR-04 | `/tasks` | 목록·새 항목·로그아웃 | 로그인 |
| SCR-05 | `/tasks/:id` | 상세·수정·삭제 | 소유자만 |

### User Flow / Use Case (쉽게 따라 보는 흐름)

- **UF-01 / UC-01 회원가입:** 홈 → 회원가입 입력 → 형식 검사 → 중복 확인 → 계정 생성 → 로그인 화면. 중복이면 오류 안내, DB 생성 없음.
- **UF-02 / UC-02 로그인:** 로그인 입력 → 계정 인증 → 세션 생성 → 내 할 일 목록. 잘못된 정보는 오류 안내, 세션 생성 없음.
- **UF-03 / UC-03 CRUD:** 로그인 → 할 일 등록 → 목록 확인 → 내용 수정 → 삭제. 다른 사람의 할 일은 볼 수 없음.

### Business Rules (처리 기준)

- **RULE-01 이메일:** 이메일 양끝 공백 제거, 소문자로 저장, 형식 검사, 동일 이메일 중복 불가. 중복 HTTP 409.
- **RULE-02 비밀번호:** 영문·숫자·특수문자 각각 1개 이상, 8~64자. 평문 DB 저장 금지.
- **RULE-03 인증:** 로그인 성공 시 HttpOnly 세션 쿠키, 유효 기간 30분(고정). 미인증 요청 HTTP 401. 로그아웃 시 현재 세션 무효화.
- **RULE-04 할 일 제목:** 앞뒤 공백 제거 후 1~80자. `description` 0~500자, `status`는 `TODO` 또는 `DONE`. 조건 위반 HTTP 422.
- **RULE-05 데이터 소유권:** 조회·수정·삭제는 소유자에게만 허용. 타인 소유·없는 항목은 HTTP 404, DB 변경 없음.
- **RULE-06 응답:** 성공 및 실패 메시지는 한국어로 표시, API는 JSON 본문(204는 본문 없음). 세부 오류 코드는 구현 시 확정.

### 비기능 요구사항(NFR)

- **NFR-01 보안:** 비밀번호는 안전한 단방향 해시로만 저장하고, 세션 쿠키에는 HttpOnly를 적용하며 운영 HTTPS에서는 Secure를 사용한다. 화면 출력은 안전하게 인코딩하여 스크립트가 실행되지 않도록 한다. 다른 계정의 데이터 접근을 차단한다.
- **NFR-02 호환성:** 최신 Chromium 기반 브라우저에서 기본 기능 동작 확인. Safari 등 추가 브라우저는 Phase 2 (N/A - 입문 PoC 범위 외).
- **NFR-03 성능:** 정량 부하 목표는 Phase 2에서 수립 (N/A - 운영 트래픽/스테이징 미준비).
- **NFR-04 로그:** 패스워드·세션 쿠키·토큰·개인정보 평문은 QA 증거 및 애플리케이션 로그에 저장하지 않는다.

### 화면 상태(UI States) / 예외

- 가입/로그인: 기본 → 제출 중(버튼 잠금) → 성공(이동) 또는 오류(입력 오류 안내).
- 할 일: 로딩 → 빈 목록 또는 결과 목록 → 등록/수정/삭제 결과 안내.
- 네트워크 단절: 현재 입력 유지, 실패 안내, 재시도 가능. 자동 중복 저장 금지(실행 기준 설계 필요: **RISK-01**).

## 3. DB · API · 테스트 포인트

**DB:** `users(id, email UNIQUE, password_hash, created_at)`, `sessions(id, user_id, expires_at)`, `tasks(id, user_id, title, description, status, created_at, updated_at)`; `tasks.user_id` → `users.id` (외래키). 실제 보존 기간·운영 로그 정책 N/A (운영 배포 제외).

| API | Method | URL | 인증 | 기대 코드 |
|---|---|---|---|---|
| API-01 | POST | `/api/v1/auth/signup` | 불필요 | 201 / 409 / 422 |
| API-02 | POST | `/api/v1/auth/login` | 불필요 | 200 / 401 / 422 |
| API-03 | POST | `/api/v1/auth/logout` | 필요 | 204 / 401 |
| API-04 | GET | `/api/v1/auth/me` | 필요 | 200 / 401 |
| API-05 | POST | `/api/v1/tasks` | 필요 | 201 / 401 / 422 |
| API-06 | GET | `/api/v1/tasks` | 필요 | 200 / 401 |
| API-07 | GET | `/api/v1/tasks/{id}` | 필요 | 200 / 401 / 404 |
| API-08 | PATCH | `/api/v1/tasks/{id}` | 필요 | 200 / 401 / 404 / 422 |
| API-09 | DELETE | `/api/v1/tasks/{id}` | 필요 | 204 / 401 / 404 |

**요청 예시:** `POST /api/v1/tasks` → `{"title":"자동화 실습","description":"TC 작성하기","status":"TODO"}`  
**성공 응답 예시:** HTTP 201 → `{"id":1,"title":"자동화 실습","description":"TC 작성하기","status":"TODO"}` (ID는 예시 값).  
**회원가입 예시:** `{"email":"learner@example.com","password":"Study123!"}` (실습 전용 가상 데이터).

## 4. QA Automation V3.0 PoC 운영 규칙

**핵심:** Excel TC를 먼저 만들고 프로젝트의 `qa/master_test_sheet.xlsx`에 넣는다. 그다음 AI 코딩 에이전트에 사용자가 제공한 QA·Security V3.0 지침을 입력하여 코드를 검토하고 자동화 환경을 구성하도록 요청한다.

| 영역 | 첫 검증 | 독립된 두 번째 검증 |
|---|---|---|
| `01_unit_integration` | pytest 단위 테스트 | 독립 DB 연동·블랙박스 검증 |
| `02_web_api` | Playwright UI | Schemathesis OpenAPI API 검사 |
| `03_security_quality` | CodeQL | Semgrep |
| `04_infra_deploy` | Docker Compose·healthcheck | curl HTTP 스모크 테스트 |

- `AGENTS.md`, `qa-policy.md`, 지원 시 공통 `SKILL.md`에 변경 시 TC 갱신·실행 규칙을 적는다.
- `qa/input/testcases.tsv`: 자동화에 필요한 상세 TC 원본. Excel 6열을 유지하고 추가 매핑은 TSV에서 관리한다.
- 신규 기능 → TC 추가 → 테스트 코드 → 두 경로 실행 → 증거 보관 → Excel 갱신 순서를 따른다.
- 실제 실행이 없으면 `NOT_RUN`, 환경 문제는 `BLOCKED/ERROR`, 필수 경로 누락은 PASS가 아니다.
- 테스트 이력은 `qa/history/execution_log.tsv`에 누적한다. 인증정보·세션값은 로그에 적지 않는다.
- 결과는 실제 실행한 영역·섹션에만 `qa/results/{area}/{section}/{YYYY-MM-DD}/`를 만든다.
- 결과 5개 파일: `test_sheet.xlsx`, `pass.md`, `fail.md`, `risk.md`, `results.tsv`.
- GitHub Actions `push`/`pull_request`와 로컬 Hook·감시의 실제 작동을 검증한다. Ruleset 필수 체크는 별도 설정한다.
- **현재 실행 상태:** 아직 연결/실행하지 않은 PoC 사전 명세이므로 전부 `NOT_RUN`. 완료/PASS 주장 금지.

## 5. 완료 조건과 실습 평가

**초보자 완료 순서:** (1) 명세서 작성 → (2) Excel TC 작성 → (3) 코드 폴더에 Excel 복사 → (4) V3.0 프롬프트로 환경 구축 → (5) 실행 증거 확인 → (6) AI 에이전트 평가.

**평가 예시(실측 아님)**

| 항목 | PoC 평가 문장 예시 |
|---|---|
| 사용한 AI 에이전트 | Codex (가정) — 프로젝트 파일 파악과 Playwright 테스트 초안 생성에 사용 |
| 장점 | 회원가입·로그인·CRUD 흐름을 읽고 반복되는 테스트 코드 구조를 빠르게 제안했다. |
| 단점 | 최초에는 로그인 성공 TC 위주여서 빈 비밀번호·권한 없는 요청 등 오류 TC가 일부 누락되었다. |
| 보완할 점 | 명세의 FR별 정상·오류·경계 TC 존재 여부를 생성 전에 검사하고 누락 시 생성하도록 변경한다. |
| 향후 개발 | 변경 파일을 분석해 관련 TC만 실행하고, 실패 증거를 남긴 뒤 전체 시트·이력을 자동 갱신한다. |

**남은 위험:** RISK-01 네트워크 재시도 중복 처리 정책 미확정; RISK-02 로그인 시도 횟수 제한 미정; RISK-03 동시 수정 정책 미정. 모두 구현 전 검토 필요. 실서비스 안전성 판단과 분리한다.

**참고:** ISTQB CTFL v4.0.1 (https://istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf), OWASP ASVS (https://asvs.owasp.org/), Playwright assertions (https://playwright.dev/docs/test-assertions/), GitHub Actions triggers (https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows).

---

**© 2026 Jung ye lim. All rights reserved.**  
저자 정예림의 사전 서면 허락 없이 본 문서를 무단 복제·배포·판매·재게시하거나 공유·2차 가공하는 행위를 금지합니다(관련 법령상 허용되는 이용은 제외). 위반 시 게시 중단·삭제 요청과 손해배상 청구 등 법적 조치를 취할 수 있습니다.
