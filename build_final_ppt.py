# -*- coding: utf-8 -*-
"""
生成干眼症/结膜炎等眼表疾病流行病学综述 PPT 汇报。

不使用默认版式(slide_layouts)继承的占位符——部分查看器(WPS/旧版PowerPoint/LibreOffice)在渲染
python-pptx创建的默认模板占位符时，若未显式设置东亚字体(eastAsia typeface)，中文正文可能不显示，
只剩标题可见。因此改用手动添加文本框(add_textbox)的方式，并对每个run显式设置拉丁字体与东亚字体，
确保跨软件渲染一致。
"""
from pathlib import Path
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.oxml.ns import qn
from pptx.enum.text import PP_ALIGN

from review_content import TITLE, PPT_BULLETS

CJK_FONT = "Microsoft YaHei"
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)


def set_cjk_font(run, font_name=CJK_FONT):
    """显式设置run的拉丁字体与东亚字体typeface，避免中文在部分渲染器下不显示。"""
    run.font.name = font_name
    rPr = run._r.get_or_add_rPr()
    ea = rPr.find(qn("a:ea"))
    if ea is None:
        ea = rPr.makeelement(qn("a:ea"), {})
        rPr.append(ea)
    ea.set("typeface", font_name)


prs = Presentation()
prs.slide_width = SLIDE_W
prs.slide_height = SLIDE_H
BLANK_LAYOUT = prs.slide_layouts[6]  # 空白版式，完全手动控制


def add_slide():
    return prs.slides.add_slide(BLANK_LAYOUT)


def add_title_box(slide, text, top=Inches(0.4), size=32, bold=True, color=RGBColor(0x1F, 0x3A, 0x5F)):
    box = slide.shapes.add_textbox(Inches(0.6), top, SLIDE_W - Inches(1.2), Inches(1.0))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    set_cjk_font(run)
    return box


def add_body_box(slide, lines, top=Inches(1.6), size=20, color=RGBColor(0x20, 0x20, 0x20)):
    box = slide.shapes.add_textbox(Inches(0.8), top, SLIDE_W - Inches(1.6), SLIDE_H - top - Inches(0.4))
    tf = box.text_frame
    tf.word_wrap = True
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        p.space_after = Pt(14)
        run = p.add_run()
        run.text = f"• {line}"
        run.font.size = Pt(size)
        run.font.color.rgb = color
        set_cjk_font(run)
    return box


def add_bullet_slide(title, bullets, font_size=20):
    slide = add_slide()
    add_title_box(slide, title)
    add_body_box(slide, bullets, size=font_size)
    return slide


# ---------- 标题页 ----------
title_slide = add_slide()
add_title_box(title_slide, TITLE, top=Inches(2.6), size=36)
sub_box = title_slide.shapes.add_textbox(Inches(0.6), Inches(3.8), SLIDE_W - Inches(1.2), Inches(0.8))
p = sub_box.text_frame.paragraphs[0]
run = p.add_run()
run.text = "基于50篇高质量文献的系统综述 · claude_heref Skill 生成"
run.font.size = Pt(20)
run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
set_cjk_font(run)

# ---------- 各主题内容页（内容与正文一致，由 review_content.py 统一维护） ----------
for title, bullets in PPT_BULLETS.items():
    add_bullet_slide(title, bullets)

out_path = Path(__file__).resolve().parent / "deliverables" / "review_report.pptx"
n_slides = len(prs.slides)
prs.save(str(out_path))
print(f"[+] 已生成PPT: {out_path}（共{n_slides}页）")
