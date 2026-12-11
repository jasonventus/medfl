# Validation 2026-12-11 · 검증 기록 · 验证记录

- 122/122 pinned-summary and state checks passed.
- 30 regression tests passed, including invented plausible BA, altered baseline, source checksum, offline receipts, self-review, task-owner review, dismissed review, changed PR head and stale commit.
- run-project-checks.py passed in public and private packages: evidence, synchronized page, tests and local links.
- --require-ready returned expected exit 2: seven required confirmations remain open.
- Synthetic status fixture changed the visible open count from seven to six and filtered the in-progress task correctly; fixture is excluded from uploads.
- English, Korean and Chinese labels and empty filter results checked in Chrome.
- Chinese page at 390px: body scroll width 390, eight task cards, no document overflow.
- Data drift rejected and repaired in isolated temporary copy.
- Actual existing published metrics unchanged. No raw training, accountant recomputation, scientific approval or ethics decision performed.
- Live-approval logic tested with API-shaped fixtures, not with a fabricated real approval. Actual pending tasks remain pending.

한국어: 자동 점검 통과는 실험 독립 재현이나 개인정보보호 인증이 아니다. 실제 CI 실행 상태는 GitHub Checks에서 별도로 확인한다.
中文：自动检查通过不代表独立实验复现或隐私认证。真实CI运行状态应在GitHub Checks另外核实。
