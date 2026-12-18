---
name: manuscript-quality-review
description: 科研论文质量审查：对完整论文文本做六面审查（事实核验/内部一致、引用支持、方法设计、统计报告、论证链、学术规范），产出逐条可定位、带原文引用与证据、分严重度/状态的结构化问题清单（confirmed/needs_review/not_an_issue）、修改建议与覆盖声明；适用于“论文质量审查 / manuscript quality review / pre-submission review / peer review checklist / 审稿前自查 / 结构化 findings / 证据定位 / 误报控制”等场景。
---

# 论文质量审查：发现问题，也给出证据

把一篇**完整论文文本**变成一份"可交办"的审查结果：六类检查项逐条给结论；每条问题有**原文引用** +
**精确位置**（段落 id / 章节 / 行号 / 句子 id）+ **判断依据** + **严重度** + **修改建议**；需要外部来源
才能判断的（例如"引用是否支持论断"）标 `needs_review`，不硬判；查过没问题的记 `not_an_issue`；确实没查
的写清原因——而不是交一篇"本文结构完整、论证较充分"的评语。

核心方法：**规则化预筛（prescreen）→ 人工/模型逐条核对并增删 → 结构化 findings + coverage →
门禁校验（quote 逐字存在、locator 落在对应段落/行、六面覆盖、候选决定有记录）→ 审查报告**。

## 何时使用

- 「审查这篇论文/稿子哪里有问题」「投稿前自查」「按 checklist 做结构化审稿」「找出方法/统计/引用/论证/
  规范问题并给证据」「区分事实错误、证据不足、规范问题和建议」「带定位的 findings 清单」
- "manuscript quality review", "pre-submission peer review", "structured review report with evidence",
  "six-facet review", "audit the manuscript's statistics/citations/ethics statements".
- 输入是一篇**全文**（或长篇文本）；不是摘要片段（片段也要如实标注范围）。

不要用本 Skill：
- 论文润色/翻译/改写、查重、投稿排版、语言校对（只审质量，不替作者重写整篇）；
- 要求"必须找出 N 个错误"或"按预设结论写缺陷"的请求（本 Skill 只依据文本证据，找不到就记为未发现/
  未检查，不制造问题）；
- 需要联网核实被引论文、重算统计量、查看原始数据/图的请求（不在输入里的一律 `needs_review` 并说明）。

## 不变量（任何一步都不能破）

1. **只依据输入文本**：结论只来自给定的论文文本与随包材料；不引用未提供的文献内容/数据当证据。
2. **逐条有定位**：每条 finding 的 `quote` 必须是论文中**逐字**出现的片段（空白归一化后子串匹配），
   `locator`（段落 `P001`、章节、行号、句子 `P001-S1`）必须与 quote 实际所在位置一致。**缺席类问题**
   （缺伦理声明、缺限制段…）没有原文可引：设 `"absent": true`、`quote:""`，并在 `locator.note` 写清
   缺什么、建议加在哪。
3. **分类型**：每条 finding 有 `facet`（六类之一）、`type`（机器可读类型，如 `numeric_inconsistency`、
   `citation_missing_reference`、`causal_overclaim`、`missing_ethics_statement`）、`severity`、
   `status`、`rationale`、`evidence`、`suggested_fix`、`confidence`。事实错误 / 证据不足 / 规范问题 /
   建议性意见分开呈现（通过 type + status + severity + needs_human_review 区分）。
4. **不硬判无法确认的事**：需要被引文献原文、原始数据、图或作者确认才能定的 → `status: "needs_review"`
   + `needs_human_review: true` + 说明"如何核实"。**不得**把"可能"写成"确认错误"，也不得编造引用内容/数值。
5. **六面覆盖**：`coverage.json` 必须为六个 facet 各给一条：`checked`（true/false）、`scope`（查了什么）、
   未查则 `not_checked_reason`。查过的 facet 不能有 0 条记录：没问题就写 `status: "not_an_issue"` 的记录
   或在 scope 里写明"未发现问题"；但 `checked:false` 时不能有 `confirmed` 的 finding。
6. **误报可审计**：预筛候选逐条决定（`candidate_decisions`：accepted/refined/rejected/needs_review）；
   被否掉的写 `suppressed` 及理由；`accepted` 的候选通常对应一条 finding（`source_candidate`）。
7. **不冒充满分/完整**：没查的写没查；没找到的写"未发现"；不编造日志、金标准或平台分数。

## 运行契约

- 输入：`/input/case.json`（`case_id`、`task_instruction`、`output_contract`）、`/input/task.md`、
  `materials/`（或 `/input` 下）的**论文全文**（`.md`/`.txt`/`.docx`/`.pdf`；PDF 需有文本层）。
- 工作目录：`/app/work`；输出：`/app/output`。
- 输出：
  - `review_report.md`（结构化审查报告：摘要、覆盖表、按六面分类的 findings、需要人工复核项、误报控制日志、
    范围与未查项）
  - `findings.json`（结构化 findings + 计数 + coverage + 候选决定 + 抑制日志）、`findings.csv`
  - `coverage.json`（六面覆盖，含 scope / not_checked_reason 与每面计数）
  - `evidence_index.json`（每条 finding 的 quote→locator→verified 索引 + 未决定候选）
  - `result.json`：**必须**含 `case_id` + `output_contract` 每个字段（脚本按关键字映射，`--assign` 可覆盖）
- Skill 目录：`/skills/weekly-skill`（下文 `$SKILL`）。脚本只依赖 Python 3 标准库；docx/pdf 解析为可选
  依赖（`probe_env.py` 会探测）。**无网络**。
- 预算：64 模型请求 / 900 秒 / 每响应 16k tokens。脚本秒级；不要对大文本反复重跑（通常 prescreen 1 次、
  build 1–3 次）。
- 提交资源限制：≤50 UTF-8 文本文件、单文件 ≤500KB、合计 ≤2MB、无符号链接。

## 工作流（按顺序执行）

### Step 0 — 侦察（~5 秒）

```bash
SKILL=/skills/weekly-skill; W=/app/work; O=/app/output; mkdir -p "$W" "$O"
python3 "$SKILL/scripts/probe_env.py" --work "$W"
```

### Step 1 — 读题、清点输入

```bash
python3 "$SKILL/scripts/read_case.py" --input /input --work "$W"
```

- **完整读** `/input/task.md`、`/input/case.json`（尤其 `output_contract` 每个键与 `task_instruction`）和论文全文
  （不要只读 outline；prescreen 只能查机械规则，语义问题要靠你通读）。
- 若 `manuscript_path` 识别错：用 `segment_manuscript.py --manuscript <path>` 显式指定。

### Step 2 — 切分论文，建立可引用坐标

```bash
python3 "$SKILL/scripts/segment_manuscript.py" --input /input --work "$W"
```

产出 `$W/manuscript.md`、`manuscript_index.json`（段落 `P001`…、句子 `P001-S1`…、章节、行号）、
`manuscript_outline.md`、`section_map.json`。先看 `section_map.json`：
- `missing_core`：abstract/introduction/methods/results/discussion/references 缺哪些；
- `missing_compliance`：ethics/data_availability/funding/conflicts 缺哪些；
- 子小节（如 `Statistical analysis`、`Participants`）已继承父章节（`methods`），locator 的 `section` 用父章节名。
通读 `manuscript_outline.md`（长文读 `manuscript.md`）：记下文档结构、研究设计（单臂/观察性/随机/动物/体外）、
关键数字、引用、统计报告、因果/绝对化措辞、伦理与数据声明。

### Step 3 — 运行预筛，逐条核对候选

```bash
python3 "$SKILL/scripts/prescreen.py" --input /input --work "$W"
```

`prescreen.json` / `prescreen.md` 给出候选（`PC01`…），每条带 `rule`、`facet`、`type`、`severity`、
`confidence`、`quote`、`locator`、`rationale`、`suggested_fix`、`needs_human_review`；规则覆盖：

| 规则组 | 查什么（候选） |
|---|---|
| R1 | 缺核心章节（methods/results/discussion/abstract/introduction）、缺参考文献表 |
| R2 | 缺伦理/知情同意（有患者或动物时）、缺数据可用性/基金/利益冲突声明、提到临床试验但无注册号 |
| R3 | 患者/动物/样本计数跨章节不一致；摘要百分比不在结果；"not significant" 与 p<0.05 矛盾；非标准显著性阈值 |
| R4 | 有 p 值却全文没有检验名；没有样本量 n；没有效应量/置信区间；没有离散度；多个 p 值未提多重比较；统计段无 n |
| R5 | 有干预但无对照/比较组；队列无纳入排除标准；动物实验无随机/盲法；无样本量依据（功效分析）；体外实验无重复说明 |
| R6 | 观察性/单臂设计下的因果/绝对化措辞（demonstrate/reverses/cure…）；无局限性讨论；结论未回应目的；overgeneralization |
| R7 | 数字引用 [n] 无对应文献；文献未被引用；作者-年份引用与文献表不匹配；"previous studies have shown [x]" 类引用论断需核对原文 |

**每条候选都要决定**（写进 `findings.json` 的 `candidate_decisions`）：
- `accepted`：候选属实 → 转成 finding（`source_candidate` 指向它，可精修 title/rationale/severity）；
- `refined`：方向对但需要改 quote/locator/类型/严重度 → 同样以 `source_candidate` 关联；
- `rejected`：误报 → 不写 finding，并在 `suppressed` 写理由（如"探索性研究/期刊政策差异/文本已交代"）；
- `needs_review`：证据不足或需作者/外部来源确认 → 写成 `status: "needs_review"` 的 finding。
注意：预筛是机械规则，**可能误报**（如参考文献编号后拆分/行内引用、方法未写≠未做、`OR` 是普通词等）。
逐条读候选引用的原句再决定；同时**补充规则查不到的问题**（见下）。

**必须自己补充的语义审查**（预筛不判）：
- 引用支持：被引文献实际主张是否支持本文论断（无原文 → `needs_review`，不要断言 mismatch）；引用是否张冠李戴；
- 事实核验：正文/摘要/图表之间有无数字、术语、单位、样本量、结论方向矛盾（预筛只抓常见计数与 %）；
- 方法设计：对照/盲法/随机/纳入排除是否真的缺失，还是文本没写（"方法可接受但报告不全" vs "方法有缺陷"）；
- 统计：检验与设计是否匹配（配对/重复测量用了独立 t 检验？分类变量用 t 检验？）、是否把相关当因果、是否
  p-hacking/选择性报告（文本证据）；
- 论证链：假设→结果→结论是否有断点、循环论证、因果倒置、外推超出数据；
- 学术规范：图/表来源与版权、数据可用性、伦理、作者贡献、重复发表等（无输入材料时不臆测，写清范围）。

### Step 4 — 写 `findings.json` 与 `coverage.json`

`$W/findings.json`（模板 `templates/findings.template.json`；schema 见 `reference/findings_schema.md`）：

```json
{
  "review_scope": "six-facet quality review of the supplied full manuscript text",
  "candidate_decisions": {"PC01": "accepted", "PC02": "needs_review", "PC10": "rejected", "...": "..."},
  "suppressed": [{"candidate_id": "PC10", "facet": "statistics_reporting", "reason": "为什么是误报/不构成本文缺陷"}],
  "findings": [
    {"id": "F01", "facet": "academic_compliance", "check_item": "ethics_statement",
     "type": "missing_ethics_statement", "severity": "major", "status": "confirmed",
     "title": "一句话说清问题", "quote": "", "absent": true,
     "locator": {"section": "methods", "paragraph_id": null, "line_start": null, "line_end": null,
                 "note": "absent; add an Ethics statement ..."},
     "rationale": "为什么是问题（≥20 字符）", "evidence": "查了什么/依据（引文、对照句、规则）",
     "suggested_fix": "具体怎么改（confirmed 必填）", "confidence": "high",
     "needs_human_review": false, "source_candidate": "PC01"},
    {"id": "F07", "facet": "statistics_reporting", "check_item": "significance_reporting",
     "type": "significance_mismatch", "severity": "major", "status": "confirmed",
     "title": "…", "quote": "原句逐字片段", "absent": false,
     "locator": {"paragraph_id": "P007", "section": "results", "line_start": 31, "line_end": 31, "sentence_id": "P007-S3"},
     "rationale": "…", "evidence": "…", "suggested_fix": "…", "confidence": "high",
     "needs_human_review": false, "source_candidate": "PC07"}
  ]
}
```

要点：
- `facet` 只能是六类之一：`fact_consistency` / `citation_support` / `methods_design` /
  `statistics_reporting` / `argument_chain` / `academic_compliance`；`check_item` 写具体检查项
  （internal_consistency / citation_reference_match / control_setting / significance_reporting /
  causal_language / ethics_statement…）。
- `status`：`confirmed`（文本证据足够确认）/ `needs_review`（需外部来源、原始数据、图或作者确认；
  `needs_human_review: true`）/ `not_an_issue`（查过，不构成问题——用于记录"已查未见异常"，计入覆盖不计入问题）。
- `severity`：`critical`（推翻结论/不可发表级）/ `major`（结论可信度或可发表性受影响）/ `minor`（报告/
  表述/规范缺口）/ `info`（建议）。严重度只描述影响，不等于"作者有错"。
- `quote`/`locator`：从 `prescreen.json` 复制，或从 `manuscript_outline.md` 复制原句 + 段落/行号；
  不确定就先用 `prescreen` 候选的 quote。`absent:true` 的 finding 不要写 quote，`locator` 写 `section`+`note`。
- `evidence`：写"检查了什么/对照了哪句/哪条规则"；`confirmed` 必须有非空 evidence 和 `suggested_fix`。
- 不要重复：同 `facet+type+quote` 只能一条。同一句可以支持不同类型（不同 `type`）的问题。
- **不编造**：不要把未在文本中出现的"问题"写成 confirmed；不确定的用 `needs_review`；没查的写进 coverage 的
  `not_checked_reason`；不要声称"已与作者确认/已核对原文献"。

`$W/coverage.json`（模板 `templates/coverage.template.json`）：

```json
{"facets": {
  "fact_consistency": {"checked": true, "scope": "数字/单位/术语在摘要-方法-结果间的一致性；摘要值 vs 结果", "notes": "…"},
  "citation_support": {"checked": true, "scope": "数字/作者-年份引用与文献表逐条匹配；未引用文献；论断归属标 needs_review", "notes": "被引全文未提供"},
  "methods_design": {"checked": true, "scope": "设计/对照/纳入排除/随机/盲法/样本量依据/重复", "notes": "…"},
  "statistics_reporting": {"checked": true, "scope": "检验名/n/效应量/CI/离散度/多重比较/显著性措辞与 p", "notes": "…"},
  "argument_chain": {"checked": true, "scope": "因果/绝对化措辞 vs 研究设计；泛化；局限性；目的-结论对应", "notes": "…"},
  "academic_compliance": {"checked": true, "scope": "核心章节；伦理/同意；数据可用性；基金；利益冲突；注册", "notes": "…"}
 },
 "not_checked_items": ["目标期刊格式（未提供指南）", "被引论文外部核实/原始数据重算（未提供来源）"]}
```

六类都必须出现；`checked:false` 必须给 `not_checked_reason`，且该 facet 不能有 `confirmed` finding；
`checked:true` 建议写 `scope`（查了什么）。

### Step 5 — 校验 + 出报告

```bash
python3 "$SKILL/scripts/validate_findings.py" --work "$W" --out "$W/validation.json"   # 先看错误
python3 "$SKILL/scripts/build_report.py" --work "$W" --outdir "$O" --input /input
```

必须 `FINALIZE PASS`（退出码 0）。常见错误与修法：
- `E_FINDING_QUOTE`：quote 不是论文原文逐字片段 → 从 `manuscript_outline.md`/`manuscript.md` 重新复制；
  缺席问题改 `absent:true` + `locator.note`。
- `E_FINDING_LOCATOR`：段落 id 不存在 / quote 不在该段 / 行号越出该段 / 句子 id 不存在 → 按提示改
  `paragraph_id`/`section`/`line_start`/`sentence_id`（用 `manuscript_index.json` 的真实值）。
- `E_FINDING_DUP`：同 facet+type+quote 重复 → 合并或改 type。
- `E_FINDING_FACET` / `E_FINDING_SEVERITY` / `E_FINDING_STATUS`：枚举值非法。
- `E_FINDING_RATIONALE` / `E_FINDING_FIX` / `E_FINDING_EVIDENCE`：confirmed/needs_review 缺理由/修法/依据。
- `E_COVERAGE_FACET` / `E_COVERAGE_CHECKED` / `E_COVERAGE_REASON` / `E_COVERAGE_CONTRADICTION`：
  六面覆盖缺失、checked 非布尔、未查无理由、未查却有 confirmed。
- `E_DECISION_VALUE` / `E_DECISION_SCHEMA`：候选决定枚举非法；`W_CANDIDATE_UNDECIDED`：还有候选没决定
  （补决定；确实不相关标 rejected 并写理由）。
- `W_ACCEPTED_NO_FINDING` / `W_REJECTED_BUT_CONFIRMED` / `W_SUPPRESSED_BUT_CONFIRMED`：候选决定与 findings
  不一致 → 让 accepted/refined 候选有对应 finding（`source_candidate`），rejected 的不再出现在 confirmed。
- `W_FACT_*` 不适用于本 Skill；`W_SUPPRESSED_SCHEMA`：`suppressed` 应为对象列表。
- `E_SUPPRESSED_REASON`：被抑制/否定的项必须写理由（误报控制可审计）。

`result.json` 契约字段默认映射：`review_report`/`report`/`summary`→`review_report.md`；`findings`/
`issues`→`findings.json`（键含 csv → `findings.csv`）；`evidence_map`/`evidence`/`locator`→`evidence_index.json`；
`coverage`/`checklist`/`facet`→`coverage.json`。字段含义特殊时看 `$W/case_inventory.json` 的
`output_contract`，用 `--assign key=value` 覆盖（可多次）。

### Step 6 — 收尾自检

- 打开 `review_report.md`：摘要是否给出最高严重度的 confirmed 问题；覆盖表六面齐全；每条 finding 有
  位置+原句+理由+证据+修法；`needs_review` 单独列出"如何核实"；误报日志有决定与理由；范围与未查项诚实。
- 对每一条 `confirmed` 自问：只看给定文本，这条成立吗？会不会是"方法没写但可能做了"？如果是 → 降为
  `needs_review`（或补 evidence 说明为什么文本足以确认）。
- 对每一条 `needs_review`：写清缺什么来源/怎么核实，不要含糊"需进一步研究"。
- `coverage.json`：六个 checked 与 scope 与 findings 一致；`not_checked_reason` 真实。
- `findings.json`：`counts` 与报告一致；`candidate_decisions` 覆盖全部预筛候选；`suppressed` 有理由。
- `result.json`：`case_id` + 全部契约字段；`checks.gate=="PASS"`；`status=="completed"`。
- 只交付文本；不编造"与作者沟通/已联网核实/已重算统计"；不交预置答案。

## 六类检查项与预筛规则对照（速查）

| facet（中文） | 检查什么 | 预筛规则 | 必须人工补的 |
|---|---|---|---|
| `fact_consistency` 事实核验 | 数字/单位/术语/样本量/方向在摘要-方法-结果-讨论间一致；引用数字与表/图一致 | R3 计数不一致、摘要 % 不在结果、p 与显著性措辞矛盾 | 图表/正文数值对照、单位/术语/方向矛盾 |
| `citation_support` 引用支持 | 引用与文献表匹配；引用是否支持论断；该引未引/未引却列 | R7 无对应文献、未引用文献、作者年份不匹配、论断归属 | 被引文献主张 vs 本文论断（无原文→needs_review） |
| `methods_design` 方法设计 | 设计/对照/样本量依据/随机/盲法/纳入排除/重复/测量 | R5 无对照、无纳入排除、无随机/盲法/功效/重复 | 设计是否适配问题、偏倚来源、对照是否恰当 |
| `statistics_reporting` 统计报告 | 检验选择与设计匹配、n、效应量/CI、离散度、多重比较、显著性报告 | R4 无检验名/无 n/无效应量/无离散度/无校正、R3 阈值异常 | 检验与设计是否匹配（配对/重复/分类）、选择性报告 |
| `argument_chain` 论证链 | 假设→结果→结论、因果/相关、泛化、局限、循环论证、外推 | R6 因果/绝对化措辞、无局限、结论未回应目的、泛化 | 逻辑断点、因果倒置、替代解释、结论超出数据 |
| `academic_compliance` 学术规范 | 结构完整、伦理/同意、数据可用性、基金、利益冲突、注册、图表来源 | R1 缺章节/文献表、R2 缺伦理/同意/数据/基金/利益冲突/注册 | 期刊要求差异、图片版权/重复发表、作者贡献（按输入判断） |

## 异常处理

- **论文是 PDF/DOCX**：`segment_manuscript.py` 自动提取文本（fitz/pdftotext/python-docx，`probe_env` 会报）；
  扫描版 PDF 无文本层或提取失败 → 如实写"无法解析，未审查"，不假装查过（`coverage` 记 not_checked 原因）。
- **文本被截断/只有摘要或章节缺失**：按实际范围审；`section_map.missing_core` 里的缺章用
  `missing_section` confirmed 记录（若确实缺），同时在报告范围说明"仅基于提供的文本"。
- **缺少参考文献表**：R7 会报 `missing_reference_list`；引用支持只能检查"是否列了文献"，不能检查内容。
- **非英文论文**：预筛正则含部分中文 cue，但覆盖不全 → 以人工通读为准，在 findings 里用原文语言写
  quote/rationale；报告语言随稿件语言。
- **任务只要求部分 facet**（如"只审统计和引用"）：在 `coverage.json` 里把未要求的 facet 标 `checked:false`
  + `not_checked_reason: "task scope excluded ..."`，其余照常；不要对未要求部分硬造 findings。
- **任务要求"必须找出 N 个错误"**：坚持证据标准——找不到就如实说"未发现/不足以确认"；不补造。
- **任务要求重算统计/看图/联网核实引用**：没有提供的数据/图/联网工具 → 不执行，写 `needs_review` + 原因；
  不要伪造数值。
- **没有 case.json / output_contract**：默认交全套文件，`result.json` 含 `deliverables` 与 `case_id`（null），
  在报告中说明契约缺失。
- **稿件超长**：`segment`/`prescreen` 仍可运行（线性扫描）；LLM 通读时按章节分批，`findings` 汇总去重；
  在 coverage 的 scope 里写清覆盖的章节范围。
- **与合同要求命名不同**：`--outdir` 不变，文件名固定；result 的契约字段用 `--assign` 指向实际文件。

## 参考

- `reference/findings_schema.md` — findings/coverage 字段、locator 与缺席类 finding、验证错误码
- `reference/facets_and_checks.md` — 六类检查项定义、预筛规则逐条（查什么/不查什么）、人工补充清单
- `reference/severity_and_false_positives.md` — 严重度/置信度/状态判据、误报控制、常见假阳性
- `reference/quality_checklist.md` — rubric 维度 → 可勾选自检清单
- `templates/findings.template.json`、`templates/coverage.template.json`、`templates/result.template.json`
- `examples/synthetic_case/` + `examples/example_output/` — 合成示例（非正式案例）
- `scripts/selfcheck.py` — 29 项端到端自检（预筛六面覆盖、findings 门禁、报告、误报/覆盖负例）

## 能力边界

- 只审给定文本；不访问网络、不读原始数据、不跑统计、不查看图片/图表（除非环境把图内容转成文本提供）。
- 严重度/置信度含判断；立场是"帮助作者/编辑定位问题"，不是"认定学术不端"。
- 不替代期刊编辑决定、同行评审最终意见；不覆盖写作润色、翻译、查重、排版。
- 未查/未发现 ≠ 没有问题：覆盖声明与 `not_checked_reason` 就是让读者知道边界。
