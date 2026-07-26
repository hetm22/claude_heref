"""
Phase 3.1 生成完整 Word 汇报（检索策略表 + 文献特征表 + 参考文献列表）。
需先完成综述正文撰写，本脚本负责拼装附表与文献列表部分；
正文段落建议直接在 07_generate_review_draft.py 产出的骨架上人工/LLM 扩写后合并。

用法：
    python 09_generate_word_report.py \
        --literature ../04_selected_literature.csv \
        --search-log ../search_log.csv \
        --out ../deliverables/final_report.docx

search_log.csv 需含列：数据库, 检索式, 时间窗口, 命中数, 去重后
"""
import argparse
from pathlib import Path

import pandas as pd

try:
    from docx import Document
except ImportError as exc:  # pragma: no cover
    raise SystemExit("缺少 python-docx，请先运行: pip install python-docx") from exc


def add_df_table(doc: Document, df: pd.DataFrame, max_col_width_chars: int = 60):
    table = doc.add_table(rows=1, cols=len(df.columns))
    table.style = "Light Grid Accent 1"
    for i, col in enumerate(df.columns):
        table.rows[0].cells[i].text = str(col)
    for _, row in df.iterrows():
        cells = table.add_row().cells
        for i, col in enumerate(df.columns):
            text = str(row[col])
            cells[i].text = text[:max_col_width_chars]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--literature", required=True)
    parser.add_argument("--search-log", default=None)
    parser.add_argument("--out", required=True)
    parser.add_argument("--title", default="文献综述完整报告")
    args = parser.parse_args()

    lit_path = Path(__file__).resolve().parent / args.literature
    out_path = Path(__file__).resolve().parent / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(lit_path, encoding="utf-8-sig")
    if "selected_for_review" in df.columns:
        df = df[df["selected_for_review"] == True].copy()  # noqa: E712

    doc = Document()
    doc.add_heading(args.title, level=0)

    if args.search_log:
        log_path = Path(__file__).resolve().parent / args.search_log
        if log_path.exists():
            doc.add_heading("检索策略表", level=1)
            add_df_table(doc, pd.read_csv(log_path, encoding="utf-8-sig"))

    doc.add_heading("文献特征表", level=1)
    display_cols = [c for c in ["第一作者", "年份", "期刊", "分区", "影响因子", "研究类型", "DOI"] if c in df.columns]
    add_df_table(doc, df[display_cols] if display_cols else df)

    doc.add_heading("参考文献列表（GB/T 7714）", level=1)
    doc.add_paragraph("[粘贴 references_gbt7714.txt 内容，或运行 08_export_endnote.py 后导入]")

    doc.add_page_break()
    doc.add_heading("综述正文", level=1)
    doc.add_paragraph("[请将 07_generate_review_draft.py 骨架扩写后的正文粘贴于此]")

    doc.save(out_path)
    print(f"[+] 已生成 {out_path}；共纳入 {len(df)} 篇文献。")


if __name__ == "__main__":
    main()
