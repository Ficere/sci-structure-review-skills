# findings.json / coverage.json — 字段、定位与门禁

## 顶层 `findings.json`

```json
{
  "review_scope": "six-facet quality review of the supplied full manuscript text",
  "candidate_decisions": {"PC01": "accepted", "PC02": "needs_review", "PC10": "rejected"},
  "suppressed": [{"candidate_id": "PC10", "facet": "statistics_reporting", "reason": "为什么否定"}],
  "findings": [ ... ]
}
```

- `candidate_decisions`：**每一个** `prescreen.json` 候选都要有决定：`accepted` / `refined` / `rejected` /
  `needs_review`（缺了会 `W_CANDIDATE_UNDECIDED`；非法值 `E_DECISION_VALUE`）。
- `suppressed`：被否定的项及理由（`E_SUPPRESSED_REASON` 强制写理由；误报控制可审计）。
- `findings`：结构化问题列表（见下）。`schema_version`/`review_scope` 为建议字段。

## Finding 字段

| 字段 | 必填 | 说明 |
|---|---|---|
| `id` | ✓ | `F01`… 唯一 |
| `facet` | ✓ | `fact_consistency` / `citation_support` / `methods_design` / `statistics_reporting` / `argument_chain` / `academic_compliance` |
| `check_item` | 建议 | 具体检查项：`internal_consistency`、`citation_reference_match`、`control_setting`、`significance_reporting`、`causal_language`、`ethics_statement`… |
| `type` | ✓ | 机器可读类型（见 `facets_and_checks.md`）：`numeric_inconsistency`、`citation_missing_reference`、`significance_mismatch`、`causal_overclaim`、`missing_ethics_statement`… |
| `severity` | ✓ | `critical` / `major` / `minor` / `info`（只需按期影响判断，见 `severity_and_false_positives.md`） |
| `status` | ✓ | `confirmed`（证据足够）/ `needs_review`（需外部来源或人工确认）/ `not_an_issue`（查过，不构成问题） |
| `title` | ✓ | 一句话问题（≥8 字符），读者只读这一行也能懂 |
| `quote` | 条件 | 论文中**逐字**片段；缺席类问题（`absent:true`）留空 |
| `absent` | 条件 | 缺席类 finding 设 `true`（无原文可引） |
| `locator` | ✓ | 普通：`{paragraph_id, section, line_start, line_end, sentence_id?}`；缺席：`{section, note}` |
| `rationale` | ✓（confirmed/needs_review） | 为什么是问题（≥20 字符）：对照哪句/哪个标准/什么后果 |
| `evidence` | ✓（confirmed） | 检查了什么、依据（其他原句、规则、对照位置）；不能只写"看起来不对" |
| `suggested_fix` | ✓（confirmed） | 具体可执行的修改建议（≥8 字符） |
| `confidence` | 建议 | `high` / `medium` / `low` |
| `needs_human_review` | 建议 | `true` 表示需作者/编辑确认（通常与 `needs_review` 同义；`status:needs_review` 会自动视为 true） |
| `source_candidate` | 建议 | 来自哪个预筛候选 `PCxx`；accepted/refined 候选的 finding 应带上它 |

## locator 规则（门禁会验证）

1. `quote` 必须在论文全文（空白归一化）里找到；否则 `E_FINDING_QUOTE`。
2. 若给了 `paragraph_id`：该段必须存在，且 `quote` 必须在该段文本内；`line_start` 必须落在该段的
   `line_start..line_end` 之间；否则 `E_FINDING_LOCATOR`。`section` 与段实际章节不一致只告警
   `W_LOCATOR_SECTION`。
3. 未给 `paragraph_id` 但给了 `line_start`：该行必须落在"包含 quote 的段落"之一的行范围内。
4. `sentence_id`：必须存在；其句子文本应与 quote 相互包含（不一致只 `W_LOCATOR_SENTENCE`）。
5. `absent:true`：`quote` 应为空；`locator` 必须有 `section` 或 `note`，写清**缺什么、建议加在哪**。
6. 引用/对照其他位置时，把那段原文写进 `evidence` 或 `rationale`（例如"Methods P003-S1 写 40"）。

**如何拿到 locator**：从 `prescreen.json` 的候选直接复制；或看 `manuscript_outline.md`（每段有 `P00x`、
行号、每个句子 `P00x-Sy`），复制原句即可。不要手写行号——行号来自 `manuscript_index.json`。

## 状态与证据

| status | 含义 | 必须 |
|---|---|---|
| `confirmed` | 仅凭给定文本即可确认的问题（缺席声明、数字矛盾、p 与措辞矛盾、引用无文献、明显因果过度声明…） | quote/locator、rationale、evidence、suggested_fix |
| `needs_review` | 需要被引论文原文、原始数据、图、作者确认或期刊政策才能判定 | rationale（写清"缺什么/怎么核实"）、suggested_fix 建议给 |
| `not_an_issue` | 检查过、不构成问题（用于记录"已查未见异常"） | rationale（写"为何判定不是问题"） |

**不要**把需要外部来源的判断写成 `confirmed`（例如"引用 [2] 不支持该论断"——没有 [2] 的全文时只能
`needs_review`）。**不要**把 `not_an_issue` 用来藏问题：它不计入问题数，但会列出在"已查未见异常"里。

## coverage.json

```json
{"facets": {
  "fact_consistency": {"checked": true, "scope": "查了什么", "notes": "边界/限制"},
  "citation_support": {"checked": true, "scope": "…"},
  "methods_design": {"checked": true, "scope": "…"},
  "statistics_reporting": {"checked": true, "scope": "…"},
  "argument_chain": {"checked": true, "scope": "…"},
  "academic_compliance": {"checked": true, "scope": "…"}
 },
 "not_checked_items": ["未查的事及原因"]}
```

- 六个 facet 必须全部出现（`E_COVERAGE_FACET`），`checked` 必须是布尔（`E_COVERAGE_CHECKED`）。
- `checked:false` 必须有 `not_checked_reason`（或 `reason`）（`E_COVERAGE_REASON`），并且该 facet 不能有
  `confirmed` finding（`E_COVERAGE_CONTRADICTION`）。
- `checked:true` 但没写 `scope`/`notes` 只告警 `W_COVERAGE_SCOPE`（建议写）。
- `not_checked_items` 列出跨 facet 的未查事项（如"目标期刊格式指南未提供""被引全文未提供"）。

## 门禁错误码速查

| 码 | 含义 |
|---|---|
| `E_FINDING_QUOTE` | quote 不是论文逐字片段 / 缺席问题没标 absent |
| `E_FINDING_LOCATOR` | 段落/行号/句子对不上，或缺席问题没给 section/note |
| `E_FINDING_DUP` | 同 facet+type+quote 重复 |
| `E_FINDING_DUP_ID` | finding id 重复 |
| `E_FINDING_FACET` / `_SEVERITY` / `_STATUS` / `_CONFIDENCE` | 枚举值非法 |
| `E_FINDING_TITLE` / `_RATIONALE` / `_FIX` / `_EVIDENCE` | 说明/理由/修法/依据缺失或过短 |
| `E_FINDING_CANDIDATE` | `source_candidate` 不在预筛候选里 |
| `E_COVERAGE_INPUT` / `_FACET` / `_CHECKED` / `_REASON` / `_CONTRADICTION` | 覆盖文件问题 |
| `E_DECISION_SCHEMA` / `E_DECISION_VALUE` | 候选决定格式/值非法 |
| `E_SUPPRESSED_REASON` | 被否定的候选没写理由 |
| `W_CANDIDATE_UNDECIDED` | 有预筛候选未决定 |
| `W_ACCEPTED_NO_FINDING` | accepted/refined 候选没有对应 finding |
| `W_REJECTED_BUT_CONFIRMED` / `W_SUPPRESSED_BUT_CONFIRMED` | 否决的候选又出现在 confirmed（同 facet+type+quote） |
| `W_LOCATOR_SECTION` / `W_LOCATOR_SENTENCE` | section/句子与段落不一致（告警） |
