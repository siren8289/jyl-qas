# 3.2.0 검증 현황

Copyright (c) 2026 Jung Ye Lim. All rights reserved.

## 실제 확인한 항목

- unittest 9개: 상태 우선순위, 미실행/빈 receipt/단언 0개 차단, 이력 잠금, 로그 마스킹, OOXML 생성
- 독립 프로세스 계약 검사 15개: CLI 종료 코드, NOT_RUN 차단, 정상 A/B, 중복 명령 차단, append-only 이력, HIGH 위험 차단, 실패 우선 판정, 설치/기존 LICENSE·AGENTS 보존, 실제 pre-commit 차단, 지침 설치
- 실제 로컬 commit 시 pre-commit 실행 및 통과
- 복사 프로젝트에서 파일 생성 → 감시 감지 → QA 결과 PASS 생성 확인
- 명령 매핑 없는 설치 대상은 4영역 NOT_RUN이며 게이트 비정상 종료

프레임워크 TC QAS-001은 위 단위 검사와 별도 프로세스 검증을 독립 경로로 연결한 실행기 계약 검증입니다. 24개 검사는 24개의 서비스 기능 TC를 뜻하지 않습니다.

## 프로젝트별로 연결할 항목

현재 저장소는 제품 UI/API/DB/배포 서비스가 없는 실행 도구입니다. 대상 서비스의 Playwright·Schemathesis·CodeQL·Semgrep·Docker·curl 결과를 실행한 것으로 보고하지 않습니다. 대상 스택에 맞는 독립 검증 경로·단언 어댑터가 필요합니다.

신규 TC 설계 및 기존 TC 변경의 의미 검토는 AI/개발자가 담당합니다. 실행기는 실제 명령 실행과 단언 영수증·증거·게이트를 결정적으로 처리합니다.

## 원격 검증

GitHub Actions 실제 실행 결과는 저장소 Actions 탭에서 확인합니다. Branch Protection의 필수 검사 설정 및 실패 PR의 병합 차단 확인은 별도 항목입니다. 배포 파이프라인이 없는 본 저장소에서는 실제 배포 차단을 검증하지 않았습니다.

CI Artifact는 실행별로 90일 보관되며 영구 보관이 아닙니다. 로컬 이력은 사용자가 보관하는 동안 누적됩니다. 원격 실행 이력은 각각의 Artifact에 존재합니다.
