"""
Phase 1.3 期刊分区与影响因子：仅按本地权威对照表精确匹配，禁止模型凭记忆编造数值。

数据来源（2026-07-26 已下载至 templates/journal_metrics/，来自开源项目 hitfyd/ShowJCR，
原始数据分别转录自 advanced.fenqubiao.com 与 Clarivate JCR）：
    - FQBJCR2025.csv : 中科院文献情报中心期刊分区表升级版（2025年3月20日发布）
    - JCR2025.csv    : Clarivate JCR 影响因子与分区（2025版，2026年6月17日发布）

用法（默认即使用上述两个内置表，无需再手动准备分区表）：
    python 03_attach_journal_metrics.py \
        --in ../01b_verified.csv \
        --out ../01c_with_metrics.csv

如需使用其他/更新的对照表，通过 --fqb-table / --jcr-table 覆盖路径。
未匹配到的期刊 metrics_source=unmatched，分区/影响因子留空，不得手工臆造。
"""
import argparse
import re
from pathlib import Path

import pandas as pd

DEFAULT_FQB_TABLE = Path(__file__).resolve().parent.parent / "templates" / "journal_metrics" / "FQBJCR2025.csv"
DEFAULT_JCR_TABLE = Path(__file__).resolve().parent.parent / "templates" / "journal_metrics" / "JCR2025.csv"

_PAREN_SUFFIX = re.compile(r"\s*\([^()]*\)\s*$")


def normalize_journal(name: str) -> str:
    text = str(name).strip()
    # PubMed 期刊名常带地名/消歧后缀，如 "Eye (London, England)"，需去除后再匹配
    prev = None
    while prev != text:
        prev = text
        text = _PAREN_SUFFIX.sub("", text).strip()
    # 部分期刊名带 " : 副标题" 或 " = 双语名" 或 ". 双语名"，仅取第一段用于匹配
    for sep in [" : ", " = "]:
        if sep in text:
            text = text.split(sep)[0].strip()
    return " ".join(text.lower().replace("the ", "", 1).split())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--in", dest="in_path", required=True)
    parser.add_argument("--out", dest="out_path", required=True)
    parser.add_argument("--journal-col", default="期刊")
    parser.add_argument("--fqb-table", default=str(DEFAULT_FQB_TABLE), help="中科院分区表升级版CSV路径")
    parser.add_argument("--jcr-table", default=str(DEFAULT_JCR_TABLE), help="JCR影响因子CSV路径")
    args = parser.parse_args()

    in_path = Path(__file__).resolve().parent / args.in_path
    out_path = Path(__file__).resolve().parent / args.out_path

    df = pd.read_csv(in_path, encoding="utf-8-sig")

    fqb = pd.read_csv(args.fqb_table, encoding="utf-8-sig")
    fqb["_key"] = fqb["Journal"].map(normalize_journal)
    fqb_lookup = fqb.set_index("_key")[["大类", "大类分区", "Top"]].to_dict("index")

    jcr = pd.read_csv(args.jcr_table, encoding="utf-8-sig")
    jcr["_key"] = jcr["Journal"].map(normalize_journal)
    jcr_lookup = jcr.set_index("_key")["IF(2025)"].to_dict()

    zones, tops, ifs, sources = [], [], [], []
    for journal in df[args.journal_col]:
        key = normalize_journal(journal)
        fqb_hit = fqb_lookup.get(key)
        if_hit = jcr_lookup.get(key)
        if fqb_hit is None and if_hit is None:
            zones.append("")
            tops.append("")
            ifs.append("")
            sources.append("unmatched")
            continue
        zones.append(f"{fqb_hit['大类']} {fqb_hit['大类分区']}" if fqb_hit else "")
        tops.append(fqb_hit["Top"] if fqb_hit else "")
        ifs.append(if_hit if if_hit is not None else "")
        sources.append("matched_fqb_2025+jcr_2025" if fqb_hit and if_hit is not None else "partial_match")

    df["分区"] = zones
    df["Top期刊"] = tops
    df["影响因子"] = ifs
    df["metrics_source"] = sources

    df.to_csv(out_path, index=False, encoding="utf-8-sig")
    n_unmatched = sum(1 for s in sources if s == "unmatched")
    print(f"[+] 已保存 {out_path}；{n_unmatched}/{len(df)} 条期刊完全未匹配（分区+IF均缺失），已留空。")


if __name__ == "__main__":
    main()
