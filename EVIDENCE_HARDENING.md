# Evidence hardening and integration · 근거 보완 및 통합 · 证据强化与整合

## 한국어
이번 변경은 기존 공개 요약을 고정 커밋 및 SHA256에 연결한다. 숫자를 그럴듯하게 바꾸어도 원본과 다르면 실패한다. 원본은 공개된 요약이며 원시 시드별 예측이나 회계 상태의 독립 재현은 아니다. evidence-index.json의 null은 미확인 상태로 유지한다.

수동 검토 영수증만으로 완료 처리하지 않는다. verified 상태는 --github 실행 시 실제 PR의 현재 head와 같은 커밋에 대한 다른 구성원의 APPROVED 기록을 요구한다. 본인과 작업 담당자의 승인, 취소된 승인과 오래된 커밋 승인은 제외한다. API 접근 실패와 오프라인은 미확인이다. 사람은 해당 PR이 실제 근거를 검토했는지 확인해야 한다.

통합 순서: PR 2–7의 누적 변경과 충돌을 먼저 비교하고 이력과 원문을 보존한다. PR 1의 설계 문서 및 이번 PR 8의 상태 기록과 충돌하는 부분을 구성원이 해결한다. 독립 검토 뒤 merge commit을 사용한다. 자동 병합은 하지 않는다.

## English
This update binds the published numerical summary to a fixed commit and SHA256. Plausible but invented values now fail source comparison. The reference is a published summary, not independent reproduction of raw seed predictions or accountant states. Nulls in evidence-index.json remain explicitly unverified.

A manually entered receipt cannot complete a task. A verified claim requires --github to find an independent member's APPROVED review on the current PR head at the exact referenced commit. Self-review, task-owner review, dismissed reviews and stale approvals do not qualify. Offline or inaccessible API results remain unverified. Humans must still confirm the PR actually reviewed the scientific evidence.

Integration order: compare the stacked changes and conflicts in PRs 2–7 before merging; preserve all history and original reports. Resolve overlaps with PR 1's design documents and PR 8's current status records. Another member reviews before merge commits. Do not auto-merge or rewrite shared history.

## 中文
本次将公开数值汇总绑定到固定提交和SHA256，即使修改后的数字看似合理，只要与来源不符也会失败。该来源仍是已公开汇总，不等于独立复现逐种子预测或隐私计算器状态。evidence-index.json中的null明确保留为未核验。

不能凭手填复核记录完成任务。verified声明必须通过--github读取实际PR，确认当前head对应的精确提交上有另一位成员的APPROVED；排除本人、任务负责人、已撤销和过期提交的批准。离线或API不可访问均不视为核验完成。成员仍须判断PR是否真正审核了科学证据。

整合顺序：合并前比较PR 2–7的累积修改和冲突，保留历史与原报告。由成员解决与PR 1设计文档、PR 8当前状态记录的重叠，独立复核后采用merge commit，不自动合并或重写共享历史。

## Evidence acceptance · 근거 완료 기준 · 证据完成标准

| Item | Required record | Proposed owner |
|---|---|---|
| Numerical source | Fixed commit, raw CSV/JSON path, hash, seeds and split | fanrunkun1 |
| Data overlap | Lesion-level exclusion list kept privately, counts, original and exclusion metrics, patient-linkage limitations | fanrunkun1 |
| DP scope | Unrounded per-node epsilon/delta and accountant states; composition in privacy-audit-template.json | guo03122-commits |
| Language and authors | KO/EN/ZH meaning comparison and author-confirmed contributions | kimeg02 |
| Evaluation and integration | Review links, exact commit, metric definition, release snapshot | jasonventus |

## Optional follow-up protocol · 후속 대조 설계 · 后续对照设计

Proposed, not run: hold architecture, trainable layers, optimizer, learning rate, data splits, seed and training steps fixed. Compare (A) no clipping/no noise, (B) clipping only, (C) identical clipping plus noise. Report per-class recall, BA, macro F1 and seed uncertainty. Keep the current six-center ISIC study separate from the three-node PathMNIST course KPI. New encoders or LoRA follow this diagnostic work, not a retrospective change to existing results.

## Commands

```sh
python run-project-checks.py
python release-check.py --github --require-ready
python sync-release-page.py --github
python sync-release-page.py --check
```

The read-only GitHub API uses GITHUB_TOKEN only from the environment, if present. Do not put tokens in files, URLs, reports or arguments. A repository's default Actions token may not access the other private repository; this leaves the corresponding review unverified rather than bypassing it. No new permissions are requested by these scripts.

To add a review record, use repository, pr_number, commit_sha, task_id and snapshot (the research evidence commit). Names or URLs typed into JSON alone are not approval evidence. CI workflow project-checks.yml runs local consistency, page synchronization, tests and local-link checks on pushes and PRs; workflow_dispatch additionally checks live approval claims.
