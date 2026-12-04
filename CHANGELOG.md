# Change Log

## 3.2.2 — 2026-12-04 (Asia/Seoul)

- Excel을 단일 TC 입력으로 사용합니다. Excel을 놓으면 실행기는 입력 TSV를 읽지 않습니다.
- 실행 명령 및 선택 메타데이터는 test_map.json에 설정합니다. 이전 TSV 전용 프로젝트는 호환됩니다.

## 3.2.1 — 2026-12-04 (Asia/Seoul)

- 기존 6열 Excel과 TSV를 TC ID로 연결하고 실행 후 Excel의 결과 셀만 갱신합니다.
- 로컬 커밋·푸시에서 실패 결과도 기록할 수 있습니다. CI 품질 게이트는 유지합니다.
- 결과 Excel·보고서·이력을 추적할 수 있으며 원본 로그는 기본 제외합니다.
- 실행 오류는 fail.md에 기록하고 위험 등록부는 별도로 유지합니다.


## 3.2.0 — 2026-12-02 (Asia/Seoul)

- 실제 설치/실행 도구, 독립 A/B receipt 검증, 보수적인 품질 게이트
- 누적 이력·실패 선기록·동시 실행 잠금·원자적 Excel 저장
- 변경 감시·pre-commit/pre-push·Actions 및 실패 시 Artifact
- 채팅/메모 원본에서 초기 TSV, V2.5, V3.0, V3.1 버전별 복구
- 기존 정책 V3.1과 원본 패키지는 보존

# JYL-QAS Changelog
Copyright © 2026 Jung Ye Lim (정예림). All rights reserved.

## V3.1 (2026-12-02, KST)
- JYL-QAS 명칭 및 작성자, 저작권, 권리 유보 조건 명문화.
- AGENTS.md, qa-policy.md, 공통 SKILL.md, LICENSE, VERSION 및 변경 이력으로 문서 배포 구조 정리.
- 품질 게이트, 위험 등록부, 검증 추적성 및 자동화 실제 작동 확인 조건 명문화.
- 기존 V3.0의 4개 영역, 이중 검증, 원자적 TC, 이력 보존 규칙 유지.

## V3.0 (이전 정책)
- 4개 QA 영역 및 독립 이중 검증, TC 관리, 자동 검증, 증거 및 결과 관리 정책 정의.
- 이 항목은 제공된 이전 정책의 요약이며 과거 Git 커밋이나 릴리스가 실제 존재한다는 뜻은 아니다.
