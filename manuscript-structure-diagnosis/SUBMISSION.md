# 提交说明 — 论文结构与逻辑诊断（manuscript-structure-diagnosis）

GitHub：https://github.com/Ficere/sci-structure-review-skills/tree/main/manuscript-structure-diagnosis

## 好任务：为什么值得做

论文的结构问题（研究问题与贡献不对齐、章节顺序颠倒、论证链断裂、段落缺过渡、跨节重复、
结论超出数据）是作者和审稿人**反复遇到却很少被精确处理**的问题：现有 AI 写作工具典型输出是
「提升逻辑、精简语言、加强论证」这类放之四海皆准的建议，既不能定位到哪一段哪一句，也不是
作者能直接执行的修改动作；另一些工具直接给一篇改写稿，作者无从对照、无法判断改了什么、
为什么改；还有的会把语言偏好当成结构错误，或凭空指出不存在的缺陷。

这道题要求在一个**完整稿件**上做结构诊断并交付可执行方案，重点是四问：
**诊得准**（定位到章节/段落/句子并说明是哪一类结构问题）、**改得动**（移动到哪/与哪段合并/
从哪拆/哪句收窄，而不是整篇重写）、**链得通**（问题—方法—结果—结论闭环，论断有论据）、
**说得清**（每条判断能指回原文位置与依据，作者能判断采纳/部分采纳/驳回）。
它把「评审意见」变成「可定位、可执行、可核对、可驳回」的改稿工具。

## 好作品：Skill 怎么用

**输入**：`/input/case.json`（`case_id` + `output_contract`）、`task.md`、主稿件
（PDF/DOCX/MD/TXT）、可选支撑材料（审稿意见/提纲/事实底稿/期刊规范）。
**输出**（`/app/output`）：`structural_review.md`（作者可读的完整诊断 + 执行顺序）、
`diagnosis.json`、`edit_plan.json`（可编辑结构化产物）、`evidence_map.json`、
`preserved_facts.json`、`change_log.json`、`version_boundary.json`、`compliance_checks.json`、
`exceptions.json`、`result.json`（含全部 `output_contract` 字段 + `case_id`）。

**关键流程**

```bash
SKILL=/skills/weekly-skill; W=/app/work; O=/app/output; IN=/input
python3 "$SKILL/scripts/probe_env.py" --work "$W"
python3 "$SKILL/scripts/discover.py" --input "$IN" --work "$W"           # case_id/契约/主稿件/材料
python3 "$SKILL/scripts/extract_manuscript.py" --input "$IN" --work "$W" # 章节 S1../段落 P1../句子 P1.S1 + 引用/数字/统计线索
python3 "$SKILL/scripts/analyze_structure.py" --work "$W"               # 六类确定性候选 C1.. + 指标/映射
# 通读 work/manuscript.txt → 判断候选（拒绝误报、合并、补漏）→ 写 diagnosis.json + edit_plan.json
python3 "$SKILL/scripts/validate.py" --work "$W"                        # V01–V16 硬门禁
python3 "$SKILL/scripts/assemble.py" --work "$W" --out "$O"             # 组装 review/maps/记录/result
```

**核心设计**

1. **位置先于结论**：`extract_manuscript.py` 产出章节 `S1..`、段落 `P1..`、句子 `P1.S1`、
   `locator`（如 `§Introduction ¶2`）、引用/数字/统计/图表线索与 `corpus.txt`；所有 issue 必须
   落到段落/句子并提供逐字锚点。
2. **候选检测器（可解释信号）而非黑箱结论**：`analyze_structure.py` 覆盖六类共 20+ 个信号：
   章节顺序倒置/缺失/重复/失衡/空节；无问题句/贡献未兑现/标题-摘要不对齐；claim 邻域无
   引用/数字/统计/图表/测量句、观察性设计下的因果措辞、「显著」无统计量、引用号悬空；跨节
   逐字/近义重复句、重复段落、跨 3+ 节重复短语；章节/段落缺过渡、结果后跳转、超长/过短段落、
   偏离段落；绝对化/证明式措辞、过度外推、观察性设计得出因果结论、结论新数字、摘要数字不在
   结果、结论与结果脱节、缺局限说明。每个候选带 `needs_judgment=true`。
3. **Agent 做判断，门禁守底线**：Agent 读完原文后写入 `diagnosis.json`：
   - `issues`：id、六类 category、severity、title、location（section/paragraph/sentence/
     locator/anchor）、observation、evidence（逐字引文+定位）、why_structural、confidence、
     author_check、recommended_action_ids；
   - `coverage`：六类全覆盖，`issues_found`（列 issue id）/`no_material_issue`（写清检查了什么）
     /`not_applicable`；`overall`（verdict/summary/strengths/main_problem_ids）；
   - `edit_plan.json`：每个 issue 对应可执行 edit——`action`（move/merge/split/delete/shorten/
     qualify_claim/add_transition/reorder_section/add_limitation/align_claim/remove_redundant…）、
     `source`（location/paragraph/sentence/anchor）、`target.location`（移动/合并/插入必填）、
     `instruction`（≥25 字符的具体动作）、可选 `before`/`after`（局部文本）、`expected_effect`、
     `author_confirm`、`depends_on`、`ordering`。
4. **硬门禁防编造/防不可执行/防越界**（`validate.py`）：
   - V04/V05/V09：issue 锚点必须逐字存在于所指段落/句子；evidence 引文存在；edit 的
     source anchor/before 存在；不存在的段落/句子 ID 直接拒绝。
   - V10/V11：instruction 不能是「improve clarity and flow」；move/merge/split/insert 必须有
     target.location。
   - V12：`after` 不得引入稿件外数字/参考文献编号，≤120 词；禁止整篇重写（action/instruction）。
   - V06/V14/V15：六维覆盖与 issue 列表双向一致；issue↔edit 双向链接；ordering 覆盖全部 edit
     且依赖在前。
   - V03/V08/V16：字段、类别、严重度、confidence、author_check 完整性。
5. **不重写、不新增事实、留版本边界**：`change_log.manuscript_modified=false`、
   `applied_changes=[]`；`preserved_facts.json` 列出稿件数字事实与所有 issue 锚点；
   `version_boundary.json` 写 sha256、范围、作者确认项、未覆盖内容与局限；原稿 untouched，
   作者逐条接受/部分接受/驳回。
6. **异常如实记录**：无章节标题/扫描 PDF/主稿件选错/候选误报/某类无问题/设计难判/未知契约
   字段都有处置；`exceptions.json` 与 `status` 诚实（ok/partial/failed）。
7. **保底路径**：预算 64 请求/900 秒；先交 3–5 个最确定的高影响 issue + 完整六维 coverage +
   report，再补低优先级项；避免空产物。

**适用条件/边界**：完整或接近完整的学术稿件；不做全文润色/翻译、不联网查证外部事实、不新增
文献/实验/数字、不整篇改写、不做排版；不要求 PDF 输出（JSON/Markdown 即可）。详见 `SKILL.md`
与 `reference/`。

## 好效果：本地验证与对照证据

**验证方式**：`python3 outputs/scripts/selfcheck.py --work work` 合成一篇 317 词、29 句的稿件
（Discussion 在 Results 前、贡献承诺未兑现、横断面设计下的因果结论、Introduction/Discussion
逐字重复、Results 缺过渡、结论绝对化+无局限+新数字），真实运行
`discover → extract → analyze → validate → assemble`，并做 11 个负例。最终输出：

```
RESULT: PASS (45/45 checks)
```

**合成案例结果**
- `extract_manuscript.py`：识别 7 个章节（Abstract/Introduction/Methods/Discussion/Results/
  Conclusion/References 角色正确）、12 段落、29 句、标题；设计线索 `observational`。
- `analyze_structure.py`：六类候选全部触发（section_structure 7、argument_chain 5、
  paragraph_relations 3、redundancy 6、conclusion_boundary 13、research_question_alignment≥1），
  含 `order_discussion_before_results`、`contribution_not_echoed`、
  `causal_claim_in_observational_design`、`duplicate_sentence`、`abrupt_section_transition`、
  `universal_or_proof_language`、`new_number_in_conclusion`、`no_limitations_discussion`。
- 诊断：7 issues（高 3 / 中 3 / 低 1），六类 `issues_found` 全覆盖；7 edits（reorder_section、
  align_claim、qualify_claim ×2、remove_redundant、add_transition、shorten），每个 issue↔edit
  双向一致；`ordering` 7 步。
- `validate.py`：17 项检查全 pass（0 fail / 0 warn），包含 V04 锚点、V05 evidence、V06 六维、
  V09/V10/V11/V12/V14/V15。
- `assemble.py`：`structural_review.md`（含总判断、六维覆盖表、逐条问题 From→To/Instruction、
  执行顺序表、范围与未改动声明）、`diagnosis.json`、`edit_plan.json`、`evidence_map.json`、
  `preserved_facts.json`、`change_log.json`、`version_boundary.json`、`result.json`（10 个契约
  字段 + 额外 diagnosis/edit_plan/coverage/summary）；`status=ok`。

**11 个负例全部被拒**：编造 issue 锚点（V04）、未知段落 ID（V04）、缺 redundancy 覆盖（V06）、
非法 category（V03）、泛泛建议 "improve clarity and flow"（V10）、after 引入稿件外数字 0.99
（V12）、edit 指向不存在的 issue（V13）、伪造 edit source anchor（V09）、move 缺少 target
（V11）、整篇重写指令（V12）、after 超 120 词（V12）。

**与基础 Agent 的对照（设计口径，非平台分数）**
- 基础 Agent 的典型输出是原则性建议或整篇重写：无法通过本 Skill 的 V04（逐字锚点）、V09/V10
  （可执行 edit + 真实 source anchor）、V12（不新增事实、不整篇重写）、V06（六维覆盖）等门禁；
  本 Skill 把这些质量要求变成可复算的检查，并在 `structural_review.md` 中呈现可复核的判断链。
- 每类问题都有「观察 → 为什么是结构问题 → 证据 → 定点动作 → 预期效果 → 作者确认」，
  作者可从 `edit_plan.json` 逐条采纳/驳回；`version_boundary.json` 明确原稿未被改。
- 本地**没有**平台隐藏案例分数，也未编造对照分数；45/45 是合成稿件上的流水线与门禁自检。
  真实效果/增益由平台在 3 个固定案例 × 3 次重复上评定；本包交付可复跑流程、可复算校验与
  完整证据记录。

**本地可复现**
```bash
cd batch/harbor_sweep/challenge-8021aacb
python3 outputs/scripts/selfcheck.py --work work
```

**已知限制**
- 隐藏案例不可见；`case.json` 字段/契约键可能不同（`discover.py` 记 warnings；`assemble.py`
  对未知键填 null + `UNMAPPED_CONTRACT_FIELD`，可在 `work/agent_meta.json` 补）。
- 确定性检测器是启发式：会漏掉领域特定的修辞/结构问题，也会产生误报（如摘要复述结果被标
  重复、纯结果句被标缺引用）。Skill 明确要求 Agent 读完原文后取舍；自检只验证「候选都能
  触发 + 门禁正确」，不等于检测器能替代阅读。
- 无外部事实核查/文献检索能力；不判定科学结论真假，只诊断结构/论证链/结论边界与材料内
  一致性。
- 中文/英文均支持（CJK 句切分与 bigram 相似度有回退），但章节/引用识别在格式混乱稿件上
  可能不准，需人工确认；扫描 PDF 无 OCR。
- 不生成改写稿或 PDF（题面允许 JSON/Markdown）；若案例要求 `revised_manuscript`，需另行
  在 `agent_meta.json` 映射并有意识地避免编造，不在本 Skill 默认范围内。
