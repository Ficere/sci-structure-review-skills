# 严重度、置信度、状态与误报控制

## 严重度（`severity`）

| 级别 | 判据 | 例子 |
|---|---|---|
| `critical` | 结论不成立/推翻主要发现/不可发表级 | 主要结果与数据矛盾、统计错误导致结论反转、数据/图像疑似重复（有文内证据时） |
| `major` | 显著影响可信度或可发表性的实质问题 | 缺伦理声明/知情同意、p 与显著性措辞矛盾、样本量跨章节矛盾、因果过度声明、引用无文献条目、无对照却作因果结论、检验与设计明显不匹配 |
| `minor` | 报告/表述/规范缺口，不改变结论方向 | 缺效应量/CI、缺离散度、缺纳入排除标准、缺数据可用性声明、未引用文献、单位缺失、无局限性段 |
| `info` | 建议/编辑性意见 | 表述可更准确、补一句方法说明、可选补充分析 |

- 严重度看"对读者判断的影响"，不评价作者动机；不把"没写"自动升级为"没做"。
- `needs_review` 的严重度写"若属实"的级别（通常 major/minor），并在 rationale 说明。

## 置信度（`confidence`）

- `high`：文本直接支持（原句、明确缺失、算法可验证）；`medium`：需要上下文判断/可能有并集合理解释；
  `low`：需外部来源、可能只是报告习惯。
- 置信度低 + 影响大 → `status: "needs_review"`，不要 `confirmed`。

## 状态（`status`）

| status | 何时用 | 例子 |
|---|---|---|
| `confirmed` | 只看给定文本就成立：absence（缺声明/缺段）、可核对的数字/引用/措辞矛盾、设计明显不匹配 | 缺伦理声明；Methods 40 人 vs Results 42 人；p=0.02 却写 not significant；[3] 无文献；单臂却写 cure |
| `needs_review` | 需要被引全文/原始数据/图/作者确认/期刊政策 | "引用 [2] 是否支持论断"；"随机化是否做了"；"基金声明是否期刊必需"；"缺失的 n 是否只是没写" |
| `not_an_issue` | 查过，不构成问题（记录覆盖） | 统计检验与设计匹配；作者声明了数据可用性但形式简单；已报告 n 且跨章节一致 |

不要把 `needs_review` 当垃圾桶：每条要写清"缺什么、怎么核实"；也不要把 `not_an_issue` 当挡箭牌，
它只表示"检查过没问题"。

## 误报控制（评分重点）

1. **先读候选引用的原句再决定**：`prescreen.md` 每条候选都带原句与位置。
2. 常见假阳性（要 rejected 或降级）：
   - "方法没写"≠"方法没做"：无随机/盲法/重复/功效分析 → 多为 `needs_review` 或 rejected（若领域惯例允许）。
   - 参考文献编号/格式：作者-年份期刊用 `[1]` 可能误报；正文引用范围 `[1–3]` 应展开。
   - 单臂/探索性研究：多重比较校正、效应量、局限性可能不强制 → 视期刊/研究类型；可 rejected 或降级 minor。
   - 期刊政策差异：基金/利益冲突/注册/格式要求 → `needs_review`（并在 coverage 说明"未提供目标期刊指南"）。
   - 普通词误命中：`OR`/`HR`/`RR`、`t test` 出现于参考文献/方法名之外 → 核对上下文。
   - 摘要四舍五入/不同终点：`R3_abstract_value` → `needs_review`，不要 confirmed。
3. **否定要留痕**：`candidate_decisions[id]="rejected"` + `suppressed` 里写理由。没有理由的否定会
   `E_SUPPRESSED_REASON`。
4. **接受要有对应 finding**：accepted/refined 候选的 finding 应带 `source_candidate`；否则
   `W_ACCEPTED_NO_FINDING`。
5. **对同一句的不同问题**允许（不同 type），但同 facet+type+quote 不能重复（`E_FINDING_DUP`）。
6. **不把主观判断写成客观错误**：因果措辞不当是 major 的 `argument_chain` 问题，但措辞可商榷时可用
   `needs_review` 或 `minor`；用 rationale 说明为什么该措辞超出设计支持。
7. **不制造结论**：task 要求"找出错误"但文本没发现 → 在报告里写"未发现确认问题"，coverage 记录查了什么；
   绝不编造缺陷或引用不存在的原文。

## 覆盖完整性的判断

- `checked:true` = 你对该 facet 做了实质检查（规则 + 人工），并在 `scope` 写清范围；
- `checked:false` = 没查（缺材料/超范围/工具限制），必须 `not_checked_reason`；此时不能有 confirmed 结论
  （否则 `E_COVERAGE_CONTRADICTION`）；
- 六个 facet 都要表态；未查项汇总到 `not_checked_items`。
- 报告里的"范围与限制"会把未查项、无法核实来源、未重算统计等如实列出——这是可信度的一部分，不是扣分项。
