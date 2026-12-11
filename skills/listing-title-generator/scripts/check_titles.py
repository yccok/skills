#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
越南语电商标题校验器 v2（Shopee / TikTok Shop 越南站）

与 v1 的区别：v1 假设「品牌词前置 + 每条关键词全不同」，实际迭代后被推翻。
v2 按现行五段结构校验，并把人工反复纠错过的规则写进脚本。

校验维度：
  A. 格式    长度 85-90、首字母大写、禁逗号/emoji/特殊符号、连续空格、首尾空格、NFC 规范化
  B. 结构    品牌词位置（1-BRAND_POS_MAX 字符内，不要求第一）、分段拼接一致性
  C. 关键词  主核心词可有限复用、副核心词必须全不同、主副核心词实词不得重叠
  D. 主核心词禁用  否定式(không/chống)、评价式(tốt)、颜色词、非搜索场景词
  E. 中文对照  必须存在、品牌置最前（中文形容词前置）、禁用生造术语（保型/固色/罗纹…）
  F. 违规词  站外导流、绝对化、医疗功效、促销诱导（含无声调变体）
  G. 卖点分布  同一功能组堆 3 个以上 → 警告

用法：
    python check_titles.py titles.json
    python check_titles.py            # 跑脚本底部内置示例

JSON 格式见 references/schema.md 或 SKILL.md。
"""

import json
import re
import sys
import unicodedata

# ================= 规则配置 =================
MIN_LEN = 85
MAX_LEN = 90

BRAND = "MIIUKA"
BRAND_POS_MIN = 1        # 品牌词最早出现的字符位（1 = 开头）
BRAND_POS_MAX = 34       # 品牌词最晚出现的字符位（移动端约显示前 30 字符）

MIN_MODIFIERS = 3         # 修饰词下限
MAX_REPEAT = 3            # 同词重复超过此数判堆砌
NFC_REQUIRED = True       # NFD 分解编码会让买家搜索匹配失败
CAPITAL_FIRST = True      # 越南语标题首字母必须大写（品牌词之外的词保持小写）

MAX_MAIN_REUSE = 3        # 同一主核心词最多复用几条（允许少量重复，利于权重集中）
MIN_DISTINCT_MAIN_RATIO = 0.5   # 主核心词去重后至少占标题数的比例

FORBIDDEN_CHARS = [",", "，", ";", "；", "、", "!", "！", "?", "？",
                   "#", "*", "~", "@", "$", "%", "&", "|", "^", "=", "+"]
CHECK_EMOJI = True
# ==========================================

# ---- 品类词 / 人群词 / 颜色词 ----
CATEGORY_WORDS = ["áo thun", "áo phông", "áo cộc tay", "áo tay ngắn",
                  "áo pull", "áo sơ mi", "áo khoác",
                  "quần lót nam", "quần sịp nam", "quần boxer nam",
                  "quần lót", "quần sịp", "quần boxer", "quần"]

DEFAULT_CROWD_WORDS = ["bé gái", "con gái", "bé gái lớn", "trẻ em",
                       "bé trai", "con trai", "bé trai lớn",
                       "nam giới", "đàn ông", "thanh niên", "người lớn",
                       "dân văn phòng"]

COLOR_TOKENS = {"màu", "hồng", "đỏ", "xanh", "vàng", "trắng", "đen", "tím",
                "cam", "nâu", "kem", "ghi", "rêu", "xám", "bạc", "be"}
# 含 'màu' 但不是颜色修饰的固定搭配：撞色领口 / 纯色（配色风格，不是色名）
COLOR_OK_PHRASES = ["phối màu", "màu trơn", "màu sắc hài hòa"]

# 场景长句：买家不会在搜索框里敲这些词，只能放收尾，不能占主核心词位
SCENE_PHRASES = ["chơi cầu trượt", "chạy nhảy", "giơ tay", "ngồi lớp",
                 "mặc cả ngày", "đạp xe", "phơi một buổi", "lên hình",
                 "bé tự mặc", "mặc đôi chị em", "anh em mặc đôi",
                 "đi nắng về", "ngồi học", "cả buổi"]

# 主核心词与副核心词比对时忽略的共用词。
# áo/quần/nam/lót/sịp/boxer 是品类词必备词根，两个核心词之间必然共用，不算重复实词。
STOP_TOKENS = {"áo", "quần", "lót", "sịp", "boxer", "nam",
               "bé", "gái", "trai", "trẻ", "em", "lớn", "con", "cho",
               "và", "có", "với"}

# 收尾里的句子成分：出现即说明写成了场景句，买家不会这样搜
SENTENCE_MARKERS = [" cả ngày", "vẫn ", "vẫn", "khi ", "không hầm", "không bết",
                    "đều ổn", "thoải mái", "không bó", "cả năm", "cả buổi"]

# 中文对照禁用生造词 / 术语（用户明确要求说人话）
ZH_BAD_TERMS = {
    "保型": "不变形",
    "固色": "不掉色",
    "罗纹": "螺纹",
    "高透气": "透气好",
    "廓形": "版型",
    "工艺感": "做工好",
}

# 同一功能组堆太多等于一个核心词位被重复占
FUNCTION_GROUPS = {
    "透气排汗": ["thoáng khí", "thoáng mát", "thấm hút mồ hôi", "thấm mồ hôi",
                 "nhanh khô", "khô thoáng", "mát mẻ"],
    "弹力": ["co giãn", "đàn hồi", "co dãn"],
    "柔软亲肤": ["mềm mịn", "mềm nhẹ", "êm da", "mượt mà"],
    "耐穿耐洗": ["bền màu", "giữ form", "không biến dạng", "chống xù lông",
                 "chắc chắn", "không phai màu"],
}

# ---- 平台违规词（越南语 + 英文变体）----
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
    {"vn": "Bé trai 2027 cotton áo thun MIIUKA mềm mịn thời trang áo phông co giãn thoáng khí êm da",
     "zh": "MIIUKA 男童2027新款纯棉T恤 柔软亲肤时尚潮流 T恤弹力 透气亲肤"},
    {"vn": "Con trai mềm mịn áo phông MIIUKA mẫu mới 2027 thời trang áo thun cotton thoáng mát dễ phối",
     "zh": "MIIUKA 男孩柔软亲肤T恤 2027新款时尚潮流 纯棉短袖T恤 凉爽百搭"},
]

MAIN_KEYWORDS = []
SUB_KEYWORDS = []
MODIFIERS = []
CROWD_WORDS = DEFAULT_CROWD_WORDS
AUTHORIZED_BRANDS = [BRAND]
EXTRA_BANNED = []


# ================= 工具函数 =================

def normalize(text):
    """统一大小写与 Unicode 形式，避免大小写差异造成误判。"""
    return unicodedata.normalize("NFC", text).lower()


def strip_accents(text):
    """去声调，用于识别绕过审核的无声调变体（如 'tot nhat'）。"""
    nfkd = unicodedata.normalize("NFD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c)).lower()


def tokens(text):
    """切词：越南语按空格/连字符切，只保留字母词。"""
    return [t for t in re.split(r"[\s\-/]+", normalize(text)) if t]


def has_phrase(text, phrase):
    """整词匹配，避免 'màu' 命中 'màu sắc' 之外的子串误伤。"""
    p = r"(?<![\w])" + re.escape(normalize(phrase)) + r"(?![\w])"
    return bool(re.search(p, normalize(text)))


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
        if has_phrase(vn_norm, w):
            hits.append((word, cat, sev))
            continue
        # 无声调变体检测
        w_flat = strip_accents(word)
        if len(w_flat) >= 4 and has_phrase(vn_flat, w_flat):
            hits.append((f"{word}（无声调变体）", cat, sev))

    for word in extra_banned:
        w = normalize(word)
        if w and w not in auth and has_phrase(vn_norm, w):
            hits.append((word, "自定义禁词", "HIGH"))

    for m in PHONE_RE.finditer(vn_norm):
        hits.append((m.group(), "站外导流（手机号）", "HIGH"))
    for m in URL_RE.finditer(vn_norm):
        hits.append((m.group(), "站外导流（网址）", "HIGH"))

    return hits


def check_stuffing(vn):
    """关键词堆砌：同词重复超过 MAX_REPEAT 次。"""
    counts = {}
    for w in tokens(vn):
        if len(w) >= 3:
            counts[w] = counts.get(w, 0) + 1
    return [(w, c) for w, c in counts.items() if c > MAX_REPEAT]


# ================= 各维度校验 =================

def check_format(vn):
    """A. 格式 + NFC。"""
    problems = []
    n = len(vn)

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

    # 首字母大写：越南语标题首字母必须大写，其余词保持小写（品牌词大写属正常）
    if CAPITAL_FIRST and vn:
        if not vn[0].isupper():
            problems.append(f"首字母未大写：{vn[:12]!r}…（应为 {vn[0].upper()}{vn[1:12]}…）")
        letters = [c for c in vn if c.isalpha()]
        if letters and all(c.isupper() for c in letters) and len(letters) > 5:
            problems.append("整条全大写，平台易判格式违规（只允许首字母与品牌词大写）")

    if NFC_REQUIRED and vn != unicodedata.normalize("NFC", vn):
        problems.append("未做 NFC 规范化（NFD 分解的 à/é 是两码点，买家搜索匹配不上）")

    for w, c in check_stuffing(vn):
        problems.append(f"关键词堆砌：{w!r} 重复 {c} 次（上限 {MAX_REPEAT}）")

    return problems


def check_brand(vn, brand, label="标题"):
    """B. 品牌词存在性与位置。位置是硬指标：超出移动端展示窗等于白放。"""
    problems = []
    if not brand:
        return problems
    if brand not in vn:
        return [f"缺品牌词 {brand}"]
    pos = vn.find(brand) + 1
    if pos < BRAND_POS_MIN:
        problems.append(f"品牌词 {brand} 在第 {pos} 字符，早于下限 {BRAND_POS_MIN}")
    elif pos > BRAND_POS_MAX:
        problems.append(f"品牌词 {brand} 在第 {pos} 字符，超过 {BRAND_POS_MAX}，"
                        f"移动端缩略图看不到")
    return problems


def check_main_keyword(kw, crowd_words):
    """D. 主核心词：人群词 + 客观属性 + 品类词。

    主核心词占搜索权重最大的位置，只允许客观属性词——
    否定式（không…）、评价式（…tốt）、颜色、长场景句都会稀释它。
    """
    problems = []
    warns = []
    k = normalize(kw)
    toks = tokens(k)

    if not any(c in k for c in CATEGORY_WORDS):
        problems.append(f"主核心词缺品类词（{'/'.join(CATEGORY_WORDS[:4])}）：{kw!r}")
    if not any(c in k for c in crowd_words):
        problems.append(f"主核心词缺人群词（{'/'.join(crowd_words[:4])}…）：{kw!r}")

    for t in toks:
        if t in ("không", "chống"):
            problems.append(f"主核心词含否定式 {t!r}，改用正向属性：{kw!r}")
        if t == "tốt":
            problems.append(f"主核心词含评价式 'tốt'（XX好），这类词放副核心词：{kw!r}")

    # 颜色检查：先摘掉「撞色领口/纯色/4 màu」这类固定搭配或规格，再找颜色词
    color_text = k
    for ok_phrase in COLOR_OK_PHRASES:
        color_text = color_text.replace(normalize(ok_phrase), " ")
    color_text = re.sub(r"\d+\s*màu", " ", color_text)   # 「4 màu」是颜色数量，不是色名
    for t in tokens(color_text):
        if t in COLOR_TOKENS:
            problems.append(f"主核心词含颜色词 {t!r}，颜色交给平台变体属性：{kw!r}")

    for phrase in SCENE_PHRASES:
        if has_phrase(k, phrase):
            problems.append(f"主核心词含场景句 {phrase!r}，没人这样搜，移到收尾：{kw!r}")

    if not 8 <= len(kw) <= 32:
        warns.append(f"主核心词长度 {len(kw)} 偏极端（建议 8-32 字符）：{kw!r}")

    return problems, warns


def check_sub_keyword(sub, main, crowd_words, stop_tokens=None):
    """C. 副核心词：修饰词 + 品类词，不得带人群词，不得与主核心词共实词。"""
    problems = []
    s = normalize(sub)
    stoks = tokens(s)
    stops = STOP_TOKENS | set(stop_tokens or [])

    if not any(c in s for c in CATEGORY_WORDS):
        problems.append(f"副核心词缺品类词：{sub!r}")

    extra = [t for t in stoks
             if len(t) >= 3 and t not in stops
             and not any(t in c for c in CATEGORY_WORDS)]
    if not extra:
        problems.append(f"副核心词只有品类词、没有修饰词，等于没扩词：{sub!r}")

    for c in crowd_words:
        if has_phrase(s, c):
            problems.append(f"副核心词含人群词 {c!r}（副核心词只放修饰+品类）：{sub!r}")

    if main:
        shared = (set(stoks) & set(tokens(main))) - stops
        if shared:
            problems.append(f"副核心词与主核心词重复实词 {sorted(shared)}，"
                            f"换品类词根或换修饰：{sub!r}")

    return problems


def check_zh(zh, vn, brand):
    """E. 中文对照：品牌前置，其余段词序对齐越南语，说人话不用术语。

    中文形容词前置、越南语形容词后置，品牌视作修饰语——
    所以中文把品牌提到最前（`MIIUKA 女童纯棉T恤`），越南语里它在第 4 段。
    这不是错位，是按各自语言习惯翻译。
    """
    problems = []
    if not zh:
        return ["缺中文对照"]
    if brand and brand not in zh:
        problems.append(f"中文对照缺品牌词 {brand}（品牌不翻译）")
    if brand and not zh.strip().startswith(brand):
        problems.append(f"中文对照未把品牌词 {brand} 放最前"
                        f"（中文形容词前置，应写成「{brand} 女童纯棉T恤…」）")
    for bad, good in ZH_BAD_TERMS.items():
        if bad in zh:
            problems.append(f"中文对照含生造词/术语「{bad}」，改成「{good}」")
    return problems


def check_tail(tail):
    """G. 收尾：短搜索词，不要长场景句。

    判据不是单纯看长度——「mềm mịn êm da thoáng khí」25 字符也合格，
    但带「cả ngày / vẫn / khi / 不闷」这种句子成分就是场景句，搜索量极低。
    """
    warns = []
    if not tail:
        return warns
    if len(tail) > 30:
        warns.append(f"收尾 {len(tail)} 字符偏长，容易变成长句：{tail!r}")
    for phrase in SCENE_PHRASES:
        if has_phrase(tail, phrase):
            warns.append(f"收尾含场景句 {phrase!r}，搜索量低，建议换短功能词：{tail!r}")
    for marker in SENTENCE_MARKERS:
        if marker in normalize(tail):
            warns.append(f"收尾带句子成分 {marker.strip()!r}，买家不会这样搜：{tail!r}")
            break
    return warns


def check_function_group(vn):
    """G. 同一功能组堆 3 个以上 = 一个核心词位被重复占用。"""
    warns = []
    for group, words in FUNCTION_GROUPS.items():
        hit = [w for w in words if has_phrase(vn, w)]
        if len(hit) >= 3:
            warns.append(f"卖点同类堆叠（{group}）：{', '.join(hit)}，实际只覆盖一个搜索词")
    return warns


def count_modifiers(vn, crowd_words, brand=None, stop_tokens=None):
    """修饰词数量：按结构统计，不依赖用户传的白名单。

    规则：去掉品类词根、人群词、品牌词、共用虚词后，剩余的实词个数。
    这样换类目（内裤 / 短袖 / 鞋）不会因为词池没更新而误报。
    """
    cat_norm = [normalize(c) for c in CATEGORY_WORDS]
    stops = STOP_TOKENS | set(stop_tokens or [])
    crowd_tokens = set()
    for c in crowd_words:
        crowd_tokens.update(tokens(c))
    brand_tokens = set(tokens(brand)) if brand else set()

    real = set()
    for t in tokens(vn):
        if len(t) < 3 or t.isdigit():
            continue
        if t in stops or t in crowd_tokens or t in brand_tokens:
            continue
        if any(t in c for c in cat_norm):
            continue
        real.add(t)
    return len(real)


def check_one(vn, brand=BRAND, modifiers=None, authorized_brands=None,
              extra_banned=None, main_kw=None, sub_kw=None, zh=None,
              tail=None, crowd_words=None, segments=None, stop_tokens=None):
    """校验单条标题，返回 (是否通过, 字符数, 阻断问题, 警告)。

    HIGH 级违规直接 FAIL；MED 级只警告，需人工结合类目与授权判断。
    """
    problems = []
    warnings = []
    authorized_brands = authorized_brands or ([brand] if brand else [])
    extra_banned = extra_banned or []
    crowd_words = crowd_words or DEFAULT_CROWD_WORDS

    problems += check_format(vn)
    problems += check_brand(vn, brand)

    # 分段拼接一致性：防止改词后各段与成品标题脱节
    if segments:
        joined = " ".join(segments)
        if normalize(joined) != normalize(vn):
            problems.append(f"分段拼接与标题不一致：{' | '.join(segments)}")

    # 修饰词按结构计数（不依赖白名单，换类目不误报）
    real_mods = count_modifiers(vn, crowd_words, brand, stop_tokens)
    if real_mods < MIN_MODIFIERS:
        problems.append(f"修饰词仅 {real_mods} 个，需 >= {MIN_MODIFIERS}")

    if main_kw:
        p, w = check_main_keyword(main_kw, crowd_words)
        problems += p
        warnings += w
    if sub_kw:
        problems += check_sub_keyword(sub_kw, main_kw, crowd_words, stop_tokens)
    if tail:
        warnings += check_tail(tail)

    warnings += check_function_group(vn)

    if zh is not None:
        problems += check_zh(zh, vn, brand)

    # 违规词按严重度分流
    for word, cat, sev in find_banned(vn, authorized_brands, extra_banned):
        msg = f"[{sev}][{cat}] 违规词：{word}"
        if sev == "HIGH":
            problems.append(msg)
        else:
            warnings.append(msg + "（需人工确认类目与授权情况）")

    return (len(problems) == 0, len(vn), problems, warnings)


def check_keyword_uniqueness(keywords):
    """v1 兼容接口：要求关键词两两不同。

    新规则下主核心词允许有限复用，批量校验请用 check_keyword_sets()。
    """
    problems = []
    seen = {}
    for kw in keywords:
        k = normalize(kw)
        if k in seen:
            problems.append(f"精准关键词重复：{kw!r} 与 {seen[k]!r}")
        else:
            seen[k] = kw
    return problems


def check_keyword_sets(main_keywords, sub_keywords, n_titles):
    """C. 主核心词允许有限复用；副核心词必须两两不同。"""
    problems = []
    warns = []

    if main_keywords:
        counts = {}
        for kw in main_keywords:
            counts[normalize(kw)] = counts.get(normalize(kw), 0) + 1
        for kw, c in counts.items():
            if c > MAX_MAIN_REUSE:
                problems.append(f"主核心词复用 {c} 次（上限 {MAX_MAIN_REUSE}）：{kw!r}")
        distinct = len(counts)
        need = max(1, int(round(n_titles * MIN_DISTINCT_MAIN_RATIO)))
        if distinct < need:
            problems.append(f"主核心词仅 {distinct} 个不同，{n_titles} 条至少要 {need} 个")
        reused = {k: c for k, c in counts.items() if c > 1}
        if reused:
            warns.append(f"主核心词有意复用：{reused}（集中权重，注意别超上限）")

    if sub_keywords:
        seen = {}
        for kw in sub_keywords:
            k = normalize(kw)
            if k in seen:
                problems.append(f"副核心词重复：{kw!r} 与 {seen[k]!r}")
            else:
                seen[k] = kw

    return problems, warns


def main():
    brand = BRAND
    titles = TITLES
    modifiers = MODIFIERS
    authorized_brands = AUTHORIZED_BRANDS
    extra_banned = EXTRA_BANNED
    main_keywords = MAIN_KEYWORDS
    sub_keywords = SUB_KEYWORDS
    crowd_words = CROWD_WORDS

    if len(sys.argv) > 1:
        with open(sys.argv[1], encoding="utf-8") as f:
            data = json.load(f)
        brand = data.get("brand", BRAND)
        titles = data["titles"]
        # 兼容 v1 的 "keywords" 字段
        main_keywords = data.get("main_keywords", data.get("keywords", []))
        sub_keywords = data.get("sub_keywords", [])
        modifiers = data.get("modifiers", [])
        authorized_brands = data.get("authorized_brands", [brand] if brand else [])
        extra_banned = data.get("extra_banned", [])
        crowd_words = data.get("crowd_words") or DEFAULT_CROWD_WORDS
        stop_tokens = data.get("stop_tokens") or []

    all_ok = True
    warn_count = 0
    high_risk = []
    brand_positions = []
    lengths = []

    print(f"规则：长度 {MIN_LEN}-{MAX_LEN} | 品牌词 {brand} 位于第 {BRAND_POS_MIN}-{BRAND_POS_MAX} 字符 "
          f"| 禁逗号/emoji | 修饰词 >= {MIN_MODIFIERS} | 违规词库 {len(ALL_BANNED)} 条")
    print("说明：HIGH 级违规直接阻断；MED 级仅警告，需人工结合类目与授权判断")
    print("-" * 78)

    for i, item in enumerate(titles, 1):
        if isinstance(item, dict):
            vn = item["vn"]
            ok, n, problems, warnings = check_one(
                vn, brand, modifiers, authorized_brands, extra_banned,
                main_kw=(main_keywords[i - 1] if i - 1 < len(main_keywords) else None),
                sub_kw=(sub_keywords[i - 1] if i - 1 < len(sub_keywords) else None),
                zh=item.get("zh"), tail=item.get("tail"),
                crowd_words=crowd_words, segments=item.get("segments"),
                stop_tokens=stop_tokens)
        else:
            vn = item
            ok, n, problems, warnings = check_one(
                vn, brand, modifiers, authorized_brands, extra_banned,
                main_kw=(main_keywords[i - 1] if i - 1 < len(main_keywords) else None),
                sub_kw=(sub_keywords[i - 1] if i - 1 < len(sub_keywords) else None),
                crowd_words=crowd_words)

        status = "OK  " if ok else "FAIL"
        if not ok:
            all_ok = False
        if any("HIGH" in p for p in problems):
            high_risk.append(i)
        if warnings:
            warn_count += len(warnings)
        lengths.append(n)
        bp = vn.find(brand) + 1 if brand and brand in vn else 0
        brand_positions.append(bp)

        print(f"[{status}] #{i:02d}  {n:>3} 字符  品牌@{bp:>2}  {vn}")
        if isinstance(item, dict) and item.get("zh"):
            print(f"              中文：{item['zh']}")
        for p in problems:
            print(f"              ✗ {p}")
        for w in warnings:
            print(f"              ⚠ {w}")

    # 跨条校验
    kw_problems, kw_warns = check_keyword_sets(
        main_keywords, sub_keywords, len(titles))
    print("-" * 78)
    for p in kw_problems:
        all_ok = False
        print(f"[FAIL] {p}")
    for w in kw_warns:
        print(f"[WARN] {w}")
    if main_keywords and not kw_problems:
        print(f"[OK  ] 主核心词 {len(main_keywords)} 条 / {len({normalize(k) for k in main_keywords})} 个不同")
    if sub_keywords and not any("副核心词重复" in p for p in kw_problems):
        print(f"[OK  ] 副核心词 {len(sub_keywords)} 个，无重复")

    # 重复铺货：整条完全相同 → 阻断；前 12 字符相同 → 警告
    normed = {}
    for i, item in enumerate(titles, 1):
        vn = item["vn"] if isinstance(item, dict) else item
        k = normalize(vn)
        if k in normed:
            all_ok = False
            print(f"[FAIL] #{i:02d} 与 #{normed[k]:02d} 标题完全相同（重复铺货）")
        else:
            normed[k] = i
    prefix = {}
    for i, item in enumerate(titles, 1):
        vn = item["vn"] if isinstance(item, dict) else item
        p = normalize(vn)[:12]
        prefix.setdefault(p, []).append(i)
    for p, idx in prefix.items():
        if len(idx) > 3:
            warn_count += 1
            print(f"[WARN] #{idx} 前 12 字符相同（{p!r}），{len(idx)} 条同头，同店易被判标题雷同")

    print("-" * 78)
    if lengths:
        print(f"统计：长度 {min(lengths)}-{max(lengths)} | 品牌位 "
              f"{min(brand_positions)}-{max(brand_positions)} | 条数 {len(titles)}")
    if brand_positions and max(brand_positions) > 30:
        over = [i + 1 for i, p in enumerate(brand_positions) if p > 30]
        print(f"⚠ 品牌位超过 30 字符的条目：{over}（移动端缩略图看不到品牌，仅影响品牌曝光）")
    if high_risk:
        print(f"⛔ 高危违规（封号/罚款级）标题序号：{', '.join(map(str, high_risk))}")
        print("   站外导流第二次即封号；绝对化用语可罚 1000-4000 万 VND。必须修改。")
    if warn_count:
        print(f"⚠ 共 {warn_count} 处警告，需人工确认后再上架。")
    print("全部通过" if all_ok else "存在问题，需修正")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
