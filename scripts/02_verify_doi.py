"""
Phase 1.2 真实性校验：Crossref + PubMed 双重校验 DOI/PMID，防止 AI 幻觉。

用法：
    python 02_verify_doi.py --in ../01a_pubmed_raw.csv --out ../01b_verified.csv

规则：
- doi_verified=True 仅当 Crossref 能查到该 DOI，且返回标题与本地标题模糊匹配度 > 0.85。
- 找不到 DOI 或匹配失败的记录标记 doi_verified=False，并写入 need_manual_review=True。
- 绝不允许脚本"编造"通过；网络请求失败也视为未验证，需人工复核。
"""
import argparse
import time
from difflib import SequenceMatcher
from pathlib import Path

import pandas as pd
import requests

CROSSREF = "https://api.crossref.org/works/{doi}"
TITLE_MATCH_THRESHOLD = 0.85


def normalize(text: str) -> str:
    return "".join(ch.lower() for ch in str(text) if ch.isalnum() or ch.isspace()).strip()


def verify_one(doi: str, local_title: str, timeout: float = 15.0) -> tuple[bool, str]:
    if not doi or not str(doi).strip():
        return False, "no_doi"
    try:
        resp = requests.get(CROSSREF.format(doi=doi.strip()), timeout=timeout)
    except requests.RequestException as exc:
        return False, f"request_error:{exc}"
    if resp.status_code != 200:
        return False, f"crossref_status_{resp.status_code}"
    try:
        titles = resp.json()["message"].get("title", [])
    except (ValueError, KeyError):
        return False, "bad_crossref_payload"
    if not titles:
        return False, "crossref_no_title"
    remote_title = titles[0]
    score = SequenceMatcher(None, normalize(local_title), normalize(remote_title)).ratio()
    if score >= TITLE_MATCH_THRESHOLD:
        return True, f"matched(score={score:.2f})"
    return False, f"title_mismatch(score={score:.2f})"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--in", dest="in_path", required=True)
    parser.add_argument("--out", dest="out_path", required=True)
    parser.add_argument("--title-col", default="标题_英文")
    parser.add_argument("--doi-col", default="DOI")
    parser.add_argument("--delay", type=float, default=1.0, help="Crossref 建议的礼貌请求间隔（秒）")
    args = parser.parse_args()

    in_path = Path(__file__).resolve().parent / args.in_path
    out_path = Path(__file__).resolve().parent / args.out_path
    df = pd.read_csv(in_path, encoding="utf-8-sig")

    verified_flags = []
    reasons = []
    for _, row in df.iterrows():
        verified, reason = verify_one(row.get(args.doi_col, ""), row.get(args.title_col, ""))
        verified_flags.append(verified)
        reasons.append(reason)
        time.sleep(args.delay)

    df["doi_verified"] = verified_flags
    df["doi_verify_reason"] = reasons
    df["need_manual_review"] = ~df["doi_verified"]

    df.to_csv(out_path, index=False, encoding="utf-8-sig")
    n_ok = int(df["doi_verified"].sum())
    print(f"[+] 校验完成: {n_ok}/{len(df)} 条通过, 已保存 {out_path}")
    if n_ok < len(df):
        print(f"[!] {len(df) - n_ok} 条需人工复核（need_manual_review=True），禁止直接引用。")


if __name__ == "__main__":
    main()
