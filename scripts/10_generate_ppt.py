"""
Phase 3.2 生成综述汇报 PPT：标题页 -> 背景 -> 检索方法(PRISMA数字) -> 核心发现(分主题) -> 结论展望 -> 参考文献选摘。

用法：
    python 10_generate_ppt.py \
        --literature ../04_selected_literature.csv \
        --title "干眼症与结膜炎：机制、诊断与治疗进展" \
        --out ../deliverables/review_report.pptx

依赖：python-pptx（已在环境中确认可用）
"""
import argparse
from pathlib import Path

import pandas as pd
from pptx import Presentation
from pptx.util import Inches, Pt


def add_bullet_slide(prs: Presentation, title: str, bullets: list[str]):
    layout = prs.slide_layouts[1]
    slide = prs.slides.add_slide(layout)
    slide.shapes.title.text = title
    body = slide.placeholders[1].text_frame
    body.clear()
    for i, bullet in enumerate(bullets):
        p = body.paragraphs[0] if i == 0 else body.add_paragraph()
        p.text = bullet
        p.level = 0
        p.font.size = Pt(18)
    return slide


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--literature", required=True)
    parser.add_argument("--title", default="文献综述汇报")
    parser.add_argument("--subtitle", default="claude_heref Skill 自动生成")
    parser.add_argument("--topic-col", default="主题标签")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    lit_path = Path(__file__).resolve().parent / args.literature
    out_path = Path(__file__).resolve().parent / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(lit_path, encoding="utf-8-sig")
    if "selected_for_review" in df.columns:
        df = df[df["selected_for_review"] == True].copy()  # noqa: E712

    prs = Presentation()

    title_slide = prs.slides.add_slide(prs.slide_layouts[0])
    title_slide.shapes.title.text = args.title
    title_slide.placeholders[1].text = args.subtitle

    add_bullet_slide(prs, "研究背景", [
        "[临床问题与流行病学背景]",
        "[既往综述空白]",
        "[本综述目的]",
    ])

    add_bullet_slide(prs, "检索方法（PRISMA）", [
        f"最终纳入文献: {len(df)} 篇",
        "[数据库、检索式、时间窗口]",
        "[去重与筛选流程数字，见 PRISMA 流程图]",
    ])

    if args.topic_col in df.columns:
        for topic, group in df.groupby(args.topic_col):
            bullets = [f"[{row.get('第一作者','')}, {row.get('年份','')}] {str(row.get('标题_英文',''))[:60]}"
                       for _, row in group.head(5).iterrows()]
            add_bullet_slide(prs, f"核心发现：{topic}（{len(group)}篇）", bullets)
    else:
        add_bullet_slide(prs, "核心发现", ["[请先在文献表中补充主题标签列以自动分节]"])

    add_bullet_slide(prs, "结论与展望", [
        "[整合性结论]",
        "[临床意义]",
        "[未来研究方向]",
    ])

    ref_slide_bullets = [
        f"{row.get('第一作者','')}, {row.get('年份','')}. {str(row.get('标题_英文',''))[:70]}"
        for _, row in df.head(8).iterrows()
    ]
    add_bullet_slide(prs, "参考文献（选摘，完整列表见 references.ris）", ref_slide_bullets)

    prs.save(out_path)
    print(f"[+] 已生成 {out_path}")


if __name__ == "__main__":
    main()
