# 검증 명령 연결

Copyright (c) 2026 Jung Ye Lim. All rights reserved.

`qa/config/test_map.json` 키는 Excel Test_Cases 탭의 ID입니다. 입력 TSV는 필요 없습니다. 필요하면 같은 ID 항목에 `"metadata": {"AREA":"02_web_api","SECTION":"login","REQUIREMENT_ID":"REQ-1"}`을 지정합니다. 각 A/B 경로에 tool, independence, argv, timeout(초)을 적습니다. `{python}`은 현재 Python 실행 파일로 치환됩니다. 셸 연산자·파이프는 지원하지 않으므로 필요하면 별도 스크립트로 작성하세요.

```json
{
  "AUTH-001": {
    "A": {"tool": "pytest-adapter", "independence": "service assertion", "argv": ["{python}", "tests/check_auth_service.py"], "timeout": 60},
    "B": {"tool": "http-adapter", "independence": "external API + independent persisted-state assertion", "argv": ["{python}", "tests/check_auth_http.py"], "timeout": 60}
  }
}
```

각 명령은 실제 테스트를 실행하고 마지막 stdout 행에 다음 JSON을 출력합니다.

```json
{"assertions": 3, "passed": true}
```

assertions는 실제 수행한 단언 수(양의 정수), passed는 boolean입니다. 실제 테스트의 assertion 수와 결과를 파싱해서 반환해야 합니다. 단순히 도구 실행 후 위 JSON을 고정 출력하는 어댑터는 금지합니다. pytest JUnit XML, Playwright JSON, Semgrep JSON, CodeQL SARIF, curl의 상태/본문 검사를 프로젝트에 맞게 파싱하세요. 수집 테스트 0개·skipped-only·분석 대상 0개는 PASS로 만들지 마세요.

- 종료 0 + 양의 단언 수 + passed=true → PASS
- 유효한 receipt의 passed=false 또는 비정상 종료 → FAIL
- 누락/잘못된 receipt·timeout → ERROR
- 실행 파일 없음 → BLOCKED
- 매핑 없음 → NOT_RUN

독립성 설명은 검토용 기록이며 스크립트가 의미적 독립성까지 입증하지 않습니다. 같은 argv 또는 동일 independence 설명은 차단합니다. 단순 두 번 실행을 서로 다른 경로라고 적는 것은 정책 위반입니다.

4영역은 정책대로 유지합니다. 각 도구는 서비스 스택에 맞춰 설치하며, 없는 서비스/DB를 억지로 검사하지 않습니다. 적용 제외 판단은 별도 위험/근거 기록이 필요하며 이 기본 실행기에서는 필수 TC의 생략을 허용하지 않습니다.

`risks.tsv`에서 SEVERITY=HIGH/CRITICAL, STATUS!=RESOLVED이면 게이트가 실패합니다. 위험의 원인·영향·담당자·해결 증거를 기록하세요.
