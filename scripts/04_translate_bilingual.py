"""
Phase 1.4 双语生成：默认使用免费离线 NMT 模型（与 heref 案例做法一致，零成本），
可选切换至外置商用 API（如 DeepL，需付费但术语准确率更高）。

背景：heref_干眼症结膜炎案例 中的翻译就是用本脚本 `--engine offline` 相同思路完成的——
本地部署 NLLB-200-distilled-600M（或 Helsinki-NLP/opus-mt-en-zh），完全离线、免费，
但该次实测暴露了系统性医学术语误译（trachoma->瘤、conjunctivitis->结肠炎等），
因此**无论选哪种引擎，翻译结果都必须过 05_terminology_qa.py 术语扫描**，不可直接采信。

用法（默认离线免费引擎，复用 heref 案例已下载的模型）：
    python 04_translate_bilingual.py --in ../01c_with_metrics.csv --out ../02_bilingual.csv \
        --model-path "/home/hetm/eyestcm/heref_干眼症结膜炎案例/models/nllb-200-distilled-600M"

用法（付费 DeepL 引擎，术语准确率更高，适合定稿前的最终翻译）：
    export DEEPL_API_KEY=xxxx
    python 04_translate_bilingual.py --in ../01c_with_metrics.csv --out ../02_bilingual.csv --engine deepl
"""
import argparse
import os
import re
import time
from pathlib import Path

import pandas as pd
import requests

DEEPL_URL = "https://api-free.deepl.com/v2/translate"
MAX_CHARS = 800


def translate_text_deepl(text: str, api_key: str) -> str:
    if not text or not str(text).strip():
        return ""
    resp = requests.post(
        DEEPL_URL,
        data={"auth_key": api_key, "text": text, "source_lang": "EN", "target_lang": "ZH"},
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["translations"][0]["text"]


def _split_text(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+", str(text).strip())
    chunks, current = [], ""
    for part in parts:
        if not part:
            continue
        if current and len(current) + len(part) + 1 > MAX_CHARS:
            chunks.append(current)
            current = part
        else:
            current = f"{current} {part}".strip()
    if current:
        chunks.append(current)
    return chunks or [str(text)]


class OfflineTranslator:
    """复用 heref 案例的离线 NLLB 模型，免费但需事先过术语QA。"""

    def __init__(self, model_path: str):
        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        self.torch = torch
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.tokenizer = AutoTokenizer.from_pretrained(model_path, src_lang="eng_Latn", local_files_only=True)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(model_path, local_files_only=True).to(self.device).eval()

    def translate(self, text: str) -> str:
        if not text or not str(text).strip():
            return ""
        chunks = _split_text(text)
        outputs_text = []
        for start in range(0, len(chunks), 16):
            batch = chunks[start:start + 16]
            inputs = self.tokenizer(batch, return_tensors="pt", padding=True, truncation=True, max_length=512).to(self.device)
            with self.torch.inference_mode():
                outputs = self.model.generate(
                    **inputs, num_beams=4, max_length=512,
                    forced_bos_token_id=self.tokenizer.convert_tokens_to_ids("zho_Hans"),
                )
            outputs_text.extend(self.tokenizer.batch_decode(outputs, skip_special_tokens=True))
        return "".join(outputs_text).strip()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--in", dest="in_path", required=True)
    parser.add_argument("--out", dest="out_path", required=True)
    parser.add_argument("--title-col", default="标题_英文")
    parser.add_argument("--abstract-col", default="摘要_英文")
    parser.add_argument("--delay", type=float, default=0.3)
    parser.add_argument("--engine", choices=["offline", "deepl"], default="offline",
                        help="offline=免费本地NMT模型（默认）；deepl=付费商用API，术语准确率更高")
    parser.add_argument("--model-path", default="/home/hetm/eyestcm/heref_干眼症结膜炎案例/models/nllb-200-distilled-600M",
                        help="offline 引擎使用的本地模型路径")
    args = parser.parse_args()

    in_path = Path(__file__).resolve().parent / args.in_path
    out_path = Path(__file__).resolve().parent / args.out_path
    df = pd.read_csv(in_path, encoding="utf-8-sig")

    if args.engine == "deepl":
        api_key = os.environ.get("DEEPL_API_KEY")
        if not api_key:
            raise SystemExit("未检测到 DEEPL_API_KEY 环境变量。请先 export DEEPL_API_KEY=xxx，或改用 --engine offline（免费）。")
        translate = lambda text: translate_text_deepl(text, api_key)  # noqa: E731
    else:
        translator = OfflineTranslator(args.model_path)
        translate = translator.translate

    cn_titles, cn_abstracts = [], []
    for _, row in df.iterrows():
        cn_titles.append(translate(row.get(args.title_col, "")))
        if args.engine == "deepl":
            time.sleep(args.delay)
        cn_abstracts.append(translate(row.get(args.abstract_col, "")))
        if args.engine == "deepl":
            time.sleep(args.delay)

    df["标题_中文"] = cn_titles
    df["摘要_中文"] = cn_abstracts
    df.to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"[+] 已保存 {out_path}（engine={args.engine}）；请务必继续运行 05_terminology_qa.py 做术语核查，不可直接采信。")


if __name__ == "__main__":
    main()
