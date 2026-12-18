# `diagnosis.json` 与 `edit_plan.json` Schema

## 六类 category（固定键）

| key | 中文 | 判断什么 |
|---|---|---|
| `research_question_alignment` | 研究问题与贡献主张对齐 | 研究问题是否明确、贯穿全文；贡献主张是否与实际完成的工作/结果一致；标题-摘要-问题-结论是否说同一件事 |
| `section_structure` | 章节结构与叙事顺序 | 章节顺序/篇幅/信息释放是否服务论证；该前置/后移/合并的章节；缺失/重复/空章节；方法/结果是否失衡 |
| `argument_chain` | 论证链与论据对应 | 每条论断是否有对应证据；断裂、跳跃、循环、因果/观察性设计不匹配、显著性无统计量、引用悬空 |
| `paragraph_relations` | 段落关系与衔接 | 段落间/章节间缺过渡、结果后突然跳转、过长/过短段落、偏离章节主题的段落 |
| `redundancy` | 重复内容 | 同义重复、跨章节重复表述、逐字/近义重复句、重复段落、跨节重复短语 |
| `conclusion_boundary` | 结论边界与表述尺度 | 结论是否超出数据/实验条件；遗漏限制；相关性说成因果；普遍化/绝对化；结论里出现新数字；摘要与结果不一致 |

## `diagnosis.json`

```json
{
  "case_id": "CASE-001",
  "manuscript": {"title": "...", "source": "manuscript.md", "sha256": "..."},
  "overall": {
    "verdict": "major_structural_revision",          // minor | moderate | major_structural_revision（可加说明）
    "summary": "≥40 字符：先给最影响论证链的问题，再给修改顺序",
    "strengths": ["..."],
    "main_problem_ids": ["D2", "D6"]
  },
  "coverage": {
    "research_question_alignment": {"status": "issues_found", "issue_ids": ["D1"], "note": "检查了什么"},
    "section_structure": {"status": "issues_found", "issue_ids": ["D2"], "note": "..."},
    "argument_chain": {"status": "issues_found", "issue_ids": ["D3"], "note": "..."},
    "paragraph_relations": {"status": "no_material_issue", "issue_ids": [], "note": "逐节检查过渡，均有连接句"},
    "redundancy": {"status": "issues_found", "issue_ids": ["D4"], "note": "..."},
    "conclusion_boundary": {"status": "issues_found", "issue_ids": ["D6", "D7"], "note": "..."}
  },
  "issues": [
    {
      "id": "D1",
      "category": "research_question_alignment",
      "severity": "high",                               // high | medium | low
      "title": "一句话问题（不是原则）",
      "location": {
        "section": "Introduction",                      // 可选，便于阅读
        "paragraph": "P3",                              // 必须存在于 manuscript.json
        "sentence": "P3.S2",                            // 可选；给了则 anchor 必须在该句内
        "locator": "§Introduction ¶3",
        "anchor": "从该句逐字复制的文本（≥12 字符；可用 ... 连接两段原文）"
      },
      "observation": "稿件里实际发生了什么（≥20 字符，可核对）",
      "evidence": [
        {"quote": "稿件或材料中的逐字引文（≥10 字符）", "sentence": "P3.S2", "locator": "§Introduction ¶3"}
      ],
      "why_structural": "为什么影响论证链/章节功能/结论边界，而不是风格偏好",
      "recommended_action_ids": ["E1"],
      "confidence": "high",                             // high | medium | low
      "author_check": "作者接受前要确认什么；不确定点在哪里"
    }
  ],
  "no_issue_notes": [{"category": "paragraph_relations", "note": "已检查、未发现问题的补充说明"}]
}
```

规则（`validate.py` V01–V06）：
- `case_id` 与输入一致；`issues` 至少 1 条（建议 ≥3；少于 3 会 warning）。
- 每类都必须出现在 `coverage`；`status ∈ {issues_found, no_material_issue, not_applicable}`；
  `issues_found` 必须有非空 `issue_ids`；其余状态必须有 `note` 且 `issue_ids` 为空。
- 每个 issue 必须被列入其 category 的 `issue_ids`，反之亦然。
- 每个 issue 的 `location.anchor` 必须逐字存在于所给段落（或句子）；`evidence.quote` 必须存在
  于稿件或支撑材料；每条 evidence 必须有 `sentence`/`paragraph`/`locator`。
- `title/observation/why_structural/author_check/confidence` 必填；`observation` ≥20 字符；
  `recommended_action_ids` 非空且指向真实 edit。
- `overall.summary` ≥40 字符；`main_problem_ids` 必须存在。

## `edit_plan.json`

```json
{
  "case_id": "CASE-001",
  "principle": "Locator-targeted edits only; no wholesale rewrite; no new facts; author decides.",
  "edits": [
    {
      "id": "E1",
      "issue_ids": ["D2"],
      "action": "reorder_section",
      "source": {"location": "§Results (whole section)", "paragraph": "P10", "sentence": "P10.S3",
                 "anchor": "逐字原文（必须在该段/句）"},
      "target": {"location": "After §Methods and before §Discussion", "paragraph": null},
      "instruction": "可照做的动作（≥25 字符）：把 §Results 整节（含子节）移到 §Methods 之后、§Discussion 之前，保持节内段落顺序",
      "before": "（可选）被替换/删除的逐字原文",
      "after": "（可选）局部替换文本（≤120 词；不得含稿件外数字或新引用号）",
      "expected_effect": "改完后的结构变化",
      "author_confirm": "作者要确认的事",
      "depends_on": [],
      "priority": 1
    }
  ],
  "ordering": ["E1", "E2"],
  "not_changed": ["原稿正文（仅提案）", "参考文献", "已报告数字"]
}
```

### action 允许值

| 类别 | 动作 |
|---|---|
| 移动/重排 | `move`, `move_sentence`, `move_paragraph`, `move_evidence`, `reorder_section`, `reorder_paragraphs` |
| 合并/拆分 | `merge`, `merge_paragraphs`, `split`, `split_paragraph` |
| 删除/压缩 | `delete`, `remove_redundant`, `shorten`, `condense` |
| 改写/收窄 | `rewrite_sentence`, `qualify_claim`, `tighten_claim`, `align_claim`, `add_scope_statement` |
| 衔接/补充 | `add_transition`, `add_sentence`, `add_limitation`, `add_citation`, `adjust_heading`, `other_targeted` |

### 目标位置要求

- 需要 `target.location`：`move`, `move_sentence`, `move_paragraph`, `merge`, `merge_paragraphs`,
  `split`, `split_paragraph`, `add_transition`, `add_sentence`, `reorder_section`,
  `reorder_paragraphs`, `add_limitation`, `move_evidence`。
- 可原地（`target` 可写 `(in place)`）：`delete`, `remove_redundant`, `shorten`, `condense`,
  `rewrite_sentence`, `qualify_claim`, `tighten_claim`, `align_claim`, `add_citation`,
  `add_scope_statement`, `adjust_heading`, `other_targeted`。
- `target.paragraph`/`target.sentence` 若给出，必须存在于 `manuscript.json`。

### 规则（`validate.py` V07–V15）

- `id` 唯一；`action` 在上述集合；`instruction` ≥25 字符、含具体动作/定位词，不能是
  「improve clarity and flow」这类泛泛建议；禁止 `rewrite the entire/whole manuscript`。
- `source.location` 与 `source.anchor` 必填；`anchor` 逐字存在；`source.paragraph/sentence`
  若给出必须存在。
- `before` 若给出必须逐字存在；`after` 若给出：每个数字必须出现在稿件数字集合中；每个 `[n]`
  必须在稿件引用号/参考文献中存在；≤120 词（merge 也按此约束，长合并请拆成多个 edit）。
- `issue_ids` 非空且指向真实 issue；每条 edit 被其 issue 的 `recommended_action_ids` 反向列出
  （双向一致）。
- `ordering` 必须恰好包含所有 edit id；`depends_on` 只能引用真实 edit 且必须排在前面。
- `not_changed` 建议写「原稿正文仅提案、参考文献、已报告数字」等。

### 动作示例（可照抄改写）

| 问题 | action | instruction 示例 |
|---|---|---|
| Discussion 在 Results 前 | `reorder_section` | Move the entire §Results section (including subsections) to sit immediately after §Methods and before §Discussion; keep the paragraph order inside Results. |
| 贡献承诺未兑现 | `align_claim` | In §Introduction ¶3 (P4), replace the unreported architecture-model promise with the question/association the paper actually tests; do not add citations/data. |
| 观察性设计因果结论 | `qualify_claim` | In §Discussion ¶4 (P9.S1), replace "causes" with "may be associated with" and add a clause that the cross-sectional survey cannot establish causation; no new data. |
| 跨节逐字重复 | `remove_redundant` | In §Discussion ¶2 (P7.S1), delete the verbatim repeated sentence or replace it with a cross-reference to the Introduction, keeping citation [1] where first claimed. |
| Results 缺少过渡 | `add_transition` | Add one linking sentence at the start of §Results stating why the results follow (after E2 moves Results); no new data/citations. |
| 结论绝对化/无局限 | `qualify_claim` | In §Conclusion ¶1 (P11.S1), replace the universal causal claim with a hedged association limited to this sample, and add one limitation sentence on the design/sample; no new data. |
| 结论出现新数字 | `shorten` | Rewrite/delete the Conclusion sentence containing the unreported values; keep only figures reported in Results. |
| 方法过密 | `split_paragraph` | Split §Methods ¶1 after "...measured sleep duration" into two paragraphs: design/recruitment, then measures/analysis. |
