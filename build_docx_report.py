# -*- coding: utf-8 -*-
"""生成标准综述格式Word报告：标题-摘要-关键词-前言(3段)-正文章节(文献内嵌引用)-结论-参考文献。"""
from pathlib import Path
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

from review_content import TITLE, KEYWORDS, ABSTRACT, INTRODUCTION, CHAPTERS, CONCLUSION

BASE = Path(__file__).resolve().parent
REFS_PATH = BASE / "deliverables" / "references_gbt7714.txt"
OUT_PATH = BASE / "deliverables" / "final_report.docx"

refs_text = REFS_PATH.read_text(encoding="utf-8").strip().split("\n")

doc = Document()
style = doc.styles["Normal"]
style.font.size = Pt(12)
style.font.name = "Times New Roman"

t = doc.add_heading(TITLE, level=0)
t.alignment = WD_ALIGN_PARAGRAPH.CENTER

doc.add_heading("摘要", level=1)
doc.add_paragraph(ABSTRACT)

kw = doc.add_paragraph()
kw.add_run("关键词：").bold = True
kw.add_run("；".join(KEYWORDS))

doc.add_heading("前言", level=1)
for para in INTRODUCTION:
    doc.add_paragraph(para)

for i, (heading, body) in enumerate(CHAPTERS, start=1):
    doc.add_heading(f"{i}. {heading}", level=1)
    doc.add_paragraph(body)

doc.add_heading("结论", level=1)
doc.add_paragraph(CONCLUSION)

doc.add_page_break()
doc.add_heading("参考文献", level=1)
for line in refs_text:
    doc.add_paragraph(line)

doc.save(str(OUT_PATH))
print(f"[+] 已生成综述报告: {OUT_PATH}")
