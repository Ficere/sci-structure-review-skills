---
name: manuscript-structure-diagnosis
description: 对一篇完整学术稿件做结构级诊断并给出作者可直接执行的修改方案：把问题定位到章节/段落/句子（可逐字引用的锚点），按六个维度（研究问题与贡献主张对齐、章节结构与叙事顺序、论证链与论据对应、段落关系与衔接、重复内容、结论边界与表述尺度）分类、给严重度与置信度，并把每个问题转成定点编辑动作（移动/合并/拆分/改写收窄/加过渡/删重复/补限制），同时保留事实—来源映射、六维覆盖表、作者确认项与版本边界；不重写整篇稿件、不新增材料外数字/引用。Triggers: diagnose and revise scientific paper structure, structural review, argument-chain audit, section order, claim-evidence alignment, redundancy detection, conclusion boundary, executable edit plan, 论文结构诊断, 逻辑优化, 改稿方案.
---

# 论文结构与逻辑诊断：先定位，再分类，再给可执行编辑

交付的不是一份「写作原则清单」，而是对**这篇稿件的这个版本**的结构诊断：
「哪一段/哪一句、属于六类中的哪一类、为什么是结构问题（不是风格偏好）、作者下一步具体改什么、
依据是什么、哪些需要作者确认」。每个判断都能回到原文逐字锚点；不虚构缺陷，不把风格偏好当结构错误，
不整篇重写，也不新增材料以外的数字/引用。

## 何时使用

- 输入是一篇完整或接近完整的稿件（PDF/DOCX/MD/TXT；参考文献、摘要、各章节），任务是
  「结构/逻辑诊断、章节顺序、论证链、重复内容、结论边界、可执行修改方案」。
- 要求输出可编辑的结构化诊断（JSON）与编辑计划（JSON），以及供作者/评审阅读的 Markdown 报告。
- 英译触发词见 frontmatter。**不适用**：只要语言润色/翻译/排版、只要从材料写一篇新稿（用写作类
  Skill）、或只评审科学事实正确性（本 Skill 不联网查证）。
- 题面允许只交可编辑 JSON/Markdown；**不要求**整篇改写稿或 PDF。本 Skill 默认不重写稿件，
  只交诊断 + 定点编辑提案（作者可逐条接受/部分接受/驳回）。

## 不变量（硬约束）

1. **先读稿件再判断**：必须先用 `extract_manuscript.py` 得到带 ID 的段落/句子，再逐段阅读
   `manuscript.json` 或 `manuscript.txt`。不靠标题或领域标签猜内容；不把程序候选直接当结论。
2. **锚点必须逐字存在**：每个 issue 的 `location.anchor` 必须来自其段落/句子原文（空白归一化后
   逐字匹配；可用 `...` 连接两段原文）；每条 evidence 的 `quote` 必须出现在稿件或提供材料中。
   编造/改写引文会被 `validate.py` 直接拒绝。
3. **定位到具体位置**：问题必须写到段落/句子级（`paragraph`/`sentence` + `locator` + `anchor`）；
   「整体逻辑不够清晰」这类无定位建议不合法。
4. **结构问题 ≠ 风格偏好**：每个 issue 写 `why_structural`（为什么影响论证链/章节功能/结论边界，
   而不是用词或句式偏好）；不确定的标 `confidence=medium/low` 并写清作者要核什么。
5. **改得动**：每个 issue 至少对应一个 edit；edit 是定点动作（移动到哪/与哪段合并/从哪拆/
   哪句收窄/删哪句重复/在哪加过渡/补哪句限制），不能是「整篇重写」或「请提升清晰度」。
6. **不新增事实**：edit 的 `before` 必须逐字来自稿件；`after`（若给）不得引入稿件里没有的数字
   或参考文献编号，且保持局部（≤120 词）。移动/合并/插入必须给 `target.location`。
7. **六类全覆盖**：`coverage` 必须含六个类别；有真实问题标 `issues_found` 并列出 issue id，
   没有发现问题标 `no_material_issue` 并写清检查了什么（不是「不重要」）；不适用标
   `not_applicable` + note。
8. **稿件不被改动**：`change_log.manuscript_modified=false`；输出是提案。不会自动改原稿，
   也不会生成未经要求的整篇改写稿。
9. **Skill 包只含文本**：本目录只有 `.md/.py/.json/.txt`，无二进制；示例输入/输出均为文本。

## 运行契约（以 `/input`、`/app/output` 为准）

- Skill 挂载 `/skills/weekly-skill`；输入 `/input`：`case.json`（含 `case_id` 与 `output_contract`）、
  `task.md`、主稿件（PDF/DOCX/MD/TXT）以及可选支撑材料（审稿意见、提纲、事实底稿、期刊规范等）。
  工作目录 `/app/work`；最终结果写 `/app/output`。
- 预算：**64 次模型请求、900 秒、每次回复 16384 tokens**；3 个固定隐藏案例独立运行。
  先保存可用产物（diagnosis+edit plan+report），再增量补充细节。
- 输出根字段来自输入 `output_contract`。默认公开字段：`case_id, status, deliverable,
  preserved_facts, evidence_map, change_log, version_boundary`。**以实际读取到的
  `case.json.output_contract` 为准**；`result.json` 必须包含每个键 + `case_id`；未知键填 null 时
  在 `exceptions` 说明（可在 `work/agent_meta.json` 放同名键）。
- 依赖：Python 3 标准库；可选 `python-docx`（DOCX 标题样式）、`PyMuPDF`/`pdftotext`/`pypdf`/
  `pdfplumber`（PDF 文字）。无这些库时有 ZIP/XML 与简单 PDF 回退；扫描 PDF 会 warning，
  不要猜原文。
- 资源限制（Skill 包）：≤50 个 UTF-8 文本文件、单文件 ≤500KB、总计 ≤2MB、无符号链接。

## 命令约定

```bash
SKILL=/skills/weekly-skill; W=/app/work; O=/app/output; IN=/input
mkdir -p "$W" "$O"
PY=python3
```

### Step 0 — 环境探测 + 发现输入

```bash
$PY "$SKILL/scripts/probe_env.py" --work "$W"
$PY "$SKILL/scripts/discover.py" --input "$IN" --work "$W"
```

读 `$W/env_report.json`（PDF 文字路线、是否有 python-docx）与 `$W/case_context.json`：
`case_id`、主稿件路径/类型、支撑材料、语言、`output_contract_fields`、`required_sections`、
`word_limit`、`instruction`。主稿件选取顺序：`case.json` 显式路径 > 名字/目录含
manuscript/draft/paper 的文本 > 最大的文本文件；若选错，可在 `case_context.json` 里改
`manuscript_path`/`manuscript_kind` 后重跑 Step 1（或把正确稿件作为唯一文本文件）。

### Step 1 — 抽取带 ID 的段落/句子

```bash
$PY "$SKILL/scripts/extract_manuscript.py" --input "$IN" --work "$W"
```

产物：`manuscript.json`（章节 `S1..`、段落 `P1..`、句子 `P1.S1`、角色、定位 `locator`、页/节、
引用标记/数字/统计线索）、`manuscript.txt`（可读纯文本）、`materials.json`（支撑材料段落
`M1..`）、`corpus.txt`。**通读 `manuscript.txt`**（长稿按章节读）；记下：
研究问题/目的、贡献主张、章节顺序与篇幅、方法设计（实验 vs 观察/横断面/问卷）、
每个结果数字、主要论断与证据、讨论/结论的措辞、局限说明、参考文献表。
若 `warnings` 提示无标题/章节识别差，用段落内容自行确认结构并在 coverage note 里说明。

### Step 2 — 运行确定性结构信号（候选，不是结论）

```bash
$PY "$SKILL/scripts/analyze_structure.py" --work "$W"
```

`analysis.json` 包含 `metrics`（章节顺序/字数/设计线索）、`maps`（研究问题句、贡献句、
claim 候选）与 `candidates`（`C1..`，每个带 category/detector/severity_hint/location/related/
signal，`needs_judgment=true`）。覆盖六类候选：
- **section_structure**：重复/缺失/顺序异常章节（Results 在 Methods 前、Discussion 在 Results
  前等）、章节失衡、空章节、单段超长章节；
- **research_question_alignment**：无明确问题/目的句、问题未被结论呼应、贡献主张未在结果中兑现、
  问题关键词在结果中消失、标题摘要不对齐；
- **argument_chain**：claim 句 ±1 句内无引用/数字/统计/图表/测量句、观察性设计下的因果措辞、
  「显著」但段落无统计量、正文引用号无对应参考文献；
- **redundancy**：跨节逐字/近义重复句、重复段落、跨 ≥3 节重复短语；
- **paragraph_relations**：章节/段落间缺过渡、结果后跳转、超长/过短段落、无引用/无数据且偏离
  章节主题的段落；
- **conclusion_boundary**：绝对化/证明式措辞、过度外推、观察性设计得出因果结论、结论出现
  结果里没有的数字、摘要数字不在结果、结论与结果脱节、缺局限说明。

**必须人工复核候选**：逐条回到原文上下文，只保留真实的结构问题；把风格偏好、领域惯例
（如 Letters 的结构、理论论文的章节顺序）、检测器误报剔除。可以合并多个候选为一个 issue
（如「结论过度外推」同时有 universal 措辞 + 缺局限），也可基于阅读补充候选未覆盖的真实问题。
每个 issue 必须能指出原文锚点与结构后果；**不要为了凑数制造问题**。

### Step 3 — 写 `$W/diagnosis.json`（你的判断与证据）

字段与完整示例见 `reference/diagnosis_edit_schema.md`；六类判断要点/常见误报见
`reference/category_playbook.md`。核心结构：

```json
{
  "case_id": "CASE-ID",
  "manuscript": {"title": "...", "source": "manuscript.md", "sha256": "..."},
  "overall": {"verdict": "minor|moderate|major_structural_revision",
              "summary": "≥40 词的总判断（先给最影响论证链的 2–3 件事）",
              "strengths": ["..."], "main_problem_ids": ["D2", "D6"]},
  "coverage": {
    "research_question_alignment": {"status": "issues_found|no_material_issue|not_applicable",
                                    "issue_ids": ["D1"], "note": "检查了什么"},
    "section_structure": {...}, "argument_chain": {...},
    "paragraph_relations": {...}, "redundancy": {...}, "conclusion_boundary": {...}
  },
  "issues": [
    {"id": "D1", "category": "一至六类之一", "severity": "high|medium|low",
     "title": "一句话问题（不是原则）",
     "location": {"section": "Introduction", "paragraph": "P3", "sentence": "P3.S2",
                  "locator": "§Introduction ¶3", "anchor": "从该句逐字复制的文本（≥12 字符）"},
     "observation": "稿件里实际发生了什么（≥20 字，可核对）",
     "evidence": [{"quote": "稿件/材料中的逐字引文", "sentence": "P3.S2", "locator": "§Introduction ¶3"}],
     "why_structural": "为什么影响论证链/结构/结论边界，而不是风格偏好",
     "recommended_action_ids": ["E1"], "confidence": "high|medium|low",
     "author_check": "作者接受前要确认什么（或接受/部分接受/驳回的依据）"}
  ],
  "no_issue_notes": [{"category": "...", "note": "已检查但未发现结构问题的说明"}]
}
```

**判断尺度**
- `severity=high`：阻断论证链/让读者误读证据或结论（章节顺序反了、因果结论来自相关设计、
  结论绝对化且无局限、关键主张无证据）。
- `medium`：明显影响可读性与证据对应，但核心论证仍成立（贡献承诺未兑现、跨节重复、
  结论出现新数字、引用/参考文献断裂）。
- `low`：局部衔接/段落组织（缺过渡、过长段落、重复短语）。
- `confidence`：对稿件事实的把握（原文明确=high；依赖领域惯例/需作者确认=medium/low）。
- 风格/语言问题（被动语态、句式长短）**不要**列为结构 issue；若作者要求顺带提示，放
  `no_issue_notes` 或单独说明，且不要占用六类 issue。

### Step 4 — 写 `$W/edit_plan.json`（可执行动作）

```json
{
  "case_id": "CASE-ID",
  "principle": "locator-targeted edits only; no wholesale rewrite; no new facts; author decides",
  "edits": [
    {"id": "E1", "issue_ids": ["D1"], "action": "move|merge|split|delete|shorten|qualify_claim|
       add_transition|reorder_section|add_limitation|align_claim|remove_redundant|other_targeted",
     "source": {"location": "§Discussion ¶3", "paragraph": "P9", "sentence": "P9.S1",
                "anchor": "逐字原文（必须出现在该段/句）"},
     "target": {"location": "After §Results ¶2 (before P12)", "paragraph": "P12"},
     "instruction": "作者可照做的定点动作（≥25 字，含位置/操作；不要泛泛而谈）",
     "before": "（可选）被替换/删除的逐字原文",
     "after": "（可选）局部替换文本（≤120 词；不得含稿件外数字或新引用编号）",
     "expected_effect": "改完后结构上的具体变化",
     "author_confirm": "作者需确认的事项",
     "depends_on": [], "priority": 1}
  ],
  "ordering": ["E1", "E2", "..."],
  "not_changed": ["原稿正文（仅提案）", "..."]
}
```

- `move/move_sentence/move_paragraph/merge/merge_paragraphs/split/split_paragraph/
  add_transition/add_sentence/reorder_section/reorder_paragraphs/add_limitation/move_evidence`
  必须写 `target.location`（移到哪/并入哪/插在哪）。
- `delete/remove_redundant/shorten/condense/qualify_claim/tighten_claim/align_claim/
  rewrite_sentence/add_scope_statement` 可原地（target 可写 `(in place)`）。
- `after` 是**可选**的局部建议；不是整段/整篇重写。合并整段时拆成多个小 edit。若作者只想收到动作，
  可只写 `instruction` + `expected_effect`，不要用 `after` 偷渡新内容。
- issue 的 `recommended_action_ids` 与 edit 的 `issue_ids` 必须双向一致；`ordering` 覆盖所有 edit
  且 `depends_on` 只能依赖前面的 edit（例如「先重排 Results 再检查过渡」）。
- 不写整篇改写稿/不写新摘要全文；若某类确实没有材料问题，coverage 写 `no_material_issue`，
  不需要凑 edit。

### Step 5 — 自检（硬门禁）

```bash
$PY "$SKILL/scripts/validate.py" --work "$W"
```

`V01–V16` 检查：case_id、issue schema（六类/严重度/必需文本）、**锚点必须逐字存在于所指段落/
句子**、evidence 引文在稿件/材料中存在、六维 coverage 完整且与 issue 双向一致、issue 数与
edit 结构、action 合法、instruction 可执行（非泛泛建议）、目标定位、before/anchor 存在、
after 不引入新数字/新文献编号且 ≤120 词、issue↔edit 双向链接、ordering/依赖、overall 完整性。
失败会列出 `Vxx` 与修法；修到 `fail=0`（`V06b_issue_count` warning 表示 issue <3，可接受但要确认
是否漏判）。

### Step 6 — 组装交付

```bash
$PY "$SKILL/scripts/assemble.py" --work "$W" --out "$O"
```

输出到 `/app/output`：
- `structural_review.md`：总判断、六维覆盖表、按优先级排列的问题（位置/逐字引文/观察/证据/
  为什么是结构问题/对应 edit 的 From→To/Instruction/预期效果/作者确认）、执行顺序表、已检查
  无问题项、证据与结构映射、范围与未改动声明。
- `diagnosis.json`、`edit_plan.json`：可继续编辑的结构化诊断与计划（原样复制）。
- `evidence_map.json`：研究问题/贡献句/claim 候选/设计线索/章节表/issue→定位映射。
- `preserved_facts.json`：稿件中的数字事实与定位（不新增任何事实的声明）。
- `change_log.json`：仅提案、原稿未改、每个 edit 的 issue 关联。
- `version_boundary.json`：稿件 sha256、范围、作者确认项、未覆盖内容、局限。
- `compliance_checks.json`、`exceptions.json`、`result.json`（含全部 `output_contract` 字段 +
  `case_id` + 额外 `diagnosis/edit_plan/coverage/artifacts/summary`）。
`status`：`fail>0 → failed`；有警告/降级 → `partial`；否则 `ok`。重复运行可复现（无时间戳）。

### Step 7 — 时间不够时的保底顺序

1. 先跑 Step 0–2，拿到段落/句子 ID；
2. 先写 3–5 个最确定的高影响 issue（含锚点/证据）与对应 edit，跑 Step 5/6 产出完整交付；
3. 再补足六维 coverage（没问题的写 no_material_issue+note）与低严重度问题；
4. 保证 `result.json`、`diagnosis.json`、`edit_plan.json`、`structural_review.md` 已存在且
   `status` 诚实。

## 常见异常与处置

| 现象 | 处置 |
|---|---|
| 没有识别出章节标题（纯文本/格式乱） | `manuscript.json` 仍有段落/句子 ID；用段落内容判断结构，在 coverage note 与 `exceptions` 说明角色为推断 |
| PDF 扫描/抽不出字 | `extract_manuscript.py` 返回空或 warning；尝试 OCR/harness 工具；仍不行则如实标 `status=failed`/`partial` 并说明，绝不编造原文 |
| 主稿件选错（选到审稿意见/附录） | 在 `case_context.json` 改 `manuscript_path`/`manuscript_kind` 后重跑 `extract_manuscript.py` 与 `analyze_structure.py` |
| 候选太多/误报 | 逐条读原文，只保留能指出结构后果的；覆盖里写清拒绝理由（no_issue_notes）；审查质量比数量重要 |
| 某类确实没问题 | coverage 写 `no_material_issue` + note；不凑 issue |
| 作者材料里有审稿意见/提纲 | 可作为 evidence 支持的 `materials.json` 段落（`M1..`），但 issue 的 location 必须锚定稿件本身 |
| 稿件的设计类型难判 | `analysis.metrics.design.type` 仅供参考；以 Methods 原文为准，不确定时把因果措辞 issue 的 confidence 降为 medium 并在 author_check 写明 |
| 需要改标题/摘要 | 作为 issue 的 action（如 align_claim/reorder_section），锚定标题/摘要句；不要重写全文 |
| output_contract 有未知字段 | 在 `work/agent_meta.json` 放同名键；否则 null + `UNMAPPED_CONTRACT_FIELD` |
| 预算快到 | 先交付已确认的 issue/edit + 完整 coverage + report，后续再补低优先级项 |

## 自检（不依赖隐藏案例）

```bash
python3 "$SKILL/scripts/selfcheck.py" --work work
```

在 `work/_selfcheck/` 合成一篇含六类问题的稿件（Discussion 在 Results 前、贡献承诺未兑现、
横断面设计因果结论、跨节逐字重复、章节缺过渡、结论绝对化+无局限+新数字），真实运行
`discover → extract → analyze → validate → assemble`，并做 11 个负例（编造锚点、未知段落、缺
coverage、非法类别、泛泛建议、after 新数字、未知 issue 链接、edit 锚点伪造、缺 target、整篇
重写、after 超长）。期望 `RESULT: PASS (45/45 checks)`。合成案例只验证流水线与门禁，不代表
隐藏案例，也没有平台分数。

## 文件清单

| 路径 | 用途 |
|---|---|
| `scripts/probe_env.py` | 探测库/PDF 路线，写 `env_report.json` |
| `scripts/discover.py` | 发现 case.json/稿件/材料/输出契约 → `case_context.json` |
| `scripts/extract_manuscript.py` | 稿件 → 章节/段落/句子 ID + 引用/数字/统计线索 + 材料 |
| `scripts/analyze_structure.py` | 确定性结构候选（六类 detector）+ 指标/映射 → `analysis.json` |
| `scripts/validate.py` | 诊断与编辑计划的硬门禁（锚点/覆盖/可执行/不新增事实/一致性） |
| `scripts/assemble.py` | 生成 review/evidence_map/preserved_facts/change_log/version_boundary/result |
| `scripts/selfcheck.py` | 合成稿件 + 11 个负例自检 |
| `reference/input_contract.md` | 输入布局、契约字段同义词、主稿件选择规则 |
| `reference/diagnosis_edit_schema.md` | diagnosis/edit_plan 全字段 + 示例 + 动作表 |
| `reference/category_playbook.md` | 六类定义、判断问题、常见误报、编辑动作模板 |
| `reference/quality_checklist.md` | rubric 映射与交付前检查表 |
| `reference/troubleshooting.md` | 校验/异常码与修复 |
| `examples/` | 合成稿件与示例输出（仅文本） |

原则：**能指回原文的判断才算诊断；能让作者照着改的才叫方案。**
