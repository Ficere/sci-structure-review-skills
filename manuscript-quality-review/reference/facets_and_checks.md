# 六类检查项与预筛规则（查什么 / 不查什么）

预筛（`prescreen.py`）是**确定性检查清单引擎**，不是审稿判断。每个候选带 `rule`、`confidence`、
`needs_human_review`；由你逐条决定 accepted / refined / rejected / needs_review，并补充规则查不了的语义问题。

## 1. `fact_consistency` 事实核验 / 内部一致

| 规则 | 查什么 | 局限 |
|---|---|---|
| R3_numeric_inconsistency | 同一单位类别（participants/animals/samples）的计数在不同章节出现不同数值 | 单位词/合并组（"42 patients, n=21 per group"）可能误报；需看上下文 |
| R3_abstract_value | 摘要里的百分比数值不在 Results 出现 | 四舍五入/不同终点会误报 → 通常 `needs_review` |
| 人工 | 正文 vs 图表/补充材料数值、单位缺失、术语前后不一致、结论方向与结果矛盾、样本量/分组数矛盾 | 图/表若未转成文本则只能看正文 |

类型示例：`numeric_inconsistency`、`abstract_value_mismatch`、`missing_units`、`term_inconsistency`。

## 2. `citation_support` 引用支持

| 规则 | 查什么 | 局限 |
|---|---|---|
| R7_missing_ref | 正文数字引用 `[n]` 在文献表无对应条目 | 文献编号格式特殊（Author-Year 期刊）时可能漏 |
| R7_uncited_ref | 文献表条目未被正文引用 | 综述/补充引用、编号范围写法可能误报 |
| R7_unmatched_ref | 作者-年份引用在文献表找不到同作者+年份 | 常见姓氏/同名年份可能误判 → 中置信 |
| R7_claim_needs_check | "previous studies have shown… [n]" 类论断归属 | 只标"待核对"，**不能**断言 mismatch |
| 人工 | 被引文献实际结论是否支持本文论断；引用是否张冠李戴；关键论断是否缺引用/引用不重要文献 | 无被引全文 → `needs_review`；有全文才可 `confirmed` |

类型示例：`citation_missing_reference`、`reference_not_cited`、`citation_unmatched_reference`、
`citation_claim_needs_verification`、`citation_claim_mismatch`（有原文证据时）。

## 3. `methods_design` 方法设计

| 规则 | 查什么 | 局限 |
|---|---|---|
| R5_no_control | 有干预但全文无对照/载体/安慰剂/假手术/未处理/isotype 比较组 | 单臂研究本就无对照 → 可能应写成"应明确说明单臂无对照"（报告缺口）而非"设计缺陷" |
| R5_no_eligibility | 队列研究无纳入/排除标准 | 可能只是没写 → 报告不全 |
| R5_no_randomization / R5_no_blinding | 动物+干预但无随机/盲法描述 | 非所有设计都要求 → 低置信/needs_review |
| R5_no_power | 有样本量但无功效/样本量依据 | 探索性研究可无 → `needs_review` |
| R5_no_replication | 体外/细胞实验无独立重复说明 | 文本没写≠没做 → `needs_review` |
| 人工 | 设计能否回答问题（无对照组、无基线可比性、测量方法不当、偏倚、混杂、对照选择错误、终点不匹配） | 需要结合领域知识；写清文本依据 |

类型示例：`missing_control_group`、`missing_eligibility_criteria`、`missing_randomization`、
`missing_blinding`、`missing_power_analysis`、`missing_replication_statement`、`design_gap`。

## 4. `statistics_reporting` 统计报告

| 规则 | 查什么 | 局限 |
|---|---|---|
| R4_no_test_name | 有 p 值/显著性表述但全文无检验名 | 少数描述性统计不需检验 |
| R4_no_sample_size | 有比较/p 值但无 n / 样本量 | 可能有分组 n 写法未识别 → 核对 |
| R4_no_effect_size | 有 p/显著性但有效应量/CI（OR/HR/RR/mean difference/β） | 小样本探索性研究可能未报告 → 可 confirmed minor 或 needs_review |
| R4_no_dispersion | 报告了均值/百分比但全文无 SD/SE/CI/IQR | 单次读数可能不适用 → 看上下文 |
| R4_no_correction | ≥3 个 p 值但无多重比较策略 | 探索性研究/预注册比较可能不需要 → 常 `needs_review` 或 rejected |
| R4_stats_no_n | 统计段无样本量 | — |
| R3_significance_mismatch | 措辞（significant/not significant）与同句 p 值阈值矛盾 | 自定义阈值/单尾检验时需核对 → 高置信但看阈值声明 |
| R3_threshold | 非标准显著性阈值（如 p<0.10 当显著） | 需看是否预注册 → 中置信 |
| 人工 | 检验与设计匹配（配对数据用独立 t 检验？分类变量用均值检验？多组比较用多次 t 检验？）；选择性报告；把"趋势"说成显著；置信区间/离散度单位 | 这是审稿核心；需领域判断 |

类型示例：`significance_mismatch`、`missing_test_name`、`missing_sample_size`、`missing_effect_size`、
`missing_dispersion`、`multiple_comparisons_unaddressed`、`unusual_significance_threshold`、
`statistical_test_mismatch`（人工）、`underreported_statistics`（人工）。

## 5. `argument_chain` 论证链与逻辑

| 规则 | 查什么 | 局限 |
|---|---|---|
| R6_causal_overclaim | 观察性/单臂/非随机设计下出现 demonstrate/prove/causes/reverses/cure 等因果/绝对措辞 | 需确认设计线索（single-arm/cohort/retrospective 等）真实；机制实验可能有因果证据 |
| R6_overgeneralization | cure/universally/all patients/any patient 等绝对泛化 | — |
| R6_no_limitations | Discussion/Conclusion 全文无 limitation 讨论 | 某些短报告/letter 体裁可无 → 结合 task |
| R6_conclusion_gap | Introduction 有目的/假设，但结论段没有"我们发现/结论"类表述 | 低置信，可能只是表述方式 |
| 人工 | 因果倒置、循环论证、替代解释未排除、结论超出数据、假设→方法→结果→结论断点、以偏概全、把相关当机制 | 需要理解论证结构 |

类型示例：`causal_overclaim`、`overgeneralization`、`limitations_not_stated`、`conclusion_not_linked_to_aim`、
`logical_gap`、`alternative_explanation_unaddressed`。

## 6. `academic_compliance` 学术规范与可发表性

| 规则 | 查什么 | 局限 |
|---|---|---|
| R1_missing_section | 缺核心章节（methods/results/discussion/abstract/introduction） | 体裁不同（letter/preprint）可能合理 → 结合 task |
| R2_missing_ethics / consent | 涉及人/动物但无伦理声明、无知情同意 | 无伦理声明是硬伤；审批号缺失需作者补 → confirmed / needs_review |
| R2_missing_data_availability | 无数据可用性声明 | 大多数期刊要求 |
| R2_missing_funding / conflict | 无基金/利益冲突声明 | 期刊政策不同 → 常 needs_review |
| R2_missing_registration | 提到临床试验但无注册号 | 需确认是否确为试验 |
| 人工 | 图表来源/版权、重复发表/拆分发表、作者贡献、撤稿/更正声明、依赖资助限制、数据/代码可获得性具体性 | 无输入材料的不臆测；在 coverage scope 写清限制 |

类型示例：`missing_ethics_statement`、`missing_informed_consent`、`missing_data_availability`、
`missing_funding_statement`、`missing_conflict_statement`、`missing_trial_registration`、`missing_section`、
`missing_reference_list`、`structure_incomplete`。

## 规则查不到、必须人工补的清单

- [ ] 被引文献主张 vs 本文论断（有原文才 confirmed；否则 needs_review）
- [ ] 检验方法与设计/数据类型是否匹配
- [ ] 论证链：假设→结果→结论的断点、替代解释、因果倒置、外推
- [ ] 同一数字/术语/方向在摘要/正文/图表/补充材料间的矛盾
- [ ] 对照设置是否恰当、是否存在未控制的混杂
- [ ] 图表来源/版权、作者贡献、数据共享的具体性
- [ ] 领域特有的报告规范（CONSORT/STROBE/ARRIVE/PRISMA 等；若 task 未要求，在 scope 说明未对照）
