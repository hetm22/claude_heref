# claude_heref

三阶段文献综述 Skill：检索建库 → 综述撰写 → 交付物生成。
完整规范见 `workflow.md`（同步注册为 `.windsurf/workflows/claude_heref.md`，可通过 `/claude_heref` 调用）。

## 目录结构
```
claude_heref/
├── workflow.md                     # Skill 完整定义（3阶段流程+复核清单）
├── scripts/
│   ├── 01_search_pubmed.py         # Phase1.1 PubMed 检索
│   ├── 02_verify_doi.py            # Phase1.2 Crossref/PubMed 双重校验，防幻觉
│   ├── 03_attach_journal_metrics.py# Phase1.3 期刊分区/IF（按本地权威表匹配，禁止编造）
│   ├── 04_translate_bilingual.py   # Phase1.4 外置翻译API（默认DeepL，需API Key）
│   ├── 05_terminology_qa.py        # Phase1.4 术语误译扫描（已验证可用）
│   ├── 06_select_for_review.py     # Phase2.1 弹性选择50-100篇（已验证可用）
│   ├── 07_generate_review_draft.py # Phase2.3 综述初稿骨架Word（需 python-docx）
│   ├── 08_export_endnote.py        # Phase2.4 RIS/GB7714/Vancouver导出（已验证可用）
│   ├── 09_generate_word_report.py  # Phase3.1 完整Word报告（需 python-docx）
│   └── 10_generate_ppt.py          # Phase3.2 PPT汇报（已验证可用）
└── templates/
    ├── terminology_glossary.csv    # 医学高频误译词表
    └── review_outline.md           # 叙述性综述结构模板
```

## 环境依赖
- `heenv`（`/home/hetm/.conda/envs/heenv`）已具备：`requests`、`python-pptx`、`python-docx`、`pandas`。可直接运行脚本 01/02/03/05/06/07/08/09/10。
- **`04_translate_bilingual.py --engine offline`（默认，免费）需要 `transformers` + `torch`，heenv 当前未安装**。
  系统上已有一个装好这两个库的环境：`/home/ubuntu/miniforge3/envs/torch`（transformers 5.4.0, torch 2.11.0+cu130），
  可直接用该环境的解释器运行离线翻译：
  ```bash
  /home/ubuntu/miniforge3/envs/torch/bin/python 04_translate_bilingual.py --in ... --out ...
  ```
  或在 `heenv` 中 `pip install transformers torch`（体积较大，需你确认后再装）。
- `--engine deepl`（付费，术语更准）需要环境变量 `DEEPL_API_KEY`。

## 期刊分区 / 影响因子数据（已内置，2025年最新版）
已从开源项目 [hitfyd/ShowJCR](https://github.com/hitfyd/ShowJCR) 下载至 `templates/journal_metrics/`：
- `FQBJCR2025.csv`：中科院文献情报中心期刊分区表升级版（**2025年3月20日发布**，数据源 advanced.fenqubiao.com）
- `JCR2025.csv`：Clarivate JCR 影响因子与分区（**2025版，2026年6月17日发布**）

`03_attach_journal_metrics.py` 已改为默认直接使用这两个内置表，**无需用户再单独准备分区表**；未匹配到的期刊分区/IF留空（`metrics_source=unmatched`），不编造数值。

## 关于翻译方案的说明（回答"其他 skill 是怎么翻译的"）
`heref_干眼症结膜炎案例/translate_offline.py` 使用的是**本地部署的免费开源 NMT 模型**（NLLB-200-distilled-600M，模型文件已在 `heref_干眼症结膜炎案例/models/`），完全离线运行、不产生任何 API 费用。
代价是术语准确率不如商用 API：本次会话实测其译文 **103/200 条命中已知误译**（trachoma→瘤、conjunctivitis→结肠炎等）。
`claude_heref` 的 `04_translate_bilingual.py` 默认沿用同一免费思路（`--engine offline`，可直接复用 heref 案例已下载的模型路径），
但**强制**要求所有翻译结果过 `05_terminology_qa.py` 术语扫描后才可用于综述引用，避免重复踩坑。若需要更高准确率且愿意付费，可切换 `--engine deepl`。

## 已完成验证的脚本（本次会话内已用真实数据跑通）
- `03_attach_journal_metrics.py`：用现有200篇文献的期刊名匹配内置2025分区/IF表，**168/200精确匹配**成功（如 The Ocular Surface→医学1区/IF6.6/Top期刊）。
- `05_terminology_qa.py`：对 `heref_干眼症结膜炎案例` 现有200篇中文译文跑通，103/200命中已知误译。
- `06_select_for_review.py`：跑通打分排序与弹性50–100篇选择逻辑。
- `07_generate_review_draft.py` / `09_generate_word_report.py`：已用 `heenv` 解释器生成测试 `.docx`，字段与结构正确。
- `08_export_endnote.py`：导出的 `.ris` 文件字段与格式经人工核对正确，可被 EndNote/Zotero 导入。
- `10_generate_ppt.py`：可正常生成含标题页、方法页、分主题页、结论页、参考文献选摘页的 PPTX。

## 待你决定/配置的部分
- **[联网检索]** `01_search_pubmed.py` / `02_verify_doi.py`：需批准联网执行真实 PubMed 检索与 Crossref 校验。
- **[离线翻译环境]** 是否在 `heenv` 中安装 `transformers`+`torch`，还是直接用 `/home/ubuntu/miniforge3/envs/torch` 的解释器跑 `04_translate_bilingual.py`？
- **[DeepL Key]** 若希望更高翻译准确率，需提供 API Key。

## 与旧 heref 案例的关键差异
1. **翻译**：默认仍用免费离线模型（与旧案例一致，零成本），但强制过术语 QA；可选付费 DeepL 提升准确率。
2. **真实性**：DOI 必须经 Crossref/PubMed 双重校验+标题模糊匹配，未过校验不得引用。
3. **期刊指标**：内置2025最新分区/IF表，精确匹配，不再需要用户另找对照表、也不允许编造。
4. **产出物**：从"文献计量表格"升级为"叙述性综述 Word 稿 + EndNote库 + PPT + 完整报告"四件套。
5. **文献规模**：检索约200篇建库，人工/算法弹性挑选50–100篇成文，而非全量堆砌。
