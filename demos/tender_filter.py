#!/usr/bin/env python3
"""
中小微工程招投标四维资质排雷脚本（确定性正则硬过滤层）
原则：宁可偏严多拦 5% 边缘标，绝不放进一个大厂围标/控标段浪费 3 天标书成本。
"""
import json
import re
from typing import Dict, List

HARD_RULES = [
    ("资质红线", re.compile(r"(特级资质|市政特级|建筑工程施工总承包一级|国家级奖项加分|鲁班奖)")),
    ("业绩红线", re.compile(r"(单项合同[^\n。]{0,12}([5-9]\d{3}|[1-9]\d{4})万|近[3三]年[^\n。]{0,12}[1-9]\d*亿|省级以上同类业绩)")),
    ("资金红线", re.compile(r"(保证金[^\n。]{0,8}([1-9]\d{1,2})\s*万|垫资比例[^\n。]{0,6}([4-9]\d)%)")),
    ("隐性控标", re.compile(r"(指定[^\n。]{0,10}品牌|兼容认证|驻场\s*[1-9]\d+\s*人)")),
]


def screen_tender(title: str, body: str) -> Dict:
    """对单条招标公告执行四维硬过滤，返回 PASS / BLOCK 及命中依据"""
    text = f"{title}\n{body}"
    hits: List[str] = []
    for label, pattern in HARD_RULES:
        m = pattern.search(text)
        if m:
            hits.append(f"{label}: {m.group(0)}")
    return {
        "title": title,
        "decision": "BLOCK" if hits else "PASS",
        "reasons": hits,
    }


if __name__ == "__main__":
    samples = [
        ("某区老旧小区雨污管网局部修缮", "预算186万，市政三级可投，投标保证金2万元，无跨省业绩限制。"),
        ("某市级片区综合开发EPC总承包", "要求市政特级资质，近3年5亿以上单项业绩，投标保证金50万元。"),
        ("高新区园区道路标识与护栏维保", "预算74万，专门面向中小企业预留份额100%，免收投标保证金。"),
        ("某省干线桥梁智能监测平台采购", "需提供指定3项特定品牌兼容认证，要求驻场20人，保证金30万元。"),
    ]
    results = [screen_tender(t, b) for t, b in samples]
    print(json.dumps({
        "total": len(results),
        "pass_count": sum(1 for r in results if r["decision"] == "PASS"),
        "block_count": sum(1 for r in results if r["decision"] == "BLOCK"),
        "results": results,
    }, ensure_ascii=False, indent=2))
