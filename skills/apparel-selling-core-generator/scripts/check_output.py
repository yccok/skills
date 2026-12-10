#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""服装上新文案自检脚本（apparel-selling-core-generator）

用法:
    python check_output.py <文案文件.txt> [--verbose]

检查项:
    1. 场景区块数 6-9 个，每个场景卖点 3-4 条
    2. 单条卖点 4-12 字（按可见字符计，不计标点）
    3. 禁词命中（绝对化 / 医疗 / 认证 / 促销）
    4. 【通用场景】四类齐全（面料 / 做工 / 版型 / 性价比）
    5. 【标题核心词】12 条、三段式、人群词一致、5-10 字、差异化词不重复
    6. 是否混入 Markdown 符号或非中文卖点

退出码: 0 全部通过, 1 有 ERROR
"""

import re
import sys
import unicodedata
from pathlib import Path

SCENE_MIN, SCENE_MAX = 3, 4
POINT_MIN, POINT_MAX = 4, 12
SCENE_COUNT_MIN, SCENE_COUNT_MAX = 6, 9
KW_COUNT = 12
KW_MIN, KW_MAX = 5, 10

AUDIENCES = [
    "大码男装", "大码女装", "亲子款", "中大童", "男童", "女童",
    "男装", "女装", "女士", "男士", "学生", "幼童", "宝宝", "婴儿",
]

CATEGORIES = [
    "短袖T恤", "长袖T恤", "连衣裙", "打底衫", "防晒衣", "短袖", "长袖",
    "卫衣", "套装", "短裤", "长裤", "外套", "衬衫", "T恤", "裙",
]

ERROR_WORDS = [
    "100%", "百分之百", "永久", "绝对正品", "绝对", "彻底", "唯一", "永不",
    "零风险", "灭杀", "医疗级", "消炎", "治疗", "医用", "保健", "促进循环",
    "减肥", "瘦身", "收腹", "藏肉", "防过敏", "抗过敏", "塑形", "矫正",
    "原单", "尾单", "外贸原单", "专柜同款", "专柜价", "代购", "原价",
    "清仓", "亏本", "吊打", "全网最低", "OEKO", "GMP", "婴幼儿级",
    "A类", "B类", "顶级", "极致",
]

WARN_WORDS = ["最", "完全", "第一", "洗一万次", "降温5"]

GENERAL_KEYS = ["面料", "做工", "版型", "性价比"]


def visible_len(text: str) -> int:
    """计可见字数：汉字 / 字母 / 数字各算 1，标点与空格不计。"""
    n = 0
    for ch in text:
        cat = unicodedata.category(ch)
        if cat.startswith("P") or cat.startswith("Z") or cat.startswith("S"):
            continue
        n += 1
    return n


def body_of(line: str) -> str:
    """通用场景这类「面料：xxx」，只取冒号后的正文。"""
    for sep in ("：", ":"):
        if sep in line:
            head, _, tail = line.partition(sep)
            if visible_len(head) <= 4:
                return tail
    return line


def parse_blocks(text: str):
    """把文案切成 [(区块名, [行...])]。"""
    blocks, cur, buf = [], None, []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        m = re.fullmatch(r"【(.+?)】", line)
        if m:
            if cur is not None:
                blocks.append((cur, buf))
            cur, buf = m.group(1), []
        elif cur is not None:
            buf.append(line)
    if cur is not None:
        blocks.append((cur, buf))
    return blocks


def split_kw(seg: str):
    """拆出人群词、差异化词、品类词。返回 (人群, 差异, 品类) 或 None。"""
    seg = seg.replace(" ", "").replace("\u3000", "")
    aud = next((a for a in AUDIENCES if seg.startswith(a)), None)
    if not aud:
        return None
    rest = seg[len(aud):]
    cat = next((c for c in CATEGORIES if rest.endswith(c)), None)
    if not cat:
        return None
    diff = rest[: -len(cat)]
    return aud, diff, cat


def main() -> int:
    if len(sys.argv) < 2:
        print("用法: python check_output.py <文案文件.txt> [--verbose]")
        return 2

    path = Path(sys.argv[1])
    if not path.exists():
        print(f"[ERROR] 文件不存在: {path}")
        return 2

    text = path.read_text(encoding="utf-8-sig")
    errors, warns, notes = [], [], []

    blocks = parse_blocks(text)
    if not blocks:
        print("[ERROR] 没解析到任何【】区块，检查输出格式")
        return 1

    scene_blocks = [b for b in blocks if b[0].startswith("场景")]
    kw_blocks = [b for b in blocks if "核心词" in b[0]]
    general_blocks = [b for b in blocks if "通用场景" in b[0]]

    # ---------- 1. 场景数量与条数 ----------
    if not (SCENE_COUNT_MIN <= len(scene_blocks) <= SCENE_COUNT_MAX):
        errors.append(f"场景数 {len(scene_blocks)} 个，应为 {SCENE_COUNT_MIN}-{SCENE_COUNT_MAX} 个")

    checked_blocks = [b for b in blocks if b[0].startswith("场景") or any(
        k in b[0] for k in ("潮流卖点", "上新与品牌"))]

    for name, lines in checked_blocks:
        body = [l for l in lines if not l.startswith(("1.", "2.")) or "｜" not in l]
        if name.startswith("场景") and not (SCENE_MIN <= len(body) <= SCENE_MAX):
            errors.append(f"【{name}】{len(body)} 条卖点，应为 {SCENE_MIN}-{SCENE_MAX} 条")

    # ---------- 2. 字数 / 3. 禁词 ----------
    for name, lines in blocks:
        if name in [n for n, _ in kw_blocks]:
            continue
        for line in lines:
            body = body_of(line)
            n = visible_len(body)
            if n == 0:
                continue
            if n < POINT_MIN:
                warns.append(f"【{name}】过短（{n} 字）：{line}")
            elif n > POINT_MAX:
                errors.append(f"【{name}】超长（{n} 字，上限 {POINT_MAX}）：{line}")

            for w in ERROR_WORDS:
                if w in line:
                    errors.append(f"【{name}】禁词「{w}」：{line}")
            for w in WARN_WORDS:
                if w in line:
                    warns.append(f"【{name}】疑似绝对化「{w}」：{line}")

            if re.search(r"[a-zA-Z]{4,}", line) and not re.search(r"T恤|UPF|clean|fit", line, re.I):
                warns.append(f"【{name}】疑似非中文卖点：{line}")

    # ---------- 4. 通用场景四类 ----------
    if not general_blocks:
        errors.append("缺少【通用场景】区块")
    else:
        joined = " ".join(l for _, lines in general_blocks for l in lines)
        for key in GENERAL_KEYS:
            if key not in joined:
                errors.append(f"【通用场景】缺少「{key}：」这一类")

    # ---------- 5. 核心词 ----------
    if not kw_blocks:
        errors.append("缺少【标题核心词】区块")
    else:
        name, lines = kw_blocks[0]
        items = []
        for line in lines:
            if not re.match(r"^\d+[.、)]", line):
                continue
            s = re.sub(r"^\d+[.、)]\s*", "", line).strip()
            items.append(s)

        if len(items) != KW_COUNT:
            errors.append(f"核心词 {len(items)} 条，应为 {KW_COUNT} 条")

        auds, diffs, bad = [], [], []
        for s in items:
            parts = re.split(r"[｜|]", s)
            if len(parts) < 2:
                bad.append(f"缺三段式：{s}")
                continue
            seg = parts[0].strip()
            got = split_kw(seg)
            if not got:
                bad.append(f"拆不出「人群+差异+品类」：{seg}")
                continue
            aud, diff, cat = got
            auds.append(aud)
            diffs.append(diff)
            n = visible_len(seg)
            if not (KW_MIN <= n <= KW_MAX):
                bad.append(f"字数 {n}（应 {KW_MIN}-{KW_MAX}）：{seg}")
            if not diff:
                bad.append(f"缺差异化词：{seg}")

        errors.extend(bad)

        if auds:
            uniq = set(auds)
            if len(uniq) > 1:
                errors.append(f"人群词不统一：{sorted(uniq)}")

        seen = {}
        for s, d in zip(items, diffs):
            if not d:
                continue
            if d in seen:
                errors.append(f"差异化词重复「{d}」：{s} / {seen[d]}")
            else:
                seen[d] = s

        notes.append(f"核心词 {len(items)} 条，人群词 {sorted(set(auds))}，差异化词 {len(set(diffs))} 个不重复")

    # ---------- 6. Markdown / 结构 ----------
    if "**" in text:
        warns.append("出现了 Markdown 加粗 **，输出格式要求不用")
    if re.search(r"^-\s", text, re.M):
        warns.append("出现了 Markdown 列表 -，输出格式要求不用")
    if re.search(r"^#+\s", text, re.M):
        warns.append("出现了 Markdown 标题 #，输出格式要求不用")

    # ---------- 输出报告 ----------
    print(f"文件: {path}")
    print(f"区块: {len(blocks)} 个｜场景: {len(scene_blocks)} 个")
    for n in notes:
        print(f"  · {n}")
    print()

    if errors:
        print(f"ERROR {len(errors)} 条")
        for e in errors:
            print(f"  ✗ {e}")
    else:
        print("ERROR 0 条")
    if warns:
        print(f"\nWARN {len(warns)} 条")
        for w in warns:
            print(f"  ! {w}")
    else:
        print("WARN 0 条")

    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
