#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""服装上新文案自检脚本（apparel-sellpoint-core）

用法:
    python check_output.py <文案文件.txt>              # 场景版（【】区块）
    python check_output.py <文案文件.txt> --simple     # 精简版（卖点：/核心词：两段）

场景版检查项:
    1. 场景区块数 6-9 个，每个场景卖点 3-4 条
    2. 单条卖点 4-12 字（按可见字符计，不计标点）
    3. 禁词命中（绝对化 / 医疗 / 认证 / 促销）
    4. 【通用场景】四类齐全（面料 / 做工 / 版型 / 性价比）
    5. 【标题核心词】12 条、三段式、人群词同族且单个 ≤5 次、5-10 字、差异化词不重复
    6. 是否混入 Markdown 符号或非中文卖点

精简版检查项:
    1. 「卖点：」与「核心词：」两段都要有，中间空一行
    2. 卖点 4-12 字，超过 8 字给提醒（用户口径：压到 4-6 字）
    3. 禁词、核心词规则同上

退出码: 0 全部通过, 1 有 ERROR
"""

import re
import sys
import unicodedata
from pathlib import Path

SCENE_MIN, SCENE_MAX = 3, 4
POINT_MIN, POINT_MAX = 4, 12
SIMPLE_SOFT_MAX = 8
SCENE_COUNT_MIN, SCENE_COUNT_MAX = 6, 9
KW_COUNT = 12
KW_MIN, KW_MAX = 5, 10
AUDIENCE_MAX_EACH = 5

AUDIENCES = [
    "大码男装", "大码女装", "亲子款", "男大童", "中大童", "男童", "女童",
    "男装", "女装", "女士", "男士", "男款", "青年", "学生", "幼童", "宝宝", "婴儿",
    "男孩", "女孩", "儿童",
]

# 人群族：同族内允许混用，跨族禁止（防搜索端自相残杀）
AUDIENCE_FAMILY = {
    "男装": "成人男", "男士": "成人男", "男款": "成人男",
    "青年": "成人男", "大码男装": "成人男",
    "女装": "成人女", "女士": "成人女", "大码女装": "成人女",
    "男童": "童装男", "男大童": "童装男", "男孩": "童装男",
    "女童": "童装女", "女孩": "童装女",
    "中大童": "童装", "幼童": "童装", "宝宝": "童装", "婴儿": "童装", "儿童": "童装",
    "学生": "学生", "亲子款": "亲子",
}

CATEGORIES = [
    "短袖T恤", "长袖T恤", "连衣裙", "打底衫", "防晒衣", "短袖", "长袖",
    "卫衣", "套装", "短裤", "长裤", "外套", "衬衫", "T恤", "裙",
    "平角内裤", "内裤", "平角裤", "背心", "袜",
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


def check_banned(errors, warns, name, line):
    for w in ERROR_WORDS:
        if w in line:
            errors.append(f"【{name}】禁词「{w}」：{line}")
    for w in WARN_WORDS:
        if w in line:
            warns.append(f"【{name}】疑似绝对化「{w}」：{line}")
    if re.search(r"[a-zA-Z]{4,}", line) and not re.search(r"T恤|UPF|clean|fit", line, re.I):
        warns.append(f"【{name}】疑似非中文卖点：{line}")


def check_keywords(items, errors, warns, notes, need_reason=False):
    """校验 12 条核心词：条数、三段式、字数、人群词同族且单个 ≤5 次、差异化词不重复。"""
    if len(items) != KW_COUNT:
        errors.append(f"核心词 {len(items)} 条，应为 {KW_COUNT} 条")

    auds, diffs = [], []
    for s in items:
        parts = re.split(r"[｜|]", s)
        if need_reason and len(parts) < 2:
            errors.append(f"缺「｜类型｜理由」说明：{s}")
        seg = parts[0].strip()
        got = split_kw(seg)
        if not got:
            errors.append(f"拆不出「人群+差异+品类」：{seg}")
            continue
        aud, diff, _cat = got
        auds.append(aud)
        diffs.append(diff)
        n = visible_len(seg)
        if not (KW_MIN <= n <= KW_MAX):
            errors.append(f"字数 {n}（应 {KW_MIN}-{KW_MAX}）：{seg}")
        if not diff:
            errors.append(f"缺差异化词：{seg}")

    if auds:
        fams = {AUDIENCE_FAMILY.get(a, a) for a in auds}
        # 中性童装族（中大童/儿童/幼童）可与某一个性别童装族共存，男童与女童不许同现
        if len(fams - {"童装"}) > 1:
            errors.append(f"人群词跨族混用：{sorted(set(auds))}（同族可混，跨族不许）")
        if len(set(auds)) < 2 and len(auds) >= 4:
            warns.append("人群词全用同一个，建议同族内换 2-3 个词")
        for a in sorted(set(auds)):
            n_a = auds.count(a)
            if n_a > AUDIENCE_MAX_EACH:
                errors.append(f"人群词「{a}」出现 {n_a} 次，上限 {AUDIENCE_MAX_EACH} 次")

    seen = {}
    for s, d in zip(items, diffs):
        if not d:
            continue
        if d in seen:
            errors.append(f"差异化词重复「{d}」：{s} / {seen[d]}")
        else:
            seen[d] = s

    dist = "、".join(f"{a}×{auds.count(a)}" for a in sorted(set(auds)))
    notes.append(f"核心词 {len(items)} 条，人群词 {dist or '无'}，差异化词 {len(set(diffs))} 个不重复")


def check_simple(text: str) -> int:
    """精简版：卖点一段 + 空行 + 核心词一段。"""
    errors, warns, notes = [], [], []

    m_pt = re.search(r"^卖点[：:]\s*(.+)$", text, re.M)
    m_kw = re.search(r"^核心词[：:]\s*(.+)$", text, re.M)
    if not m_pt:
        errors.append("没找到「卖点：」段落")
    if not m_kw:
        errors.append("没找到「核心词：」段落")
    if m_pt and m_kw:
        if not re.search(r"\n\s*\n", text[m_pt.end(): m_kw.start()]):
            warns.append("卖点与核心词之间没有空行，复制时容易粘成一块")

    if m_pt:
        points = [p.strip() for p in re.split(r"[；;，,、]+", m_pt.group(1)) if p.strip()]
        for p in points:
            n = visible_len(p)
            if n < POINT_MIN:
                warns.append(f"卖点过短（{n} 字）：{p}")
            elif n > POINT_MAX:
                errors.append(f"卖点超长（{n} 字，上限 {POINT_MAX}）：{p}")
            elif n > SIMPLE_SOFT_MAX:
                warns.append(f"卖点偏长（{n} 字，建议 4-6 字）：{p}")
            check_banned(errors, warns, "卖点", p)
        notes.append(f"卖点 {len(points)} 条")

    if m_kw:
        items = [s.strip() for s in re.split(r"[；;，,、\s。．]+", m_kw.group(1)) if s.strip()]
        check_keywords(items, errors, warns, notes)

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


def main() -> int:
    if len(sys.argv) < 2:
        print("用法: python check_output.py <文案文件.txt> [--simple] [--verbose]")
        return 2

    path = Path(sys.argv[1])
    if not path.exists():
        print(f"[ERROR] 文件不存在: {path}")
        return 2

    text = path.read_text(encoding="utf-8-sig")
    print(f"文件: {path}")
    if "--simple" in sys.argv:
        return check_simple(text)
    return check_full(text)


def check_full(text: str) -> int:
    errors, warns, notes = [], [], []

    blocks = parse_blocks(text)
    if not blocks:
        print("[ERROR] 没解析到任何【】区块；若是精简版格式，请加 --simple")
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
        _, lines = kw_blocks[0]
        items = [re.sub(r"^\d+[.、)]\s*", "", l).strip()
                 for l in lines if re.match(r"^\d+[.、)]", l)]
        check_keywords(items, errors, warns, notes, need_reason=True)

    # ---------- 6. Markdown / 结构 ----------
    if "**" in text:
        warns.append("出现了 Markdown 加粗 **，输出格式要求不用")
    if re.search(r"^-\s", text, re.M):
        warns.append("出现了 Markdown 列表 -，输出格式要求不用")
    if re.search(r"^#+\s", text, re.M):
        warns.append("出现了 Markdown 标题 #，输出格式要求不用")

    # ---------- 输出报告 ----------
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
