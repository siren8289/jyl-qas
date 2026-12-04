# JYL-QAS V3.1 — Agent Instructions
Copyright © 2026 Jung Ye Lim (정예림). All rights reserved. See LICENSE.

프로젝트의 모든 신규 개발, 수정, 유지보수, 버그 수정, 리팩터링, UI/API/DB/인프라/배포 변경에 `qa-policy.md`를 적용한다. 사용자에게 별도 QA 요청을 요구하지 않는다.

1. 변경 전 요구사항, 영향 파일과 호출 관계, 기존 TC를 확인한다.
2. 검증 실행 전 `qa/master_test_sheet.xlsx`의 Test_Cases 탭에 신규·변경 TC를 등록한다. ID와 이력을 보존하며 입력 TSV를 만들지 않는다.
3. 실제 테스트와 독립 검증 경로 두 개를 연결하고 실행한다. `qa/config/test_map.json`의 검증 명령을 사용한다.
4. FAIL/RISK 발견 시 재수정 전에 보고서·실행 이력을 저장하고 사용자에게 알린다. 승인 범위 내 수정 후 양 경로와 회귀 테스트를 실행한다.
5. 증거 없이 PASS 또는 완료라고 보고하지 않는다. 결과 파일 5종, Master Excel, append-only 실행 이력, 위험 등록부를 갱신한다.
6. 로컬 Hook/감시와 CI의 실제 실행을 확인한다. PR/배포 전 전체 검증 및 필수 검사 실패, 미해결 HIGH/CRITICAL 위험을 차단한다.
7. 운영 환경에서 파괴적·고부하 테스트를 금지하고 로그의 비밀정보를 보호한다.
8. QA Agent 1개와 공통 Skill 1개를 사용한다. 변경 중심 분석과 결정적 실행기를 우선한다.

상세 스키마, 상태, 폴더 구조 및 완료 조건은 `qa-policy.md`가 기준이다. 정책 설치나 파일 생성 자체를 자동화 구축 완료로 간주하지 않는다.
