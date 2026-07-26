---
description: claude_heref - 三阶段文献综述 Skill（检索建库 → 综述撰写 → 交付物生成）
---

# claude_heref Skill

在 `heref` Skill 基础上重构为**三阶段流水线**，修正原 heref 实操中暴露的问题：
翻译使用离线 NMT 模型出现术语误译（如 trachoma→瘤、conjunctivitis→结肠炎），
且原案例止步于"文献计量表格"，未产出可发表综述、参考文献库与汇报材料。

## 总览

| 阶段 | 目标 | 产出 |
|---|---|---|
| Phase 1 | 检索建库 | `01_raw_literature.csv`（中英双语、已验证DOI、分区/IF、无AI幻觉） |
| Phase 2 | 撰写综述 | 完整综述 Word 稿 + EndNote(.ris) 文献库 |
| Phase 3 | 交付物 | 综述 PPT 汇报 + 结构化 Word 报告 |

所有阶段均产出**可核查的中间文件**，禁止在任何阶段编造 DOI、期刊分区或摘要内容。

---

## Phase 1：检索建库（真实、可核查、双语）

### 1.1 检索
- 数据库：PubMed（必选）+ 至少1个补充库（Web of Science / Scopus / Semantic Scholar）。
- 使用 PICOS 拆解问题，生成布尔检索式（参照 `heref.md` Step 1）。
- 记录检索式、时间窗口、命中数（用于 Phase 2 的 PRISMA 流程图）。
- 工具：`scripts/01_search_pubmed.py`（PubMed E-utilities esearch+efetch，导出 PMID/DOI/标题/摘要/期刊/年份/作者）。

### 1.2 去重与真实性校验（禁止幻觉的核心步骤）
- 工具：`scripts/02_verify_doi.py`
  - 对每条记录，通过 **Crossref API**（`https://api.crossref.org/works/{doi}`）和/或 **PubMed ESummary** 核实 DOI/PMID 真实存在。
  - 校验失败的记录标记 `doi_verified=False`，**禁止**进入后续综述引用，只能进入"待核查"清单。
  - 交叉核对标题：Crossref 返回的标题与本地记录做模糊匹配（如 `difflib.SequenceMatcher > 0.85`），防止 DOI 与标题错配（这是 AI 幻觉的常见形式）。
- 按 DOI/PMID 去重。

### 1.3 期刊分区与影响因子（已内置2025最新表，无需用户另行准备）
- 内置数据：`templates/journal_metrics/FQBJCR2025.csv`（中科院分区表升级版，2025-03-20发布）+ `JCR2025.csv`（Clarivate JCR影响因子，2025版，2026-06-17发布），均来自开源项目 hitfyd/ShowJCR 的原始转录数据。
- 工具：`scripts/03_attach_journal_metrics.py`，按期刊名精确匹配（大小写/前缀"The"归一化）；无法匹配的期刊留空并标记 `metrics_source=unmatched`，**不得编造数值**。已实测：现有200篇文献样本中 168/200 精确匹配成功。
- 如需更新版本，替换 `templates/journal_metrics/` 下的两个 CSV 并保持列名一致即可。

### 1.4 双语摘要（默认免费离线引擎 + 强制术语QA，可选付费API）
> 原 heref 案例用离线 NMT（NLLB-200-distilled-600M）做翻译，完全免费但出现系统性术语误译
> （trachoma→瘤，conjunctivitis→结肠炎），本次已实测其 200 篇译文中 103 条命中已知误译。

- 默认方案（零成本，与 heref 案例一致）：`scripts/04_translate_bilingual.py --engine offline`，
  可直接复用 `heref_干眼症结膜炎案例/models/nllb-200-distilled-600M`。
  **注意**：该引擎需要 `transformers`+`torch`，当前 `heenv` 未装；可用系统已有的
  `/home/ubuntu/miniforge3/envs/torch` 解释器运行，或自行 `pip install transformers torch`。
- 可选方案（付费，术语更准，适合定稿前最终翻译）：`--engine deepl`，需 `DEEPL_API_KEY`。
- **无论哪种引擎**，翻译结果都必须过 `scripts/05_terminology_qa.py`：
  - 内置 `templates/terminology_glossary.csv`（医学高频误译词表，含 trachoma/conjunctivitis 等已知问题词）。
  - 扫描中文列，命中错误模式立即标红并输出待人工复核清单，**不自动静默通过**。已实测可用。

### 1.5 输出规范（`01_raw_literature.csv`）
必须字段：
```
序号, PMID, DOI, doi_verified, 第一作者, 年份, 期刊, 分区, 影响因子, metrics_source,
标题_英文, 标题_中文, 摘要_英文, 摘要_中文, 研究类型, 主题标签
```
- 不含正文全文（版权限制），仅摘要级信息。
- 目标 200 篇左右，可根据检索结果数量弹性调整，但**每条必须 doi_verified=True 才可进入 Phase 2 候选池**。

---

## Phase 2：撰写高质量综述（叙述性综述，非文献计量学）

### 2.1 弹性选择 50–100 篇
- 工具：`scripts/06_select_for_review.py`
- 排序依据（可调权重）：
  1. `doi_verified=True` 为硬性前提。
  2. 期刊分区/IF（越高越优先）。
  3. 研究类型权重：Meta分析/系统综述 > RCT > 队列 > 横断面 > 叙述综述。
  4. 主题相关性（关键词命中数）。
  5. 近5年优先（时效性）。
- 输出候选文献 + 排序分数，人工可调整最终 50–100 篇清单（`selected_literature.csv`）。

### 2.2 综述框架（叙述性综述标准结构，非表格堆砌）
使用 `templates/review_outline.md`：
1. **Introduction**：背景、临床问题、既往综述空白、本综述目的。
2. **Methods（简版）**：检索策略、纳排标准、最终纳入文献数（附 PRISMA 图，来自 Phase 1 记录）。
3. **正文主题分节**（按病理机制/流行病学/诊断/治疗等分主题，而非按文献编号罗列）：
   - 每节需要综合多篇文献的共识与分歧，指出证据强度和局限。
   - 段内引用采用 [Author, Year] 或数字上标，与文末文献列表一一对应。
4. **Discussion**：临床意义、未来研究方向、局限性。
5. **Conclusion**。
6. **References**（自动从 `selected_literature.csv` 按目标期刊格式生成）。

### 2.3 生成综述初稿
- 工具：`scripts/07_generate_review_draft.py`
  - 读取 `selected_literature.csv`，按主题标签聚类分组，生成 Word 初稿骨架（各节标题+每篇文献的一句话论据占位 + 该节引用列表），供后续人工/LLM扩写为连贯段落。
  - **明确标注**：本脚本产出的是"结构化初稿骨架"，最终连贯的综述正文表达仍需人工/LLM逐段撰写并核对每条引用是否支持其后的论断，避免引用与论断不匹配（幻觉的另一种形式）。

### 2.4 EndNote / 参考文献库
- 工具：`scripts/08_export_endnote.py`：将 `selected_literature.csv` 导出为 `.ris`（EndNote/Zotero/Mendeley 通用格式），字段包含 TY/AU/TI/T2/PY/VL/IS/SP/DO/AB。
- 同步生成 GB/T 7714 与 Vancouver 两种纯文本引用列表（`references_gbt7714.txt` / `references_vancouver.txt`）。

---

## Phase 3：交付物生成

### 3.1 Word 完整报告
- 工具：`scripts/09_generate_word_report.py`（需 `python-docx`，若未安装先 `pip install python-docx`）
- 内容：综述正文 + 检索策略表 + PRISMA 流程图占位 + 文献特征表 + 参考文献列表。

### 3.2 PPT 汇报
- 工具：`scripts/10_generate_ppt.py`（`python-pptx`）
- 结构：标题页 → 研究背景 → 检索方法（PRISMA 数字） → 核心发现（分主题3-5页） → 结论与展望 → 参考文献（选摘）。

### 3.3 复核清单（发表前必查）
- [ ] 所有引用 DOI 均 `doi_verified=True`
- [ ] 术语 QA 清单已人工复核（尤其 trachoma/conjunctivitis 等已知易错词）
- [ ] 每段论断均能追溯到具体引用文献，无"无来源"断言
- [ ] 期刊分区/IF 均标注来源（`metrics_source`），无编造数值
- [ ] 综述结构符合叙述性综述规范，而非单纯文献列表堆砌

---

## 与 heref.md 的差异

| 项目 | heref.md | claude_heref |
|---|---|---|
| 定位 | 系统评价/PRISMA 全流程 | 检索建库 + 可发表叙述综述 + 交付物三阶段 |
| 翻译 | 离线 NMT，未做术语校正 | 默认同样用免费离线 NMT，但强制术语 QA；可选付费 API 提升准确率 |
| DOI 真实性 | 建议核查 | 强制 Crossref/PubMed 双重校验，未过校验禁止引用 |
| 产出 | 证据表 CSV | CSV + Word综述 + RIS文献库 + PPT + Word报告 |
| 文献数量 | 不限 | 检索200篇建库 → 弹性50–100篇成文 |
