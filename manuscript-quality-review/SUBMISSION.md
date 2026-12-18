# SUBMISSION — 论文质量审查（manuscript-quality-review）

## 好任务

**面向的场景**：拿到一篇**完整论文文本**（投稿前自查、审稿、结题前质量检查），要在六类检查项上给出
**可交办、可复核**的结论，而不是一段概括性评语：事实核验/内部一致、引用支持、方法设计、统计报告、
论证链、学术规范。每条问题要有原文引用、精确位置（段落/章节/行号/句 id）、判断依据、严重度、修改建议；
需要被引文献原文/原始数据/作者确认才能判断的标"待复核"；查过没问题的留痕；确实没查的写明原因。
典型触发：「审查这篇论文的问题」「投稿前按 checklist 自查」「结构化审稿意见 + 证据定位」「区分事实错误/
证据不足/规范问题」「六面审查」。

**为什么值得做**：AI 审查常见失败是只给评语不给条目、字段粒度不稳定、说"引用不支持"却不给依据、误报失控
（把学科惯例/期刊差异当缺陷）、解析失败就跳过一半内容还交"完整清单"。本 Skill 把「规则化预筛（带原句与
定位）→ 逐条人工/模型核对与增删（候选决定 + 抑制理由）→ 结构化 findings + 覆盖声明 → 门禁（quote 逐字、
locator 一致、六面覆盖）→ 审查报告」固化：机械缺陷自动定位，语义判断显式标 `needs_review`，误报控制
可审计，范围与未查项诚实披露。

**明确不处理**：论文润色/翻译/改写/查重/排版；不联网核实被引论文、不重算统计、不查看原始图（未提供时
一律 `needs_review`）；不按"必须找出 N 个错误"制造缺陷。不预置答案，一切结论在运行时来自 `/input` 文本。

## 好作品

- **入口 `SKILL.md`**：frontmatter `name`/`description`（中英触发词）；不变量、运行契约、Step 0–6 可执行
  工作流（probe → read_case → segment → prescreen → 写 findings/coverage → validate+build → 收尾自检）、
  严重度/状态/候选决定规则、六面检查项与预筛规则对照表、异常处理、边界。
- **脚本分工**（仅 Python 3 标准库；docx/pdf 解析可选；无网络）：
  - `probe_env.py`：Python / python-docx / PDF 提取器 / 转换器探测。
  - `read_case.py`：清点 `/input`（sha256）、识别稿件文件、解析 `output_contract` 与任务线索（六面/格式/关键词）。
  - `segment_manuscript.py`：把论文切成章节/段落/句子（`P001`、`P001-S1`、行号、原始偏移），子小节继承父
    章节；输出 `manuscript_index.json`、`manuscript_outline.md`、`section_map.json`（缺核心段/缺合规声明）。
  - `prescreen.py`：**确定性检查清单引擎**（R1–R7）：缺章节/文献表；伦理/同意/数据可用性/基金/利益冲突/
    试验注册缺失；跨章节计数不一致、摘要 % 不在结果、p 与显著性措辞矛盾、非标准阈值；无检验名/无 n/无
    效应量/无离散度/无多重比较/统计段无 n；无对照/无纳入排除/无随机/盲信/功效/重复；观察性设计下的
    因果/绝对化措辞、无局限、泛化、结论未回应目的；引用无文献/文献未引用/作者-年份不匹配/引用论断待核对。
    每条候选带 rule、confidence、needs_human_review、逐字 quote、locator；缺席类 `absent:true`。
  - `validate_findings.py`：schema + 证据门禁——quote 必须逐字存在于论文；locator 段落/行/句必须与 quote
    所在位置一致；`confirmed` 必有 rationale+evidence+suggested_fix；缺席类需 `absent:true`+section/note；
    同 facet+type+quote 去重；六面覆盖齐全、checked 布尔、未查需理由且不能有 confirmed；候选决定枚举与
    一致性（accepted/refined 需有 finding；rejected/suppressed 需理由且不得同时 confirmed）；`needs_review`
    需 rationale；evidence 索引；所有错误给可修的 code。
  - `build_report.py`：组装 `review_report.md`（摘要、最高严重度问题、六面覆盖表、按 facet 的
    finding 块[严重度/状态/位置/原句/理由/证据/修法/置信度/候选来源]、needs_review 清单、误报控制日志+抑制
    理由、已查未见异常、范围与未查项、文件清单）、`findings.json`、`findings.csv`、`coverage.json`、
    `evidence_index.json`、`result.json`（`case_id` + 全部契约字段，支持 `--assign`）；门禁 `FINALIZE PASS/FAIL`。
  - `selfcheck.py`：合成材料 29 项端到端自检。
- **可复用**：`reference/` 4 篇（findings schema/门禁、六面与预筛规则、严重度与误报控制、质量清单）、
  `templates/` 3 个、`examples/` 合成输入 + 纯文本示例输出（预筛候选、agent 编写的 findings/coverage、完整
  报告、findings.json/csv、evidence_index、result）。无案例硬编码；换案例只重做 Step 1–4 的审查判断。
- **公开仓库**：`GITHUB_URL.txt` 指向 `Ficere/sci-structure-review-skills` 的 `manuscript-quality-review/`
  目录（未登录可打开）。

## 好效果

**本地实际执行（合成自备论文，非平台隐藏案例）**：

```
PY=/Users/dp/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/bin/python3
$PY outputs/scripts/selfcheck.py --work work/selfcheck
→ RESULT: PASS (29/29 checks)
```

29 项覆盖：probe_env；read_case 识别稿件 + 契约键；segment（11 段、26 句；缺核心段=无；缺合规声明=
data_availability/ethics/funding/conflicts；子小节继承 methods）；prescreen（23 候选、**六面全部有候选**、
20 种缺陷类型、14 条非缺席 quote 全部逐字命中、id 唯一）；validate（六面均有 findings、confirmed 18、
needs_review 8、23 个候选全部有决定）；build PASS 且全部交付物存在非空；`result.json` 含 `case_id` + 4 个
契约字段（`review_report=review_report.md`、`findings=findings.json`、`evidence_map=evidence_index.json`、
`coverage=coverage.json`）；checks（all_six_facets_reported / all_quotes_verified / all_candidates_decided /
confirmed_have_evidence_and_fix 全 true，gate PASS）；报告含六面章节 + 覆盖表 + needs_review + 误报控制 +
范围限制；evidence_index 覆盖全部 findings 且 quote_verified 全 true；coverage 六面输出。
**负例**：错 quote→`E_FINDING_QUOTE`；quote 放错段落→`E_FINDING_LOCATOR`；缺 facet 覆盖→`E_COVERAGE_FACET`；
checked:false 却有 confirmed→`E_COVERAGE_CONTRADICTION`；checked:false 无理由→`E_COVERAGE_REASON`；
重复 finding→`E_FINDING_DUP`；confirmed 缺 evidence→`E_FINDING_EVIDENCE`；confirmed 缺 suggested_fix→
`E_FINDING_FIX`；候选决定非法→`E_DECISION_VALUE`；抑制无理由→`E_SUPPRESSED_REASON`；
accepted 候选无 finding→`W_ACCEPTED_NO_FINDING`。**诚实未查**：把 methods_design 标 checked:false + 明确
理由并移除该面 confirmed → 门禁仍 PASS、`facets_checked=5/6`（未查≠不存在，但必须披露）。

**示例运行**（`examples/synthetic_case/input` 的合成论文：单臂研究，摘要/结果 42 人 vs 方法 40 人、
"not significant (p = 0.02)"、[3] 无文献条目、[4] 未被引用、Smith 2020 无条目、无伦理/同意/数据可用性/
基金/利益冲突、单臂却写 demonstrate/reverses/cure/"universal strategy for all patients"、无局限性）：
预筛 23 候选（10 major / 13 minor、10 需人工复核、8 缺席类）；人工编写 26 条 findings（19 confirmed /
7 needs_review，覆盖 fact 2 / citation 5 / methods 5 / statistics 4 / argument 5 / compliance 5；
23 个候选决定 16 accepted / 6 needs_review / 1 rejected，并记录 1 条抑制理由），`FINALIZE PASS`
（0 errors / 0 warnings，六面 checked 6/6）；报告 34.7KB、`findings.csv` 16.1KB。示例输出只含文本。

**尚未验证 / 限制**：
- 未在平台固定隐藏案例上运行（只见公开接口示例与契约），未做基础 Agent 对照打分；本报告不含平台分数。
- 未在目标 Docker 镜像实跑：本地 Python 3.12.14；PDF 输入依赖 fitz/pdftotext（本机无，`probe_env` 会报），
  docx 依赖 python-docx；扫描版 PDF 无文本层无法审查（SKILL 要求如实标未查）。
- 预筛是正则规则：对非英文（中文仅部分 cue）、特殊引用格式、图表/补充材料、领域报告规范（CONSORT/STROBE
  等）覆盖有限；SKILL 明确要求人工逐条核对并补充语义 findings，`needs_review` 用于无法仅凭文本判定的项。
- 引用-论断支持、检验-设计匹配、论证断点等主观/语义判断依赖模型审查质量；未联网、无被引全文时只能标
  `needs_review`，不能给"确证 mismatch"。
- 严重度/置信度是判断而非精确标尺；报告明确其为 review-level 判断，不构成学术不端认定。
