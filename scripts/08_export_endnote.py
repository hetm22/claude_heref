"""
Phase 2.4 参考文献库导出：CSV -> RIS（EndNote/Zotero/Mendeley 通用）+ GB/T 7714 / Vancouver 纯文本列表。

用法：
    python 08_export_endnote.py --in ../04_selected_literature.csv --outdir ../deliverables

仅导出 selected_for_review==True（若无该列则导出全部）的记录。
"""
import argparse
from pathlib import Path

import pandas as pd


def to_ris_record(row: pd.Series, title_col: str, author_col: str, journal_col: str,
                   year_col: str, doi_col: str, abstract_col: str) -> str:
    lines = ["TY  - JOUR"]
    author = str(row.get(author_col, "")).strip()
    if author:
        lines.append(f"AU  - {author}")
    title = str(row.get(title_col, "")).strip()
    if title:
        lines.append(f"TI  - {title}")
    journal = str(row.get(journal_col, "")).strip()
    if journal:
        lines.append(f"T2  - {journal}")
    year = str(row.get(year_col, "")).strip()
    if year:
        lines.append(f"PY  - {year}")
    doi = str(row.get(doi_col, "")).strip()
    if doi:
        lines.append(f"DO  - {doi}")
    abstract = str(row.get(abstract_col, "")).strip()
    if abstract:
        lines.append(f"AB  - {abstract}")
    lines.append("ER  - ")
    return "\n".join(lines)


def gbt7714(row: pd.Series, idx: int, title_col: str, author_col: str, journal_col: str,
            year_col: str, doi_col: str) -> str:
    author = row.get(author_col, "")
    title = row.get(title_col, "")
    journal = row.get(journal_col, "")
    year = row.get(year_col, "")
    doi = row.get(doi_col, "")
    return f"[{idx}] {author}. {title}[J]. {journal}, {year}. DOI:{doi}."


def vancouver(row: pd.Series, idx: int, title_col: str, author_col: str, journal_col: str,
              year_col: str, doi_col: str) -> str:
    author = row.get(author_col, "")
    title = row.get(title_col, "")
    journal = row.get(journal_col, "")
    year = row.get(year_col, "")
    doi = row.get(doi_col, "")
    return f"{idx}. {author}. {title}. {journal}. {year}. doi:{doi}."


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--in", dest="in_path", required=True)
    parser.add_argument("--outdir", required=True)
    parser.add_argument("--title-col", default="标题_英文")
    parser.add_argument("--author-col", default="第一作者")
    parser.add_argument("--journal-col", default="期刊")
    parser.add_argument("--year-col", default="年份")
    parser.add_argument("--doi-col", default="DOI")
    parser.add_argument("--abstract-col", default="摘要_英文")
    args = parser.parse_args()

    in_path = Path(__file__).resolve().parent / args.in_path
    outdir = Path(__file__).resolve().parent / args.outdir
    outdir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(in_path, encoding="utf-8-sig")
    if "selected_for_review" in df.columns:
        df = df[df["selected_for_review"] == True].copy()  # noqa: E712

    ris_records = [
        to_ris_record(row, args.title_col, args.author_col, args.journal_col,
                      args.year_col, args.doi_col, args.abstract_col)
        for _, row in df.iterrows()
    ]
    (outdir / "references.ris").write_text("\n\n".join(ris_records), encoding="utf-8")

    gbt_lines = [
        gbt7714(row, i, args.title_col, args.author_col, args.journal_col, args.year_col, args.doi_col)
        for i, (_, row) in enumerate(df.iterrows(), start=1)
    ]
    (outdir / "references_gbt7714.txt").write_text("\n".join(gbt_lines), encoding="utf-8")

    van_lines = [
        vancouver(row, i, args.title_col, args.author_col, args.journal_col, args.year_col, args.doi_col)
        for i, (_, row) in enumerate(df.iterrows(), start=1)
    ]
    (outdir / "references_vancouver.txt").write_text("\n".join(van_lines), encoding="utf-8")

    print(f"[+] 已导出 {len(df)} 条文献：")
    print(f"    - {outdir / 'references.ris'} (EndNote/Zotero/Mendeley)")
    print(f"    - {outdir / 'references_gbt7714.txt'}")
    print(f"    - {outdir / 'references_vancouver.txt'}")


if __name__ == "__main__":
    main()
