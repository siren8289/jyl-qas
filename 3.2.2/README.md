# JYL-QAS v3.2.2 상세 변경점

Copyright © 2026 Jung Ye Lim (정예림). All rights reserved.

**핵심 변경: 제공받은 Excel이 테스트케이스(TC)의 원본입니다.** 실행기가 Excel을 직접 읽고 검증 후 결과 칸만 바꿉니다. 입력 TSV를 따로 작성하거나 Excel과 연결하지 않습니다.

- 비교 기준: [v3.2.0 원본](https://github.com/siren8289/jyl-qas/commit/17c4f0c4d76acdf9d0d3c139a29448184d5ebdf7) → [v3.2.2 반영 커밋](https://github.com/siren8289/jyl-qas/commit/8ce896fcb2c26b7f48af155c7e9a024a2254252a)
- v3.2.1에서는 기존 Excel 양식을 보존했지만 Excel과 TSV를 TC ID로 연결했습니다. **v3.2.2는 이 연결을 없애고 Excel 단독 입력으로 전환**했습니다. 아래는 최초 7개 피드백을 기준으로 정리한 누적 변경점입니다.

## 최초 피드백 7개에 대한 답변

### 1. 실행기가 TSV만 읽음 → Excel을 직접 읽음

- `qa/master_test_sheet.xlsx`의 `Test_Cases` 시트에서 TC를 읽습니다. 여섯 열은 `ID / 분류 / 목적 / 절차 / 기대 결과 / 결과`입니다.
- Excel이 있으면 `qa/input/testcases.tsv`는 존재하더라도 읽지 않습니다. 그 TSV의 ID와 대조하거나 Excel을 TSV로 변환하지 않습니다. Excel 파일이 잘못된 경우도 TSV로 몰래 전환하지 않고 오류를 보고합니다.
- Excel이 **없는** 구버전 프로젝트에만 기존 입력 TSV를 읽는 호환 경로가 남아 있습니다. Excel과 입력 TSV가 모두 없으면 실행할 수 없습니다. `results.tsv`와 `execution_log.tsv`는 입력이 아니라 **실행 결과**입니다.

### 2. 제공 양식을 새로 생성함 → 기존 양식의 결과만 변경

- 검증이 끝나면 기존 `Test_Cases` 시트의 F열 결과 셀 중 값이 달라진 셀만 갱신합니다. 여기에는 `NOT_RUN`이 실행 결과로 바뀌는 경우도 포함됩니다.
- 같은 상태면 파일을 다시 쓰지 않습니다. 다른 열, 시트, 서식, Summary 수식은 유지합니다. 요약 수치는 Excel에서 파일을 열 때 재계산됩니다.
- 날짜별 폴더에 별도의 상세 결과 Excel(`test_sheet.xlsx`)이 만들어질 수 있습니다. 이것은 보고서이며, 제공 양식인 `qa/master_test_sheet.xlsx`를 대체하지 않습니다.

### 3. 결과가 Git에서 제외됨 → 검토된 결과를 추적할 수 있음

- JYL-QAS의 기본 설정은 팀 결과 Excel, 날짜별 결과 MD/TSV, 누적 실행 이력의 커밋을 허용합니다. 제출 README에는 실제로 커밋한 결과와 공유가 허용된 증거를 링크하면 됩니다.
- 자동 수집한 원본 로그는 민감 정보가 섞일 수 있어 기본 제외입니다. 필요한 증거만 검토·익명화해 올리세요. 제공받은 원본 양식의 재배포 권한은 별개이므로 공개 저장소에는 원본을 그대로 올리지 마세요.
- 파일이 계속 제외되면 대상 프로젝트에서 `git check-ignore -v <파일경로>`로 해당 프로젝트나 전역 ignore 규칙을 확인하세요. 예전에 설치했다면 새 설치본으로 갱신한 후 확인하세요.

### 4. TSV의 COMMAND_A/B와 실행 설정이 중복됨 → 명령은 한 곳에서 관리

- Excel에는 **무엇을, 어떤 조건으로, 어떤 기댓값에 대조하는지** 적습니다. `qa/config/test_map.json`에는 동일 TC ID의 두 독립 검증 명령(A/B)을 연결합니다.
- A/B는 서로 다른 TC 두 개가 아니라 **같은 TC를 확인하는 두 경로**입니다. A와 B 모두 근거를 남기고 PASS여야 최종 PASS입니다. 연결되지 않은 케이스는 NOT_RUN입니다. 명령의 종료 코드가 0이라는 사실만으로는 PASS가 아닙니다.
- 요구사항 ID나 분류용 메타데이터가 필요하면 같은 매핑에 추가할 수 있습니다. 입력 TSV의 COMMAND 열을 함께 관리할 필요는 없습니다. [명령 연결 규약](../docs/ADAPTERS.md)을 참고하세요.

### 5. risks.tsv가 risk.md에 보이지 않음 → 설계대로 분리

- `fail.md`: A/B 또는 최종 결과에 실제 FAIL·ERROR가 있는 케이스를 기록합니다. 실행기 자체 오류도 실패 보고서로 남깁니다.
- `risk.md`: FAIL·ERROR·BLOCKED·NOT_RUN 등 최종 PASS가 아닌 **이번 테스트 결과**를 기록합니다.
- `qa/input/risks.tsv`: 사람이 따로 등록하는 **프로젝트 위험 목록**입니다. 이 내용을 `risk.md`에 복제하지 않습니다. 미해결 HIGH·CRITICAL 위험은 품질 게이트에 별도로 반영하므로, TC가 모두 PASS여도 게이트가 실패할 수 있습니다.

### 6. SKIPPED가 남아 있음 → 실행기 최종 판정에서 제거

| 상태 | 의미 |
| --- | --- |
| PASS | A/B 모두 검증에 통과 |
| FAIL | 검증을 실행했고 실제 결과가 기댓값과 다름 |
| ERROR | 실행 과정 또는 결과 형식에 오류가 있음 |
| BLOCKED | 검증에 필요한 조건을 갖추지 못해 진행이 막힘 |
| NOT_RUN | 명령 미연결 등으로 아직 실행하지 않음 |

A/B 상태가 다르면 `FAIL → ERROR → BLOCKED → NOT_RUN` 순으로 우선 기록합니다. 기존 Excel Summary에 남아 있을 수 있는 SKIPPED 표기나 수식은 양식 보존을 위해 변경하지 않았으며, 실행기는 SKIPPED를 최종 결과로 쓰지 않습니다.

### 7. NOT_RUN 하나만 있어도 커밋이 막힘 → 로컬 커밋·푸시와 CI를 분리

- JYL-QAS가 설치한 로컬 pre-commit/pre-push Hook은 안내만 합니다. 미완료 TC나 실패가 있어도 수정 내용과 결과 보고서를 중간 커밋·푸시할 수 있고, Hook은 결과 파일을 바꾸지 않습니다. 다른 Hook과 원격 저장소 제한은 그대로 적용됩니다.
- 수동 실행과 CI에서 사용하는 **품질 게이트는 엄격하게 유지**합니다. PASS가 아닌 검증이나 미해결 HIGH·CRITICAL 위험은 실패로 처리합니다. GitHub에서 실패 PR의 병합까지 막으려면 `quality-gate`를 필수 검사로 별도 설정해야 합니다.

## 새로 설치하거나 기존 프로젝트 업데이트하기

1. [v3.2.2 설치본 ZIP](https://github.com/siren8289/jyl-qas/archive/8ce896fcb2c26b7f48af155c7e9a024a2254252a.zip)을 내려받고 압축을 풉니다. 제공 양식은 설치본에 포함되지 않습니다.
2. 내려받은 JYL-QAS 폴더에서 `python3 setup.py --target "/대상/프로젝트/경로"`를 실행합니다. 기존 설치도 이 명령으로 갱신합니다. Windows에서는 `python3` 대신 `py`를 사용할 수 있습니다.
3. **대상 프로젝트**의 `qa/master_test_sheet.xlsx`에 제공받은 양식의 사본을 놓습니다. `Test_Cases`의 6개 헤더를 유지하고, 신규 TC의 결과를 `NOT_RUN`으로 적습니다. 새 입력 TSV는 만들지 않습니다.
4. 대상 프로젝트의 `qa/config/test_map.json`에 Excel의 TC ID별로 A/B 명령을 연결합니다.
5. 대상 프로젝트 루트에서 `python3 qa/scripts/run.py`를 실행합니다. Excel 결과 칸과 `qa/results/{area}/{section}/{KST-date}/`의 보고서를 확인합니다. 실패가 있다면 `fail.md`부터 보세요. 누적 이력은 `qa/history/execution_log.tsv`에 남습니다.
6. `git status`로 포함될 파일을 검토한 뒤 커밋·푸시합니다. GitHub Actions와 팀 저장소의 병합 규칙은 별도로 확인합니다.

## 검증 범위

- 프레임워크 자체 검증: 단위 검사 10개, 별도 프로세스 계약 검사 26개. 프레임워크 검증용 QAS-001 게이트 PASS.
- 제공 양식의 34행·6열 사본: 결과 셀만 변경하고 Summary 수식과 나머지 시트·서식을 보존하는 동작을 확인했습니다. 동일 결과에서는 파일을 다시 쓰지 않았습니다.
- Excel 입력: 입력 TSV가 없는 경우와 깨진 구버전 TSV가 남아 있는 경우에 모두 Excel로 실행했습니다. FAIL/ERROR 보고와 위험 등록부 분리도 확인했습니다.
- Git: NOT_RUN으로 게이트가 실패한 상태에서 결과를 커밋하고 **로컬 테스트용 원격 저장소**에 푸시했습니다. 사용자 팀 저장소 권한과 브랜치 보호 설정까지 검증한 것은 아닙니다.
- **아직 확인하지 않은 항목:** GitHub Actions의 실제 원격 성공 이력, 실패 PR의 병합 차단, 실제 서비스에 연결한 테스트와 배포 차단. 세부 범위는 [검증 현황](../docs/VALIDATION.md)에 정리되어 있습니다.
