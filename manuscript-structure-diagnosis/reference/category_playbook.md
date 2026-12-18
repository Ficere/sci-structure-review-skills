# 六类结构问题：判断要点、常见误报、编辑动作

每条 issue 的结构：**原文定位（锚点）→ 观察到的事实 → 为什么是结构问题 → 可执行动作**。
`analyze_structure.py` 的 `candidates` 是线索（`C1..`）；你必须在读完原文后判断、合并、否决。
判断标准不是「能不能找出毛病」，而是「作者能否照这条建议改，改完论证是否更成立」。

## 1. research_question_alignment（研究问题与贡献主张对齐）

**要看什么**
- 摘要/引言是否有明确问题/目的（问句或 aim/objective/hypothesis/here we…）；问题是否贯穿到
  结果与结论（关键词/概念对应），不是只在引言出现一次。
- 贡献主张（we propose/show/develop…）是否在 Results/Discussion 中兑现；承诺模型/机制/框架
  却只报关联 → 结构错位。
- 标题-摘要-问题-结论是否同一件事；摘要数字是否在 Results 出现。
- 多个研究问题并存时，是否有一个主问题；贡献是否与实验规模相称。

**常见误报**
- 引言用背景句（无问号）引出问题，没写 "we ask" 但全文问题清晰 → 不要仅因缺句式判错。
- 综述/立场文/理论文没有 IMRaD 的 Results → 用 `not_applicable` 或按体裁判断。
- 同一概念用同义词（sleep duration / sleep length）表达 → 语义对应即可，不能只靠词面缺失。

**编辑动作**：`align_claim`（把承诺收窄为实际测试的贡献）、`add_sentence`（在引言末补一句
问题/目的）、`adjust_heading`（标题与问题对齐）、`move_sentence`（把问题句前置到引言首段）。
`after` 只写问题/主张句，不写新数据。

## 2. section_structure（章节结构与叙事顺序）

**要看什么**
- 章节顺序：Abstract/Introduction/Related work/Methods/Results/Discussion/Conclusion；
  Results 在 Methods 前、Discussion 在 Results 前、Conclusion 在 Results 前 → 结构倒置。
- 缺失/重复章节（两个 Results、两个 Conclusion）；空章节（只有标题没有正文）。
- 篇幅分配：Results 过薄而 Discussion 很厚（解释超过证据）；Methods 只有一段却 600+ 词；
  Abstract 超长（>350 词，对照目标期刊限制）。
- 子章节是否服务于章节功能（2.1 设计/2.2 测量/2.3 分析）。

**常见误报**
- 短报告/Letter 可省略 Discussion；理论与方法论文可用不同顺序（如直接 Results 后接
  Discussion）→ 在 coverage note 写清体裁假设，不要硬套 IMRaD。
- 合并节（Results and Discussion）不是错，但需在文中说明；不能按标题关键词误判缺失。
- 章节编号不同（1/2/3 vs I/II/III）不影响结构。

**编辑动作**：`reorder_section`（移到指定位置，含子节）、`merge`/`split_paragraph`
（合并过碎节/拆开过密方法）、`adjust_heading`、`move_sentence`（把节末总结挪到下一节开头）。

## 3. argument_chain（论证链与论据对应）

**要看什么**
- 每条 claim 是否有证据：同一句或相邻 ±1 句出现引用、数字、统计量（p/CI/n/SD/effect size）、
  图表引用或测量句；背景断言（尤其绝对化）是否有引用。
- 设计—措辞匹配：横断面/观察性/问卷设计下出现 cause/drive/lead to/improve/due to 等因果
  措辞且无 hedge → 论证跳跃（应改为 associated with / may / 机制推测并标明）。
- 「significant」是否伴随统计量；「prove/demonstrate/confirm」是否超出设计。
- 引用完整性：正文 `[n]` 是否有参考文献条目；参考文献是否被引用；数字与样本量是否一致
  （摘要/结果/方法中的 n、p、均值）。
- 循环论证：结论前提直接重复结论（如「sleep improves memory because it enhances memory」）
  → 指出前提与结论同义，要求补充独立证据或收窄。

**常见误报**
- Results 的常规描述句没有引用（报告本研究数据，不需要引用）→ 不要把结果句当 background claim。
- 方法句不需要引用/数字；测量步骤本身是证据来源。
- 单个无统计量但有图表引用的结果句（"Fig. 2 shows..."）是合法的。
- 领域惯例的强措辞（如理论论证中的 "we prove" 配形式化证明）→ 看是否有相应证明/证据。

**编辑动作**：`qualify_claim`（收窄因果/绝对措辞）、`add_citation`（补引用——只能引稿件
参考文献中已有的条目；不得新增文献）、`add_sentence`（补一句证据/说明）、`move_evidence`
（把支撑结果句移到 claim 附近）、`rewrite_sentence`（把 claim 改为与证据强度匹配）。

## 4. paragraph_relations（段落关系与衔接）

**要看什么**
- 段落是否一段一个功能（背景/空白/问题/方法/结果/解释）；过长的段落（>220 词）常把两个
  功能揉在一起。
- 节与节交界：下一节第一句/上一节末句是否有过渡（However/Therefore/To test/下一节…）。
- 段与段之间：数据句后突然跳到新主题、缺解释/过渡；过短段落（<20 词且孤立）是否应合并。
- 段落首句是否承担 topic sentence；段末是否落到本节功能。
- 偏离章节主题且无引用/数据的段落（检查是否放错节）。

**常见误报**
- 段落以 "This" 等指代开头但有清楚先行词 → 不是缺过渡。
- 领域写作习惯（如 Results 直接报数、各段用术语开头）→ 只看是否影响论证链。
- 小节标题本身已承担过渡 → 不要强求段段有连接词。

**编辑动作**：`add_transition`、`reword_transition`、`split_paragraph`、`merge_paragraphs`、
`move_paragraph`（把偏离段移到正确章节）、`rewrite_sentence`（补 topic sentence）、
`shorten`（删去冗余衔接）。

## 5. redundancy（重复内容）

**要看什么**
- 逐字/近义重复句跨章节（Introduction 与 Discussion 完全相同；Results 与 Discussion 复述
  同一句；Abstract 与 Conclusion 整句照搬）。
- 重复段落（不同章节 >50% 相似）；跨 ≥3 节反复出现的 4 词短语（可能说明论证原地打转）。
- 重复的功能性内容（如两处重复描述样本/方法），需要合并或交叉引用。
- 注意：Abstract/Results/Conclusion 对同一结果的**必然复述**不算错，除非逐字照搬且无新功能。

**常见误报**
- 摘要复述结果、结论重述主要结果 → 结构功能需要，低严重度或不报。
- 方法节在两个子节重复同一测量描述（如果语境完整、指代清楚，低严重度）。
- 术语重复（不是句子/段落重复）→ 不是 redundancy。

**编辑动作**：`remove_redundant`（删第二处或替换为交叉引用）、`merge_paragraphs`、
`shorten`、`move_sentence`（把重复句的独特信息并入第一次出现处）。

## 6. conclusion_boundary（结论边界与表述尺度）

**要看什么**
- 结论/讨论是否超出数据与设计：观察性数据下 cause/drive/prove/restore；单站点/小样本下
  "all populations"/"universally"；横断面/自报测量下机制断言。
- 是否遗漏必须的限制（样本量、单中心、未测量变量、长期 retention、外推性）；没有
  Limitations 节时，Discussion/Conclusion 是否至少有一句局限。
- 结论是否引入 Results/Abstract 没有的新数字/新证据。
- 摘要数字是否在 Results 里；结论是否回答引言的问题；是否把相关性/提示性证据写成因果。
- 「prove/confirm/demonstrate」是否与设计匹配；hedge（may/might/suggest/in this sample）
  是否与证据强度相称。

**常见误报**
- 随机对照试验/机制实验中的因果措辞是合理的（看 Methods 是否 randomi[sz]ed/intervention）。
- 单次研究报告中的 general claim 若明确限定 "in this sample" → 不是问题。
- 结论重述结果（无新数字）→ 正常总结。
- 领域写作中 "novel/first" 等声称若配有证据 → 不必因措辞判错，但无证据时属 research/claim 问题。

**编辑动作**：`qualify_claim`（加 hedge/限定样本）、`add_limitation`（加一句限制，不是整段）、
`add_scope_statement`、`shorten`/`delete`（删结论中无出处的新数字/新结果）、
`align_claim`（结论措辞与 Results 对齐）、`move_sentence`（把 Results 中的必要证据前置）。

## 严重度参考

| severity | 典型 |
|---|---|
| high | 章节顺序倒置；观察性设计下的因果结论；结论绝对化/普遍化且无局限；关键贡献未兑现；主要 claim 无任何证据 |
| medium | 贡献承诺部分不匹配；跨节逐字重复；结论出现新数字；摘要数字不在结果；引用号悬空；结论与结果脱节；缺局限说明 |
| low | 章节/段落缺过渡；过长/过短段落；重复短语；标题-摘要词面重合低；单一「significant」无统计量 |

## 作者确认项（每条都要写）

- 这个判断依赖的稿件事实是什么（设计类型、样本、是否测了某变量、目标期刊惯例）。
- 作者接受/部分接受/驳回时各应做什么（如「若 30% 是真实结果，应在 Results 报告分母；否则删除」）。
- 不确定时降低 `confidence`，并在 `author_check` 写明需要核实的问题。
