#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
越南语电商标题校验器。

校验维度：
  A. 格式规则
     - 长度 MIN_LEN ~ MAX_LEN 字符（越南语带声调字母算 1 字符）
     - 禁止逗号等标点、禁止 emoji、禁止特殊符号、禁止连续空格
     - 品牌词必须出现且位于标题最前面
     - 修饰词数量 >= MIN_MODIFIERS
     - 精准关键词不得跨标题重复（差异化）
     - 关键词堆砌检测（同词重复 > MAX_REPEAT 次）
  B. 平台违规词（详见 references/prohibited-words.md）
     - 站外导流（Shopee 越南站两次即封号，最严重）
     - 绝对化用语（越南新广告法，罚 1000-4000 万 VND）
     - 医疗功效宣称
     - 促销诱导（TikTok Shop 明令禁止）
     - 未授权品牌词（需用户提供授权品牌白名单）

用法：
  1. 改本文件底部 TITLES / KEYWORDS / MODIFIERS 后运行：
       python check_titles.py
  2. 从外部 JSON 读取（推荐）：
       python check_titles.py titles.json

JSON 格式：
  {
    "brand": "MIIUKA",
    "titles": [{"vn": "越南语标题", "zh": "中文对照"}],
    "keywords": ["精准关键词1", ...],
    "modifiers": ["修饰词1", ...],
    "authorized_brands": ["MIIUKA"],
    "extra_banned": ["自定义禁词"]
  }
"""

import json
import re
import sys
import unicodedata

# ================= 规则配置 =================
MIN_LEN = 85
MAX_LEN = 90
BRAND = "MIIUKA"
BRAND_MUST_BE_FIRST = True
MIN_MODIFIERS = 3
MAX_REPEAT = 3                      # 同词重复超过此数判堆砌
FORBIDDEN_CHARS = [",", "，", ";", "；", "、", "!", "！", "?", "？",
                   "#", "*", "~", "@", "$", "%", "&", "|", "^", "=", "+"]
CHECK_EMOJI = True
# ==========================================

# ---- B. 平台违规词（越南语 + 英文变体）----
# 每项为 (词, 类别, 严重度)。严重度: HIGH=封号/罚款级, MED=下架扣分级

BANNED_TRAFFIC = [  # 站外导流 —— Shopee 越南站第二次即封号
    ("shopee", "站外导流", "HIGH"), ("tiktok", "站外导流", "HIGH"),
    ("tiktok shop", "站外导流", "HIGH"), ("lazada", "站外导流", "HIGH"),
    ("sendo", "站外导流", "HIGH"), ("tiki", "站外导流", "HIGH"),
    ("facebook", "站外导流", "HIGH"), ("fb", "站外导流", "HIGH"),
    ("instagram", "站外导流", "HIGH"), ("ig", "站外导流", "HIGH"),
    ("zalo", "站外导流", "HIGH"), ("viber", "站外导流", "HIGH"),
    ("whatsapp", "站外导流", "HIGH"), ("wechat", "站外导流", "HIGH"),
    ("weixin", "站外导流", "HIGH"), ("line", "站外导流", "HIGH"),
    ("sđt", "站外导流", "HIGH"), ("sdt", "站外导流", "HIGH"),
    ("số điện thoại", "站外导流", "HIGH"), ("điện thoại", "站外导流", "HIGH"),
    ("liên hệ", "站外导流", "HIGH"), ("hotline", "站外导流", "HIGH"),
    ("call", "站外导流", "HIGH"), ("http", "站外导流", "HIGH"),
    ("https", "站外导流", "HIGH"), ("www", "站外导流", "HIGH"),
    ("website", "站外导流", "HIGH"), ("trang web", "站外导流", "HIGH"),
    ("link", "站外导流", "HIGH"), ("mua ngoài", "站外导流", "HIGH"),
    ("đặt ngoài", "站外导流", "HIGH"), ("ngoài shop", "站外导流", "HIGH"),
    ("chuyển khoản trực tiếp", "站外导流", "HIGH"),
    ("thanh toán ngoài", "站外导流", "HIGH"),
    ("shop", "站外导流", "MED"), ("store", "站外导流", "MED"),
    ("cửa hàng", "站外导流", "MED"),
]

BANNED_SUPERLATIVE = [  # 绝对化用语 —— 越南新广告法罚款
    ("tốt nhất", "绝对化用语", "HIGH"), ("số 1", "绝对化用语", "HIGH"),
    ("số một", "绝对化用语", "HIGH"), ("hàng đầu", "绝对化用语", "HIGH"),
    ("độc nhất", "绝对化用语", "HIGH"), ("duy nhất", "绝对化用语", "HIGH"),
    ("tối ưu nhất", "绝对化用语", "HIGH"), ("rẻ nhất", "绝对化用语", "HIGH"),
    ("giá rẻ nhất", "绝对化用语", "HIGH"), ("đẹp nhất", "绝对化用语", "HIGH"),
    ("bền nhất", "绝对化用语", "HIGH"), ("dẫn đầu", "绝对化用语", "HIGH"),
    ("vượt trội", "绝对化用语", "HIGH"), ("hoàn hảo", "绝对化用语", "HIGH"),
    ("tuyệt vời nhất", "绝对化用语", "HIGH"), ("đỉnh nhất", "绝对化用语", "HIGH"),
    ("tốt nhất thế giới", "绝对化用语", "HIGH"), ("100%", "绝对化用语", "HIGH"),
    ("100 phần trăm", "绝对化用语", "HIGH"), ("best", "绝对化用语", "HIGH"),
    ("no.1", "绝对化用语", "HIGH"), ("no 1", "绝对化用语", "HIGH"),
    ("top 1", "绝对化用语", "HIGH"), ("guaranteed", "绝对化用语", "HIGH"),
    ("đảm bảo 100%", "绝对化用语", "HIGH"),
]

BANNED_MEDICAL = [  # 医疗功效宣称
    ("chữa bệnh", "医疗功效", "HIGH"), ("trị bệnh", "医疗功效", "HIGH"),
    ("điều trị", "医疗功效", "HIGH"), ("chống viêm", "医疗功效", "HIGH"),
    ("kháng khuẩn", "医疗功效", "HIGH"), ("diệt khuẩn", "医疗功效", "HIGH"),
    ("tiệt trùng", "医疗功效", "HIGH"), ("ngừa bệnh", "医疗功效", "HIGH"),
    ("phòng bệnh", "医疗功效", "HIGH"), ("tăng cường miễn dịch", "医疗功效", "HIGH"),
    ("chống dị ứng", "医疗功效", "MED"), ("giảm cân", "医疗功效", "HIGH"),
    ("giảm béo", "医疗功效", "HIGH"), ("slimming", "医疗功效", "HIGH"),
    ("trị mụn", "医疗功效", "HIGH"), ("trị nám", "医疗功效", "HIGH"),
    ("chống ung thư", "医疗功效", "HIGH"), ("an toàn tuyệt đối", "医疗功效", "HIGH"),
    ("không gây hại", "医疗功效", "MED"), ("thần kỳ", "医疗功效", "HIGH"),
    ("kỳ diệu", "医疗功效", "HIGH"), ("hiệu quả ngay", "医疗功效", "HIGH"),
    ("hiệu quả tức thì", "医疗功效", "HIGH"), ("chống tia uv", "医疗功效", "MED"),
    ("chống nắng", "医疗功效", "MED"),
]

BANNED_PROMO = [  # 促销诱导 —— TikTok Shop 明令禁止
    ("sale", "促销诱导", "HIGH"), ("giảm giá", "促销诱导", "HIGH"),
    ("khuyến mãi", "促销诱导", "HIGH"), ("khuyến mãi sốc", "促销诱导", "HIGH"),
    ("freeship", "促销诱导", "HIGH"), ("free ship", "促销诱导", "HIGH"),
    ("miễn phí vận chuyển", "促销诱导", "HIGH"), ("quà tặng", "促销诱导", "MED"),
    ("free gift", "促销诱导", "MED"), ("voucher", "促销诱导", "HIGH"),
    ("mã giảm giá", "促销诱导", "HIGH"), ("coupon", "促销诱导", "HIGH"),
    ("flash sale", "促销诱导", "HIGH"), ("deal sốc", "促销诱导", "HIGH"),
    ("giá sốc", "促销诱导", "HIGH"), ("click here", "促销诱导", "HIGH"),
    ("bấm vào đây", "促销诱导", "HIGH"), ("xem ngay", "促销诱导", "MED"),
    ("mua ngay", "促销诱导", "MED"), ("hàng hot", "促销诱导", "HIGH"),
    ("bán chạy", "促销诱导", "HIGH"), ("bán chạy nhất", "促销诱导", "HIGH"),
    ("hot trend", "促销诱导", "HIGH"), ("giá rẻ", "促销诱导", "MED"),
    ("siêu rẻ", "促销诱导", "MED"), ("rẻ bất ngờ", "促销诱导", "MED"),
    ("chính hãng", "促销诱导", "MED"), ("hàng chính hãng", "促销诱导", "MED"),
    ("cam kết", "促销诱导", "MED"), ("đảm bảo", "促销诱导", "MED"),
    ("hoàn tiền", "促销诱导", "HIGH"), ("bảo hành", "促销诱导", "MED"),
    ("off", "促销诱导", "MED"),
]

ALL_BANNED = (BANNED_TRAFFIC + BANNED_SUPERLATIVE
              + BANNED_MEDICAL + BANNED_PROMO)

# 越南手机号段（站外导流识别）
PHONE_RE = re.compile(r"\b0[35789]\d{8}\b")
# 网址识别
URL_RE = re.compile(r"\b(?:https?://|www\.|\S+\.(?:com|vn|net|org|io)\b)", re.I)
# emoji 范围
EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\U0001F1E6-\U0001F1FF"
    "\U00002600-\U000027BF"
    "\U0001F900-\U0001F9FF"
    "\U00002190-\U000021FF"
    "]+"
)

# 内置示例数据（实际使用时替换，或改用 JSON 输入）
TITLES = [
    {"vn": "MIIUKA Áo Thun Bé Trai Cổ Gân Thoáng Khí Thấm Mồ Hôi Mềm Mịn Dày Dặn Không Lộ Mặc Cả Ngày",
     "zh": "MIIUKA 罗纹领男童短袖 透气吸汗 柔软亲肤 面料厚实不透 穿一整天都不闷"},
    {"vn": "MIIUKA Áo Thun Bé Trai Mùa Hè Thấm Mồ Hôi Nhanh Khô Dày Dặn Ướt Không Lộ Mặc Lại Ngay",
     "zh": "MIIUKA 夏季男童短袖 吸汗快干 面料厚实出汗也不透 洗完马上能再穿"},
]

KEYWORDS = []
MODIFIERS = []
AUTHORIZED_BRANDS = [BRAND]
EXTRA_BANNED = []


def normalize(text):
    """统一大小写与 Unicode 形式，避免大小写差异造成误判。"""
    return unicodedata.normalize("NFC", text).lower()


def strip_accents(text):
    """去声调，用于识别绕过审核的无声调变体（如 'tot nhat'）。"""
    nfkd = unicodedata.normalize("NFD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c)).lower()


def find_banned(vn, authorized_brands, extra_banned):
    """检测违规词，返回 [(命中词, 类别, 严重度)]。用词边界匹配避免误伤。"""
    hits = []
    vn_norm = normalize(vn)
    vn_flat = strip_accents(vn)
    auth = {normalize(b) for b in authorized_brands}

    for word, cat, sev in ALL_BANNED:
        w = normalize(word)
        if w in auth:
            continue
        # 词边界匹配：越南语词由字母、空格、连字符组成
        pattern = r"(?<![\w])" + re.escape(w) + r"(?![\w])"
        if re.search(pattern, vn_norm):
            hits.append((word, cat, sev))
            continue
        # 无声调变体检测
        w_flat = strip_accents(word)
        if len(w_flat) >= 4 and re.search(r"(?<![\w])" + re.escape(w_flat) + r"(?![\w])", vn_flat):
            hits.append((f"{word}（无声调变体）", cat, sev))

    for word in extra_banned:
        w = normalize(word)
        if w and w not in auth and re.search(r"(?<![\w])" + re.escape(w) + r"(?![\w])", vn_norm):
            hits.append((word, "自定义禁词", "HIGH"))

    # 越南手机号
    for m in PHONE_RE.finditer(vn_norm):
        hits.append((m.group(), "站外导流（手机号）", "HIGH"))
    # 网址
    for m in URL_RE.finditer(vn_norm):
        hits.append((m.group(), "站外导流（网址）", "HIGH"))

    return hits


def check_stuffing(vn):
    """关键词堆砌：同词重复超过 MAX_REPEAT 次。"""
    words = [w for w in re.split(r"[\s\-]+", normalize(vn)) if len(w) >= 3]
    counts = {}
    for w in words:
        counts[w] = counts.get(w, 0) + 1
    return [(w, c) for w, c in counts.items() if c > MAX_REPEAT]


def check_one(vn, brand=BRAND, modifiers=None, authorized_brands=None, extra_banned=None):
    """校验单条标题，返回 (是否通过, 字符数, 阻断问题列表, 警告列表)。

    严重度 HIGH = 封号/罚款级，直接判定 FAIL，必须改。
    严重度 MED  = 需人工结合类目与授权判断，只警告不阻断。
    """
    problems = []
    warnings = []
    n = len(vn)
    authorized_brands = authorized_brands or AUTHORIZED_BRANDS
    extra_banned = extra_banned or []

    # --- A. 格式（全部为阻断级）---
    if n < MIN_LEN:
        problems.append(f"长度 {n}，短了 {MIN_LEN - n} 字符")
    elif n > MAX_LEN:
        problems.append(f"长度 {n}，超了 {n - MAX_LEN} 字符")

    for ch in FORBIDDEN_CHARS:
        if ch in vn:
            problems.append(f"含禁用符号 {ch!r}")

    if CHECK_EMOJI and EMOJI_RE.search(vn):
        problems.append("含 emoji/表情符号")

    if "  " in vn:
        problems.append("存在连续多空格")
    if vn != vn.strip():
        problems.append("首尾有空格")

    if brand:
        if brand not in vn:
            problems.append(f"缺品牌词 {brand}")
        elif BRAND_MUST_BE_FIRST and not vn.strip().startswith(brand):
            problems.append(f"品牌词 {brand} 不在标题最前面")

    if modifiers:
        vn_norm = normalize(vn)
        hit = sum(1 for m in modifiers if normalize(m) in vn_norm)
        if hit < MIN_MODIFIERS:
            problems.append(f"修饰词仅 {hit} 个，需 >= {MIN_MODIFIERS}")

    for w, c in check_stuffing(vn):
        problems.append(f"关键词堆砌：{w!r} 重复 {c} 次（上限 {MAX_REPEAT}）")

    # --- B. 违规词（按严重度分流）---
    banned_hits = find_banned(vn, authorized_brands, extra_banned)
    for word, cat, sev in banned_hits:
        msg = f"[{sev}][{cat}] 违规词：{word}"
        if sev == "HIGH":
            problems.append(msg)
        else:
            warnings.append(msg + "（需人工确认类目与授权情况）")

    return (len(problems) == 0, n, problems, warnings)


def check_keyword_uniqueness(keywords):
    """精准关键词必须两两不同。"""
    problems = []
    seen = {}
    for kw in keywords:
        k = normalize(kw)
        if k in seen:
            problems.append(f"精准关键词重复：{kw!r} 与 {seen[k]!r}")
        else:
            seen[k] = kw
    return problems


def main():
    brand = BRAND
    titles = TITLES
    keywords = KEYWORDS
    modifiers = MODIFIERS
    authorized_brands = AUTHORIZED_BRANDS
    extra_banned = EXTRA_BANNED

    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            data = json.load(f)
        brand = data.get("brand", BRAND)
        titles = data["titles"]
        keywords = data.get("keywords", [])
        modifiers = data.get("modifiers", [])
        authorized_brands = data.get("authorized_brands", [brand] if brand else [])
        extra_banned = data.get("extra_banned", [])

    all_ok = True
    warn_count = 0
    high_risk = []
    print(f"规则：长度 {MIN_LEN}-{MAX_LEN} | 品牌词 {brand} 前置 | 禁用逗号/emoji/特殊符号 "
          f"| 修饰词 >= {MIN_MODIFIERS} | 违规词库 {len(ALL_BANNED)} 条")
    print(f"说明：HIGH 级违规直接阻断；MED 级仅警告，需人工结合类目与授权判断")
    print("-" * 76)

    for i, item in enumerate(titles, 1):
        vn = item["vn"] if isinstance(item, dict) else item
        ok, n, problems, warnings = check_one(
            vn, brand, modifiers, authorized_brands, extra_banned)
        status = "OK  " if ok else "FAIL"
        if not ok:
            all_ok = False
        if any("HIGH" in p for p in problems):
            high_risk.append(i)
        if warnings:
            warn_count += len(warnings)
        print(f"[{status}] #{i:02d}  {n:>3} 字符  {vn}")
        if isinstance(item, dict) and "zh" in item:
            print(f"              中文：{item['zh']}")
        for p in problems:
            print(f"              ✗ {p}")
        for w in warnings:
            print(f"              ⚠ {w}")

    if keywords:
        kw_problems = check_keyword_uniqueness(keywords)
        print("-" * 76)
        if kw_problems:
            all_ok = False
            for p in kw_problems:
                print(f"[FAIL] {p}")
        else:
            print(f"[OK  ] 精准关键词 {len(keywords)} 个，无重复")

    print("-" * 76)
    if high_risk:
        print(f"⛔ 高危违规（封号/罚款级）标题序号：{', '.join(map(str, high_risk))}")
        print("   站外导流第二次即封号；绝对化用语可罚 1000-4000 万 VND。必须修改。")
    if warn_count:
        print(f"⚠ 共 {warn_count} 处 MED 级警告，需人工确认后再上架。")
    print("全部通过" if all_ok else "存在问题，需修正")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
