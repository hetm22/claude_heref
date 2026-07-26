"""
Phase 2.3 生成综述结构化初稿骨架（Word）：按主题标签分组，输出每节的候选论据占位与引用列表，
供人工/LLM 逐段扩写为连贯正文。禁止把本脚本输出当作最终成文直接投稿。

用法：
    python 07_generate_review_draft.py \
        --in ../04_selected_literature.csv \
        --topic-col 主题标签 \
        --out ../deliverables/review_draft_skeleton.docx

依赖：python-docx（若未安装：pip install python-docx）
"""
import argparse
from pathlib import Path

import pandas as pd

try:
    from docx import Document
    from docx.shared import Pt
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "缺少 python-docx，请先运行: pip install python-docx"
    ) from exc


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--in", dest="in_path", required=True)
    parser.add_argument("--out", dest="out_path", required=True)
    parser.add_argument("--title", default="文献综述初稿骨架")
    parser.add_argument("--topic-col", default="主题标签")
    parser.add_argument("--title-col", default="标题_英文")
    parser.add_argument("--author-col", default="第一作者")
    parser.add_argument("--year-col", default="年份")
    parser.add_argument("--abstract-col", default="摘要_中文")
    args = parser.parse_args()

    in_path = Path(__file__).resolve().parent / args.in_path
    out_path = Path(__file__).resolve().parent / args.out_path
    out_path.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(in_path, encoding="utf-8-sig")
    if "selected_for_review" in df.columns:
        df = df[df["selected_for_review"] == True].copy()  # noqa: E712

    topic_col = args.topic_col if args.topic_col in df.columns else None
    if topic_col is None:
        df["_topic"] = "未分类主题（请人工按内容归入子章节）"
        topic_col = "_topic"

    doc = Document()
    doc.add_heading(args.title, level=0)
    doc.add_paragraph(
        "本文档为结构化初稿骨架，由 claude_heref Phase 2 自动生成。"
        "每节列出该主题下的候选文献及一句话论据占位，"
        "撰写正文时须逐条核对引用是否真正支持其后论断，不可想当然连贯扩写。",
    ).italic = True

    doc.add_heading("1. Introduction（待撰写）", level=1)
    doc.add_paragraph("[背景、临床问题、既往综述空白、本综述目的]")

    doc.add_heading("2. Methods（简版检索方法，待填充 PRISMA 数据）", level=1)
    doc.add_paragraph("[数据库、检索式、时间窗口、纳排标准、最终纳入文献数]")

    doc.add_heading("3. 正文主题分节", level=1)
    for topic, group in df.groupby(topic_col):
        doc.add_heading(f"3.x {topic}", level=2)
        doc.add_paragraph(f"[本节需综合以下 {len(group)} 篇文献，撰写连贯论述，指出共识与分歧]")
        for _, row in group.iterrows():
            author = row.get(args.author_col, "")
            year = row.get(args.year_col, "")
            title = row.get(args.title_col, "")
            abstract = str(row.get(args.abstract_col, ""))[:200]
            para = doc.add_paragraph()
            run = para.add_run(f"[{author}, {year}] {title}")
            run.bold = True
            para.add_run(f"\n候选论据（需人工核对）：{abstract}...")

    doc.add_heading("4. Discussion（待撰写）", level=1)
    doc.add_paragraph("[整合性观点、临床意义、局限性、未来方向]")

    doc.add_heading("5. Conclusion（待撰写）", level=1)
    doc.add_paragraph("[一段话总结]")

    doc.add_heading("References", level=1)
    doc.add_paragraph("[从 08_export_endnote.py 生成的 references_gbt7714.txt / references_vancouver.txt 粘贴]")

    style = doc.styles["Normal"]
    style.font.size = Pt(11)
    doc.save(out_path)
    print(f"[+] 已生成初稿骨架: {out_path}")


if __name__ == "__main__":
    main()
