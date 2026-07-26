# -*- coding: utf-8 -*-
"""生成标准综述格式Markdown报告：标题-摘要-关键词-前言(3段)-正文章节(文献内嵌引用)-结论-参考文献。"""
from pathlib import Path

from review_content import TITLE, KEYWORDS, ABSTRACT, INTRODUCTION, CHAPTERS, CONCLUSION

BASE = Path(__file__).resolve().parent
REFS_PATH = BASE / "deliverables" / "references_gbt7714.txt"
OUT_PATH = BASE / "deliverables" / "final_report.md"

refs_text = REFS_PATH.read_text(encoding="utf-8").strip().split("\n")

lines = []
lines.append(f"# {TITLE}\n")

lines.append("## 摘要\n")
lines.append(f"{ABSTRACT}\n")

lines.append(f"**关键词：** {'；'.join(KEYWORDS)}\n")

lines.append("## 前言\n")
for para in INTRODUCTION:
    lines.append(f"{para}\n")

for i, (heading, body) in enumerate(CHAPTERS, start=1):
    lines.append(f"## {i}. {heading}\n")
    lines.append(f"{body}\n")

lines.append("## 结论\n")
lines.append(f"{CONCLUSION}\n")

lines.append("## 参考文献\n")
for line in refs_text:
    lines.append(f"{line}\n")

OUT_PATH.write_text("\n".join(lines), encoding="utf-8")
print(f"[+] 已生成Markdown综述报告: {OUT_PATH}")
