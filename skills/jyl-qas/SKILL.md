---
name: jyl-qas
description: Apply JYL-QAS V3.1 for test design, dual verification, failure and risk recording, regression, and evidence-based quality gates on every project change.
---
# JYL-QAS V3.1 — Common QA Skill
Copyright © 2026 Jung Ye Lim (정예림). All rights reserved. See LICENSE.

대상 프로젝트 루트의 `AGENTS.md`와 `qa-policy.md`를 먼저 읽고 적용한다. 정책이 없으면 적용되지 않았음을 기록하고 필요한 파일을 설치·검증한다.

- 변경 파일과 연결된 요구사항/기능/호출자/피호출자를 찾는다.
- 적용 가능한 입력, 경계, 분기, 출력, 상태, 인증·인가, 외부 장애, 보안·운영, 회귀 조건을 분리하여 TC를 작성한다. 제외 사유와 불명확한 요구사항의 위험을 기록한다.
- TC를 실행 전에 등록하고 `test_map.json`을 실제 명령과 연결한다.
- 해당 영역의 독립 경로 A/B를 실행기로 실행한다. 상태 및 증거를 수집한다.
- 실패/위험을 먼저 저장하고 알린 후 승인 범위 내에서 수정하고 재검증한다.
- 5개 결과 파일, Master Excel 및 append-only 이력과 위험 등록부를 갱신한다.
- 필수 테스트 미실행·미통과, 증거 부재, 미해결 HIGH/CRITICAL 위험이 있으면 완료로 선언하지 않는다.
- Hook, CI 및 보호 규칙은 실제 검증 결과가 있을 때만 활성화 완료라고 보고한다.

이 파일은 공통 Skill 원본이다. AI 환경별 지원 규격 및 설치 위치를 확인하여 연결해야 한다.
