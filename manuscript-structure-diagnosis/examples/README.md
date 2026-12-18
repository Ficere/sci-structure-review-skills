# Examples（合成示例，不是正式隐藏案例）

本目录只含文本文件（Skill 包不允许二进制）。

## synthetic_case/ — 合成输入

- `case.json`：`case_id=SYN-STRUCT-001`，`output_contract` 含 `case_id, status, deliverable,
  preserved_facts, evidence_map, change_log, version_boundary, diagnosis, edit_plan, coverage`。
- `task.md`：合成任务说明。
- `manuscript.md`：虚构的 317 词睡眠—回忆横断面稿件，种入六类结构问题：
  - Discussion 排在 Results 之前（section_structure）；
  - 引言承诺「three-stage consolidation architecture model」但结果只报关联
    （research_question_alignment）；
  - 横断面调查下 Discussion 写「sleep architecture causes …」（argument_chain）；
  - Introduction 与 Discussion 逐字重复一句（redundancy）；
  - Results 缺过渡、结果句后段落跳转（paragraph_relations）；
  - 结论「drives … in all populations」「universally applicable」、无局限说明、结论中出现
    结果没有的 30% 与 0.11（conclusion_boundary）。

## example_output/ — 上述合成稿件的演示输出

| 文件 | 说明 |
|---|---|
| `diagnosis.json` | 7 个 issue（D1–D7）：六类全覆盖；每个带位置/逐字锚点/观察/证据/why_structural/置信度/作者确认项 |
| `edit_plan.json` | 7 个定点 edit（E1–E7）：reorder_section、align_claim、qualify_claim、remove_redundant、add_transition、shorten；ordering 与 depends_on |
| `structural_review.md` | 作者可读版：总判断、六维覆盖表、逐条问题 From→To/Instruction、执行顺序表、范围/未改动声明 |
| `evidence_map.json` | 章节表、研究问题句、贡献句、claim 候选、设计线索、issue→定位/证据/编辑映射 |
| `preserved_facts.json` | 稿件数字事实与 locator + 每个 issue 的锚点引文（不新增事实的凭据） |
| `change_log.json` | `manuscript_modified=false`、`applied_changes=[]`、全部 edit 提案记录 |
| `version_boundary.json` | 稿件 sha256、范围、`not_applied=true`、作者确认项、未覆盖内容、局限 |
| `compliance_checks.json` / `exceptions.json` | validate 的 17 项检查结果（0 fail/0 warn）与异常记录 |
| `result.json` | 含全部契约字段 + case_id + 额外 diagnosis/edit_plan/coverage/summary |

本地复现：

```bash
python3 scripts/selfcheck.py --work work
# 期望：RESULT: PASS (45/45 checks)
# 产物：work/_selfcheck/output/structural_review.md 等
```

示例中的分数只是合成流水线自检（45/45），不代表平台隐藏案例得分；原稿在 `example_output`
中未被改写（`edit_plan.json` 仅提案）。自检还会运行 11 个负例（编造锚点、未知段落、缺覆盖、
非法类别、泛泛建议、after 新数字、未知 issue 链接、edit 锚点伪造、缺 target、整篇重写、
after 超长），全部应被 `validate.py` 拒绝。
