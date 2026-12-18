# 输入契约与输出字段

## 运行时布局（以实际读取为准）

```
/input/
  case.json                 # case_id、task_instruction、output_contract（dict 或 list）、可选 language/word_limit/required_sections
  task.md                   # 通用题面（其中的示例数字不是本稿件的约束）
  <manuscript>              # 主稿件：PDF / DOCX / MD / TXT / TEX / HTML（一份）
  <materials>               # 可选：审稿意见、提纲、事实底稿、期刊规范、补充材料（docx/md/txt/pdf/csv/json）
/app/work/                  # 中间产物
/app/output/                # 最终交付
```

`discover.py` 递归扫描 `/input`（排除 `resources/`、`dataset(s)/`、`case.json`、`task.md`、
`*rubric*`、`*workorder*` 与非文本文件），选主稿件：
1. `case.json` 中出现 `manuscript_path` / `manuscript` / `draft_path` / `paper_path` /
   `input_file` / `source_file` / `file_path` / `document` 且能在输入目录匹配到文件；
2. 路径/文件名含 `manuscript`、`draft`、`paper`、`article`、`submission`、`revised`、
   `structure`、`稿件`、`论文`、`正文`（且不含 `reviewer`/`comment`/`outline`/`guideline`/
   `journal`/`template`/`rubric` 等材料提示）；
3. 以上都没有 → 最大的文本文件（并在 `warnings` 说明）。
其余文本文件作为支撑材料（`materials.json`，段落 ID `M1..`）。**主稿件是 anchors 的唯一来源；
材料可用于 evidence 引文。**

### 主稿件抽取

`extract_manuscript.py` 用标题层级（Markdown `#`、DOCX Heading 样式、编号标题、已知章节词）
识别章节，角色归一化：`abstract / introduction / related_work / methods / results / discussion /
conclusion / limitations / references / acknowledgements / appendix / other`；子章节（如
`2.1 Participants`）继承父章节的 `root_role`。首行无章节角色的短标题视为文章标题（`title`）；
若首节识别不到标题则从首个短段落推断并在 `warnings` 说明。

ID 约定：
- 章节 `S1..`；段落 `P1..`；句子 `P1.S1`；支撑材料段落 `M1..`。
- 每个段落带 `locator`（如 `§Introduction ¶2`，PDF 加 ` (p.3)`）。
- 句子带 `citations`（bracket / author-year / narrative）、`fig_refs`、`numbers`、`has_stat`、
  `is_question`；段落带 `role`/`root_role`/`word_count`。

## 输出字段（`/app/output/result.json`）

默认公开字段（`discover.py` 若未发现 `output_contract` 时使用）：

| 字段 | 值 |
|---|---|
| `case_id` | 原样保留 |
| `status` | `ok` / `partial` / `failed` |
| `deliverable` | `structural_review.md`（同时有可编辑 `diagnosis.json`、`edit_plan.json`；见 `deliverable_files`） |
| `preserved_facts` | 不新增事实声明 + 稿件数字事实列表（value/context/paragraph/locator）+ issues 锚点引文 |
| `evidence_map` | 稿件/章节表、研究问题句、贡献句、claim 候选、设计线索、`issue_map`（issue→anchor/evidence/edits） |
| `change_log` | `manuscript_modified=false`、`applied_changes=[]`、每个 edit 的提案记录、诊断条目 |
| `version_boundary` | 稿件 sha256、范围、`not_applied=true`、作者确认项、未覆盖内容、局限 |

**同义词映射**（`assemble.py`，大小写不敏感）：
- `target_artifact|primary_artifact|output` → `deliverable`
- `report|structural_review` → `structural_review.md`
- `diagnosis|findings|issues|structural_diagnosis` → issues 列表
- `edit_plan|edits|revision_plan|action_plan` → `edit_plan.json` 对象
- `claims|claim_evidence_map|source_map|fact_map|sources` → `evidence_map`
- `changes|revision_log` → `change_log`
- `version|version_record|confirmations` → `version_boundary`
- `coverage|six_dimensions` → `coverage`
- `limitations|uncertainty|unresolved` → `exceptions`（放入 result.exceptions 或映射到 version_boundary.limitations；见 `exceptions.json`）
- 其他键：先查 `work/agent_meta.json[key]`，否则 `null` + `UNMAPPED_CONTRACT_FIELD`（可在
  `agent_meta.json` 里补 `{"my_field": ...}`，重跑 `assemble.py`）。

`result.json` 始终额外包含：`deliverable_files`、`artifacts`（各文件名）、`summary`
（issues/edits 数、按类别/严重度计数、coverage 状态、checks 计数）、`pipeline_version`。

## 交付物清单

| 文件 | 是否必需 | 说明 |
|---|---|---|
| `structural_review.md` | 是 | 作者/评审可读的完整诊断 + 可执行编辑方案 |
| `diagnosis.json` | 是 | 可编辑的结构化诊断（issues/coverage/overall） |
| `edit_plan.json` | 是 | 可编辑的定点编辑计划（edits/ordering） |
| `evidence_map.json` | 是 | 证据与结构映射 |
| `preserved_facts.json` | 是 | 数字事实与锚点（不新增事实的凭据） |
| `change_log.json` | 是 | 仅提案、原稿未改 |
| `version_boundary.json` | 是 | 版本/范围/确认/局限 |
| `compliance_checks.json` / `exceptions.json` | 是 | 校验结果与降级记录 |
| `result.json` | 是 | 含全部 `output_contract` 字段 + `case_id` |

**不需要**：整篇改写稿、PDF 导出、三个隐藏案例的预置答案。若案例明确要求 `revised_manuscript`，
可在 `agent_meta.json` 映射，但本 Skill 默认只交诊断与提案（原稿不改）。
