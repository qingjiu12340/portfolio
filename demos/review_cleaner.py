#!/usr/bin/env python3
"""
电商公开评价去水军清洗与 25 条分批防幻觉校验脚本（核心演示版）
作用：
  1. 前置确定性过滤：剔除 <8 字短评、默认好评、高相似度刷单模板；
  2. 按 25 条分批切块，避免长上下文中段遗忘；
  3. 强校验大模型输出的每条缺陷必须附带原始评论逐字原话（无原话依据直接丢弃）。
"""
import json
import re
from difflib import SequenceMatcher
from typing import List, Dict

DEFAULT_SPAM = ("好评", "不错", "很好", "物流很快", "非常满意", "性价比高", "值得购买")
ALLOWED_CATS = {"物理缺陷", "宣传预期差", "使用门槛", "售后盲区"}


def clean_reviews(reviews: List[str], min_len: int = 8, dup_threshold: float = 0.85) -> List[str]:
    """确定性前置去噪：剔除短评、纯模板好评与高重复刷单评语"""
    kept: List[str] = []
    for raw in reviews:
        text = re.sub(r"\s+", " ", (raw or "").strip())
        if len(text) < min_len:
            continue
        if any(text == s or (len(text) <= 12 and s in text) for s in DEFAULT_SPAM):
            continue
        if any(SequenceMatcher(None, text, prev).ratio() >= dup_threshold for prev in kept[-50:]):
            continue
        kept.append(text)
    return kept


def batch_reviews(reviews: List[str], batch_size: int = 25) -> List[List[str]]:
    """按 25 条分批，避免整包 500 条输入导致大模型中段遗忘"""
    return [reviews[i : i + batch_size] for i in range(0, len(reviews), batch_size)]


def verify_grounded_items(extracted: List[Dict], source_batch: List[str]) -> List[Dict]:
    """强制原话溯源校验：无逐字原话依据或分类越界的结果一律判废"""
    joined = "\n".join(source_batch)
    valid = []
    for item in extracted:
        cat = item.get("category", "")
        quote = (item.get("evidence_quote") or "").strip()
        if cat not in ALLOWED_CATS or len(quote) < 4:
            continue
        if quote not in joined:
            continue
        valid.append(item)
    return valid


if __name__ == "__main__":
    sample_raw = [
        "好评",
        "物流很快不错",
        "洗了两次内胆涂层就开始掉漆，煮面特别容易糊底刷不干净",
        "洗了两次内胆涂层就开始掉漆，煮面特别容易糊底刷不干净！",
        "电源线太短了宿舍桌子放不下，而且底部插口没有防水盖清洗很怕进水",
        "写着1.5L实际装满一半水就溢锅，300W火力烧水太慢了",
    ]
    cleaned = clean_reviews(sample_raw)
    batches = batch_reviews(cleaned, batch_size=25)
    mock_llm_out = [
        {"category": "物理缺陷", "evidence_quote": "洗了两次内胆涂层就开始掉漆", "actionable_fix": "改用全陶瓷内胆并展示耐磨实测"},
        {"category": "使用门槛", "evidence_quote": "底部插口没有防水盖清洗很怕进水", "actionable_fix": "首屏突出全密封防水插口设计"},
        {"category": "物理缺陷", "evidence_quote": "这是一条模型自己编造的假原话", "actionable_fix": "会被强制拦截丢弃"},
    ]
    verified = verify_grounded_items(mock_llm_out, cleaned)
    print(json.dumps({
        "raw_count": len(sample_raw),
        "cleaned_count": len(cleaned),
        "batch_count": len(batches),
        "verified_count": len(verified),
        "verified_items": verified,
    }, ensure_ascii=False, indent=2))
