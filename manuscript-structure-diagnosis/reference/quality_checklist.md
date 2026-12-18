# 质量检查清单（对照 rubric）

评分维度：实际效果 40（任务完成度 15、正确性 15、完整性 5、可核验性 5）、使用增益 25、
创新增益 15、可靠体验 10、生态贡献 10。本 Skill 把可本地检查的部分做成 `validate.py` 硬门禁，
其余靠流程、证据与记录支撑。

## A. 实际效果 40

| 检查点 | 本 Skill 落点 | 自检证据 |
|---|---|---|
| 任务完成度：对完整稿件交付结构诊断 + 作者可直接执行的修改方案 | 六类 issue（定位到段落/句）+ 每个 issue ≥1 edit；`structural_review.md` + `diagnosis.json` + `edit_plan.json`；issue↔edit 双向链接；ordering/依赖 | 合成稿件：7 issues / 7 edits / 6 类 coverage；45/45 checks |
| 正确性：判断与稿件实际内容相符；不虚构缺陷、不遗漏真实断裂、不把风格偏好当结构错误 | 锚点必须逐字存在于所指段落/句子（V04）；evidence 逐字存在（V05）；`why_structural` 必填；confidence/author_check；`analyze_structure.py` 只给候选，Agent 复核 | 负例：编造锚点、未知段落、伪造 edit 锚点、非法类别全部被拒；`analysis.json` 候选不直接进结果 |
| 完整性：覆盖研究问题、章节结构、论证链、段落关系、重复内容、结论边界六类 | `coverage` 六键必填；`issues_found` 必须有 issue；`no_material_issue/not_applicable` 必须写 note；issue 与 coverage 双向一致（V06） | 合成案例六类各至少 1 个 issue（conclusion_boundary 2 个） |
| 可核验性：诊断与修改建议能指回原文位置，判断过程可独立复核 | 每 issue 的 `location`（section/paragraph/sentence/locator/anchor）+ evidence 引文 + `evidence_map.json` + `preserved_facts.json`（数字/锚点）+ `structural_review.md` 中逐条 From→To/Instruction；`analysis.json` 保留候选与信号以便复核 | 44 个 checks（含 V04/V05/V09/V14），review 含六维表、问题列表、执行顺序表 |

## B. 使用增益 25

- **质量增益**：不泛泛而谈；每条判断有原文锚点、结构后果、置信度与作者确认项；编辑动作写到
  「移动哪节到哪/哪句改成什么/删哪句重复/加什么过渡/补什么限制」；六维覆盖避免「只挑错不改稿」。
  相对基础 Agent 常犯的：套写作原则、无定位、整篇重写、只做语言润色、把风格偏好当结构错。
- **效率增益**：`discover → extract → analyze → validate → assemble` 一条链；段落/句子 ID +
  定位 + 候信号让 Agent 少做机械抽取、把时间花在阅读判断；`validate` 前移拦截伪造锚点/
  泛泛建议/新增数字，减少来回返工；`ordering`/`depends_on` 让作者可按顺序执行。
- **增益可验证性**：同稿同版本的候选（`analysis.json`）、诊断（`diagnosis.json`）、锚点
  （`preserved_facts.json`）、检查（`compliance_checks.json`）全部落盘；基础 Agent 与本 Skill
  可用同一 `validate.py` 口径对照。本地无隐藏案例分数，**不编造平台分数**。

## C. 创新增益 15

- **新增能力**：段落/句子级结构模型；六类结构问题分类；claim—evidence 邻域检测（±1 句，
  引用/数字/统计/图表/测量句）；设计—措辞匹配（观察性 vs 因果词）；跨节重复/重复短语/重复
  段落检测；章节顺序/篇幅/空章节检测；结论边界（绝对化/新数字/缺失局限/摘要-结果不一致）；
  「锚点逐字存在 + 编辑可执行 + 不新增事实」硬门禁。
- **方法改进**：候选检测器（可解释信号）→ 人工判断（拒绝误报、合并、补漏）→ 六维覆盖 →
  定点编辑动作（before/after 局部、target 位置、依赖顺序）→ 硬门禁 → 可复核报告与映射。
- **边界与价值**：不是语言润色工具（风格偏好不列为结构 issue）、不是外部事实核查（不联网）、
  不是整篇改写器；相对语言类工具多了论证链/结论边界/章节功能的可定位诊断；相对「LLM 直接给
  写作建议」多了逐字锚点、executable edits、覆盖表与可复算校验。

## D. 可靠体验 10

- 触发与易用：frontmatter 中英文触发词；Step 0–6 命令可直接复制；输入自动发现；`--work/--out`
  可改；错误/修法明确。
- 稳定性：只依赖 Python 3 标准库（可选 docx/PyMuPDF）；稿件不被修改；重复运行确定；
  失败时保留已有 diagnosis/edit plan 并可重跑 `assemble.py`。
- 异常处理：无章节标题、PDF 扫描/抽不出字、主稿件选错、候选误报、某类无问题、材料混入、
  设计类型难判、未知契约字段、预算不足均有处置表；`exceptions.json` 如实记录。

## E. 生态贡献 10

- 文档：`SKILL.md` + `input_contract.md` + `diagnosis_edit_schema.md` + `category_playbook.md`
  + 本清单 + `troubleshooting.md`。
- 可复用：脚本可独立运行；`selfcheck.py` 合成稿件并回归 45 项（含 11 个负例）；六类 playbook
  可被其他写作/审稿流程复用；`examples/` 提供合成输入与示例输出（文本）。
- 分享：公开 GitHub 仓库（`GITHUB_URL.txt`）目录内即本作品；无二进制、无个人路径依赖。

## 逐项检查表（交付前打勾）

- [ ] 已通读 `manuscript.txt`，不是只看 `analysis.json` 的候选。
- [ ] 每个 issue 有 category（六类之一）、severity、confidence、title、observation、why_structural、author_check。
- [ ] 每个 issue 的 anchor 是从其所指**句子/段落**逐字复制的（≥12 字符）；evidence 引文存在。
- [ ] 每个 issue 至少一个 edit；issue.recommended_action_ids 与 edit.issue_ids 双向一致。
- [ ] 每个 edit 的 source.anchor/before 逐字存在；move/merge/split/add_transition/insert 有 target.location。
- [ ] 每条 instruction 是具体动作 + 位置（≥25 字符），不是「提升清晰度/逻辑」。
- [ ] 没有整篇重写；after 是局部文本（≤120 词）且不含稿件外数字或新引用编号。
- [ ] coverage 六键齐全；没问题/不适用写了 note；没有为了凑覆盖编造 issue。
- [ ] 拒绝的候选/风格偏好没有混进 issues（可在 no_issue_notes 说明）。
- [ ] ordering 覆盖全部 edit；depends_on 依赖在前。
- [ ] `validate.py` fail=0（`V06b_issue_count` warning 若 <3 条，确认没有漏判）。
- [ ] `structural_review.md` 含总判断、六维覆盖表、逐条问题、执行顺序表、范围与未改动声明。
- [ ] `result.json` 含 `output_contract` 全部键 + case_id；`change_log.manuscript_modified=false`。
- [ ] 输出目录文件齐全：review/diagnosis/edit_plan/evidence_map/preserved_facts/change_log/
      version_boundary/compliance_checks/exceptions/result。
- [ ] Skill 包内无二进制（.md/.py/.json/.txt/.csv/.yaml/.yml/.svg）。
