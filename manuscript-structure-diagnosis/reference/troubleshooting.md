# 校验/异常码与修复

## 脚本返回码

| 脚本 | 返回码 | 说明 |
|---|---|---|
| `probe_env.py` | 0 | 总是成功；看 `env_report.json` |
| `discover.py` | 0 / 2 | 2 = 没找到文本形式的稿件 |
| `extract_manuscript.py` | 0 / 2 | 2 = 未先跑 discover 或稿件抽不出块 |
| `analyze_structure.py` | 0 / 2 | 2 = 没有 `manuscript.json`；候选为 0 不报错（看 warnings） |
| `validate.py` | 0 / 2 | 2 = 有 fail；stdout 列出 `Vxx` 与细节 |
| `assemble.py` | 0 / 2 | 2 = `status=failed`（仍会写产物便于检查） |
| `selfcheck.py` | 0 / 2 | 2 = 合成案例或负例断言失败 |

## `validate.py` 检查项

| id | 失败原因 | 修复 |
|---|---|---|
| V00_inputs | 缺 `manuscript.json` | 先跑 `discover.py`、`extract_manuscript.py` |
| V01_diagnosis | 无 `work/diagnosis.json` 或无 `issues` | 按 `reference/diagnosis_edit_schema.md` 写 |
| V02_case_id | diagnosis.case_id 与输入不一致 | 改成 `case_context.json` 的 `case_id` |
| V03_issue_schema | 重复 id/非法类别/严重度/缺 title/observation/why_structural/author_check/confidence/actions；observation <20 字符；anchor <12 字符 | 补齐字段；类别只用六类；severity 只用 high/medium/low |
| V04_anchors | anchor 不在所指段落/句子；paragraph/sentence id 不存在；anchor 只在段内而非指定句 | 从 `manuscript.txt` 或 `manuscript.json` 复制原文；sentence 级 issue 用该句原文作 anchor（不要跨句） |
| V05_evidence | evidence 为空/不是对象/quote <10 字符或不在稿件/材料中/无定位 | 用稿件/材料逐字引文；给 `sentence`/`paragraph`/`locator` |
| V06_coverage | 缺六类中某类；状态非法；`issues_found` 无 id；`no_material_issue`/`not_applicable` 无 note；issue 与 coverage 列表不一致 | 补齐六键；每个 issue 放进其类别的 `issue_ids`；无问题的写 note |
| V06b_issue_count（warn） | issues <3 | 确认是否漏判；确实只有 1–2 个问题也可接受，但通常在完整稿件上有更多 |
| V07_edit_plan | 无 `edit_plan.json` 或无 `edits` | 写计划 |
| V08_edit_schema | 重复 id/未知 action/缺 issue_ids/instruction/expected_effect/author_confirm/source.anchor | 用允许 action 表；补字段 |
| V09_edit_anchors | source anchor/before 不在所指位置或 manuscript；source/target id 不存在 | 从 `manuscript.json` 复制；`before` 与 anchor 对齐 |
| V10_edit_executable | instruction <25 字符或泛泛而谈（improve clarity/flow）或没有动作/定位 | 写「动词 + 位置 + 对象」；参见 playbook 的动作示例 |
| V11_edit_targets | move/merge/split/add_transition/insert/reorder/add_limitation 没给 `target.location` | 写清移到哪/并入哪/插在哪（可加 target.paragraph） |
| V12_no_new_facts | after 引入稿件外数字或新引用编号；after >120 词；整篇重写指令/action | 删掉新数字/新引用；把 after 压到局部；拆成大改；**不要**写 rewrite entire/whole |
| V13_issue_edit_links | edit.issue_ids 引用不存在的 issue | 改成真实 issue id |
| V14_links | issue.recommended_action_ids 与 edit.issue_ids 不双向一致；issue 无任何 edit | 双向补链接；每个 issue 至少一个 edit |
| V15_ordering | ordering 漏/多/重复 edit；depends_on 指向不存在或排在后面的 edit | 列全并按依赖顺序排 |
| V16_overall | overall.summary <40 字符/verdict 空/main_problem_ids 引用不存在 issue | 补总判断与摘要 |

## 异常码（`exceptions.json`）

| code | 触发 | 处置 |
|---|---|---|
| `DISCOVERY_WARNING` | 主稿件选择走兜底/材料为空等 | 检查 `case_context.json`；必要时改 `manuscript_path` 重跑 |
| `NO_ABSTRACT_SECTION` | 未识别到 Abstract 章节 | 检查是否体裁不需要；可在 coverage 说明 |
| `NO_SUPPORTING_MATERIALS` | 只有稿件 | 正常；诊断仅基于稿件文本 |
| `FEW_ISSUES` | issues <3 | 确认没有漏判（尤其论证链/结论边界） |
| `UNMAPPED_CONTRACT_FIELD` | `output_contract` 有未知键 | 在 `work/agent_meta.json` 写同名键后重跑 `assemble.py` |
| `ARTIFACT_MISSING` | 缺 diagnosis.json/edit_plan.json | 补写后重跑 `assemble.py` |
| `VALIDATION_WARN` | 其它警告 | 看 `work/validation.json` 的 detail |

## 常见现象

- **标题被当成章节**：`extract_manuscript.py` 已把首行非章节标题识别为 `title`；若你的稿件首行是
  "Short title" 却被当章节，检查是否与章节词冲突（如 "Methods"），在 coverage 说明或手动修正
  `manuscript.json`（重跑后同步）。
- **章节角色识别错**：非标准标题（如 "What we did"）会被标 `other`；读 `manuscript.json` 的
  sections，必要时在 coverage/notes 中说明角色是推断，issue 仍以段落为准。
- **Results 是合并节（Results and Discussion）**：检测器可能报缺 Discussion；按体裁在 coverage
  写 `no_material_issue`/`not_applicable` 并说明，不要硬造问题。
- **候选很多但大多误报**：正常。比如 Abstract/Results 的结果复述会触发 duplicate_sentence；
  纯结果句缺引用会触发 claim_without_nearby_evidence（若它并不是 claim）。逐条读原文再决定；
  不保留的候选可在 `diagnosis.no_issue_notes` 里简述拒绝理由。
- **anchor 只在段落而不在句子**：V04 会 fail 并提示；把 anchor 改成 `sentence` 那句原文，
  或去掉 `sentence` 只给 `paragraph`。
- **`after` 里有新数字**（如把 "0.82 vs 0.71" 写成 "0.11 提升"）：V12 fail；只保留稿件已有数字
  或删掉 after，只写 instruction。
- **想让作者做整篇重写**：不合法；拆成 3–6 个定点 edit（顺序、claim 收窄、删重复、加过渡、
  补局限）。
- **稿件是扫描 PDF**：没有文字层；`extract_manuscript.py` 会得到空/极少块并返回 2 或 warning。
  可尝试 harness 的 OCR/PDF 工具；仍无法取得文字时如实 `status=failed`/`partial` 并在
  `exceptions` 说明，**不要**凭标题猜内容。
- **主稿件选到了审稿意见**：把 `work/case_context.json` 的 `manuscript_path` 改为真实稿件
  绝对路径、`manuscript_kind` 改为对应类型，重跑 Step 1–2。
