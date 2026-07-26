"""
Phase 1.4 术语 QA：扫描中文标题/摘要列，命中已知误译词表则标红，输出人工复核清单。
不做自动替换（避免引入新的静默错误），仅提示 + 展示原文对照，供人工/LLM 逐条核对。

用法：
    python 05_terminology_qa.py \
        --in ../02_bilingual.csv \
        --glossary ../templates/terminology_glossary.csv \
        --out ../03_terminology_flagged.csv
"""
import argparse
from pathlib import Path

import pandas as pd


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--in", dest="in_path", required=True)
    parser.add_argument("--glossary", required=True)
    parser.add_argument("--out", dest="out_path", required=True)
    parser.add_argument("--cn-title-col", default="标题_中文")
    parser.add_argument("--cn-abstract-col", default="摘要_中文")
    parser.add_argument("--en-title-col", default="标题_英文")
    parser.add_argument("--en-abstract-col", default="摘要_英文")
    args = parser.parse_args()

    in_path = Path(__file__).resolve().parent / args.in_path
    glossary_path = Path(__file__).resolve().parent / args.glossary
    out_path = Path(__file__).resolve().parent / args.out_path

    df = pd.read_csv(in_path, encoding="utf-8-sig")
    glossary = pd.read_csv(glossary_path, encoding="utf-8-sig")
    risky_terms = glossary[glossary["常见误译(需人工复核)"].fillna("").str.strip() != ""]

    flags = []
    matched_terms_col = []
    for _, row in df.iterrows():
        cn_text = f"{row.get(args.cn_title_col, '')} {row.get(args.cn_abstract_col, '')}"
        hits = []
        for _, term_row in risky_terms.iterrows():
            bad_term = str(term_row["常见误译(需人工复核)"]).strip()
            if bad_term and bad_term in cn_text:
                hits.append(f"{term_row['英文术语']}->误译为'{bad_term}',应为'{term_row['正确译法']}'")
        flags.append(bool(hits))
        matched_terms_col.append("; ".join(hits))

    df["terminology_flag"] = flags
    df["terminology_issues"] = matched_terms_col
    df.to_csv(out_path, index=False, encoding="utf-8-sig")

    n_flagged = sum(flags)
    print(f"[+] 已保存 {out_path}；{n_flagged}/{len(df)} 条命中已知误译词，需人工复核后才可用于综述引用。")


if __name__ == "__main__":
    main()
