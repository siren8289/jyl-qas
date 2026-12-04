# 3.2.1 검증 현황

Copyright (c) 2026 Jung Ye Lim. All rights reserved.

## 실제 확인한 항목

- 단위 검사 10개와 별도 프로세스 계약 검사 21개. 프레임워크 진입점 `python qa/scripts/run.py`의 QAS-001 게이트 PASS.
- 제공된 34행·6열 Excel 사본에서 PASS/ERROR 두 결과 셀만 갱신. Summary 수식과 나머지 워크시트·서식은 보존. 상태가 동일한 재실행에서는 Excel 파일을 다시 쓰지 않음.
- Excel과 TSV의 ID 불일치 시 Excel은 변경하지 않고 실행 오류 MD 생성. TC 오류는 영역별 fail.md에 기록. 위험 등록부 항목은 risk.md에 복제하지 않음.
- 설치된 테스트 프로젝트에서 NOT_RUN으로 CLI 게이트가 실패한 상태로 결과를 커밋하고 로컬 테스트용 원격 저장소로 푸시. 실제 사용자 저장소의 권한·브랜치 보호 규칙은 별도.
- 결과 MD/TSV 및 Excel 경로는 추적 가능, 원본 로그 경로는 기본 제외.

## 프로젝트별로 연결할 항목

현재 저장소는 제품 UI/API/DB/배포 서비스가 없는 실행 도구입니다. 대상 서비스의 Playwright·Schemathesis·CodeQL·Semgrep·Docker·curl 결과를 실행한 것으로 보고하지 않습니다. 대상 스택에 맞는 독립 검증 경로·단언 어댑터가 필요합니다.

신규 TC 설계 및 기존 TC 변경의 의미 검토는 AI/개발자가 담당합니다. 실행기는 실제 명령 실행과 단언 영수증·증거·게이트를 결정적으로 처리합니다.

## 원격 검증

GitHub Actions 실제 실행 결과는 저장소 Actions 탭에서 확인합니다. Branch Protection의 필수 검사 설정 및 실패 PR의 병합 차단 확인은 별도 항목입니다. 배포 파이프라인이 없는 본 저장소에서는 실제 배포 차단을 검증하지 않았습니다.

CI Artifact는 실행별로 90일 보관되며 영구 보관이 아닙니다. 로컬 이력은 사용자가 보관하는 동안 누적됩니다. 원격 실행 이력은 각각의 Artifact에 존재합니다.
