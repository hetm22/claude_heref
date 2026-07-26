"""
Phase 1.1 检索：PubMed E-utilities 检索 + 详情抓取。

用法：
    python 01_search_pubmed.py --query "..." --retmax 200 --out ../01a_pubmed_raw.csv

依赖：requests
注意：NCBI 建议无 API key 时 <=3 请求/秒；大批量检索请通过 --api-key 传入 NCBI API key。
"""
import argparse
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd
import requests

ESEARCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"


def esearch(query: str, retmax: int, api_key: str | None) -> list[str]:
    params = {"db": "pubmed", "term": query, "retmax": retmax, "retmode": "json"}
    if api_key:
        params["api_key"] = api_key
    resp = requests.get(ESEARCH, params=params, timeout=30)
    resp.raise_for_status()
    return resp.json()["esearchresult"]["idlist"]


def _text(node, path, default=""):
    found = node.find(path)
    return found.text.strip() if found is not None and found.text else default


def efetch_batch(pmids: list[str], api_key: str | None) -> list[dict]:
    params = {"db": "pubmed", "id": ",".join(pmids), "retmode": "xml"}
    if api_key:
        params["api_key"] = api_key
    resp = requests.get(EFETCH, params=params, timeout=60)
    resp.raise_for_status()
    root = ET.fromstring(resp.content)
    records = []
    for article in root.findall(".//PubmedArticle"):
        pmid = _text(article, ".//PMID")
        title = _text(article, ".//ArticleTitle")
        abstract_parts = [t.text or "" for t in article.findall(".//AbstractText")]
        abstract = " ".join(p.strip() for p in abstract_parts if p.strip())
        journal = _text(article, ".//Journal/Title")
        year = _text(article, ".//PubDate/Year") or _text(article, ".//PubDate/MedlineDate")[:4]
        first_author_last = _text(article, ".//AuthorList/Author[1]/LastName")
        first_author_initials = _text(article, ".//AuthorList/Author[1]/Initials")
        first_author = f"{first_author_last} {first_author_initials}".strip()
        doi = ""
        pubmed_data_ids = article.find(".//PubmedData/ArticleIdList")
        if pubmed_data_ids is not None:
            for eid in pubmed_data_ids.findall("ArticleId"):
                if eid.get("IdType") == "doi":
                    doi = (eid.text or "").strip()
        pub_types = [t.text for t in article.findall(".//PublicationTypeList/PublicationType") if t.text]
        records.append({
            "PMID": pmid,
            "DOI": doi,
            "第一作者": first_author,
            "年份": year,
            "期刊": journal,
            "标题_英文": title,
            "摘要_英文": abstract,
            "研究类型": ";".join(pub_types),
        })
    return records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--query", required=True, help="PubMed 布尔检索式")
    parser.add_argument("--retmax", type=int, default=200)
    parser.add_argument("--api-key", default=None)
    parser.add_argument("--batch-size", type=int, default=50)
    parser.add_argument("--out", default="../01a_pubmed_raw.csv")
    args = parser.parse_args()

    pmids = esearch(args.query, args.retmax, args.api_key)
    print(f"[esearch] 命中 {len(pmids)} 条 PMID")

    all_records = []
    delay = 0.12 if args.api_key else 0.4
    for start in range(0, len(pmids), args.batch_size):
        batch = pmids[start:start + args.batch_size]
        all_records.extend(efetch_batch(batch, args.api_key))
        print(f"[efetch] {start + len(batch)}/{len(pmids)}")
        time.sleep(delay)

    out_path = Path(__file__).resolve().parent / args.out
    pd.DataFrame(all_records).to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"[+] 已保存: {out_path}")


if __name__ == "__main__":
    main()
