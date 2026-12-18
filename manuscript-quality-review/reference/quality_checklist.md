# 质量自检清单（对应评分维度）

## 实际效果（40）
- [ ] 按约定口径完成一次完整审查：结构化、可交办的 finding 清单（不是整篇评语或内容复述）。
- [ ] 每条 finding 在原文真实存在、quote 逐字准确、locator（段落/章节/行/句）对得上。
- [ ] 六类检查项（事实核验/引用支持/方法设计/统计报告/论证链/学术规范）都有结论与覆盖声明。
- [ ] 区分 confirmed / needs_review / not_an_issue；区隔事实错误、证据不足、规范问题、建议。
- [ ] 每条有 severity、rationale、evidence、suggested_fix；误报可控（候选决定 + 抑制理由）。
- [ ] 规则查不到的语义问题（引用-论断、检验匹配、论证断点）有人工补充；不确定的标 needs_review。
- [ ] 稿件版本（sha256）、检查项、原文定位、判断依据足以让他人回到原文逐条复核。

## 使用增益（25）
- [ ] 同稿件/同检查项/同预算下可重复运行（确定性：prescreen/build 输出一致）。
- [ ] 减少通读整理、逐条删误报、改写条目的成本：outline + 候选 + 决定日志 + 报告自动生成。
- [ ] 输出可直接交办：findings.csv 可分发、evidence_index 可逐条核对。
- [ ] 有公平对照意识：记录检查了什么/没查什么（coverage），不把"没查"当"没问题"。

## 创新增益（15）
- [ ] 规则化预筛 + 人工语义审查的分层：机械缺陷自动定位，主观判断标 needs_review。
- [ ] quote 级 locator 校验（逐字 + 段落/行/句一致）与缺席类 finding 的显式表达。
- [ ] 候选决定/抑制日志使误报控制可审计。
- [ ] 六面覆盖声明 + 未查原因 + 报告范围限制，而不是"看起来完整"。
- [ ] 多类型（fact/citation/methods/stats/argument/compliance）统一 schema。

## 可靠体验（10）
- [ ] probe_env 先跑；docx/pdf 解析失败有说明。
- [ ] 异常：非英文稿件、截断文本、缺文献表、缺章节、超长稿、只要求部分 facet、要求重算/联网/找固定数量错误——都有处置与如实标注。
- [ ] 报错明确可修（quote/locator/coverage/decision/suppression 逐条错误码）。
- [ ] 纯文本、小、无网络；≤50 文件/≤2MB；脚本仅标准库。

## 生态贡献（10）
- [ ] SKILL.md 写清触发、不变量、Step 0–6 命令、schema、异常处理、边界。
- [ ] reference/ 给 schema、六面规则与局限、严重度/误报控制、质量清单；templates/ 可直接改。
- [ ] examples/ 合成输入 + 合成输出（含 prescreen 候选、authored findings、报告）；selfcheck 29 项可复跑。
- [ ] GitHub 公开链接（`GITHUB_URL.txt`）未登录可打开。
