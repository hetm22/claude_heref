"""
Phase 2.1 弹性选择 50-100 篇：按可调权重打分排序，人工做最终增删。

用法：
    python 06_select_for_review.py \
        --in ../03_terminology_flagged.csv \
        --keywords "dry eye,tear film,meibomian,conjunctivitis" \
        --min-n 50 --max-n 100 \
        --out ../04_selected_literature.csv

硬性前提：doi_verified != True 的记录直接排除，不参与打分。
"""
import argparse
from pathlib import Path

import pandas as pd

STUDY_TYPE_WEIGHT = {
    "meta-analysis": 5,
    "systematic review": 5,
    "randomized controlled trial": 4,
    "practice guideline": 4,
    "cohort": 3,
    "case-control": 3,
    "observational study": 2,
    "review": 2,
    "case reports": 0,
    "letter": 0,
    "editorial": 0,
    "comment": 0,
    "news": 0,
}


def study_type_score(study_type: str) -> float:
    text = str(study_type).lower()
    return max((score for key, score in STUDY_TYPE_WEIGHT.items() if key in text), default=1)


def keyword_score(text: str, keywords: list[str]) -> int:
    text_lower = str(text).lower()
    return sum(1 for kw in keywords if kw.strip().lower() in text_lower)


def recency_score(year, current_year: int) -> float:
    try:
        year = int(float(year))
    except (TypeError, ValueError):
        return 0.0
    age = max(current_year - year, 0)
    return max(5 - age, 0) / 5


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--in", dest="in_path", required=True)
    parser.add_argument("--out", dest="out_path", required=True)
    parser.add_argument("--keywords", default="", help="逗号分隔的主题关键词，用于相关性打分")
    parser.add_argument("--min-n", type=int, default=50)
    parser.add_argument("--max-n", type=int, default=100)
    parser.add_argument("--current-year", type=int, default=2026)
    parser.add_argument("--if-col", default="影响因子")
    parser.add_argument("--study-type-col", default="研究类型")
    parser.add_argument("--year-col", default="年份")
    parser.add_argument("--title-col", default="标题_英文")
    parser.add_argument("--abstract-col", default="摘要_英文")
    args = parser.parse_args()

    in_path = Path(__file__).resolve().parent / args.in_path
    out_path = Path(__file__).resolve().parent / args.out_path
    df = pd.read_csv(in_path, encoding="utf-8-sig")

    if "doi_verified" in df.columns:
        before = len(df)
        df = df[df["doi_verified"] == True].copy()  # noqa: E712
        print(f"[*] 剔除未通过 DOI 校验的记录: {before} -> {len(df)}")

    for required_col in (args.if_col, args.study_type_col, args.year_col, args.title_col, args.abstract_col):
        if required_col not in df.columns:
            raise SystemExit(f"输入文件缺少列 '{required_col}'，请通过对应参数指定实际列名。可用列: {list(df.columns)}")

    keywords = [kw for kw in args.keywords.split(",") if kw.strip()]
    impact_factor = pd.to_numeric(df[args.if_col], errors="coerce").fillna(0)
    if_score = impact_factor / max(impact_factor.max(), 1e-9) * 5

    df["_score_if"] = if_score
    df["_score_study_type"] = df[args.study_type_col].fillna("").map(study_type_score)
    df["_score_recency"] = df[args.year_col].map(lambda y: recency_score(y, args.current_year))
    df["_score_keyword"] = (
        df[args.title_col].fillna("") + " " + df[args.abstract_col].fillna("")
    ).map(lambda t: keyword_score(t, keywords))

    df["relevance_score"] = (
        df["_score_if"] * 1.0
        + df["_score_study_type"] * 2.0
        + df["_score_recency"] * 1.5
        + df["_score_keyword"] * 1.0
    )

    df = df.sort_values("relevance_score", ascending=False).reset_index(drop=True)
    n_select = min(max(len(df), args.min_n), args.max_n) if len(df) >= args.min_n else len(df)
    selected = df.head(n_select).copy()
    selected["selected_for_review"] = True

    remainder = df.iloc[n_select:].copy()
    remainder["selected_for_review"] = False
    result = pd.concat([selected, remainder], ignore_index=True)

    result.to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"[+] 候选池 {len(df)} 篇，初选 {len(selected)} 篇（可人工调整 selected_for_review 列）。")
    print(f"[+] 已保存 {out_path}")


if __name__ == "__main__":
    main()
