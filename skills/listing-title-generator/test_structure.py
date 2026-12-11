# -*- coding: utf-8 -*-
"""结构性规则回归测试：验证主核心词/副核心词/中文对照/品牌位/大小写/NFC 的拦截是否生效。

跑法：python test_structure.py
预期：每条都报出对应问题；正常样本零误伤。
"""
import sys
import io
import unicodedata

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
sys.path.insert(0, "scripts")
from check_titles import check_one  # noqa: E402

BASE = "Bé trai 2027 cotton áo thun MIIUKA mềm mịn thời trang áo phông co giãn thoáng khí êm da"
GOOD_KW = ("bé trai 2027 cotton áo thun", "áo phông co giãn")
GOOD_ZH = "MIIUKA 男童2027新款纯棉T恤 柔软亲肤时尚潮流 T恤弹力 透气亲肤"

CASES = [
    # (名称, check_one 的 kwargs, 期望命中的关键词)
    ("主核心词-否定式", dict(vn=BASE, main_kw="bé trai không xù lông áo thun"), "否定式"),
    ("主核心词-评价式", dict(vn=BASE, main_kw="bé trai co giãn tốt áo phông"), "评价式"),
    ("主核心词-颜色", dict(vn=BASE, main_kw="bé trai màu hồng áo thun"), "颜色词"),
    ("主核心词-场景句", dict(vn=BASE, main_kw="bé trai chơi cầu trượt áo thun"), "场景句"),
    ("主核心词-缺人群词", dict(vn=BASE, main_kw="2027 cotton áo thun"), "缺人群词"),
    ("副核心词-与主核心撞实词", dict(vn=BASE, main_kw="bé trai cotton áo thun",
                              sub_kw="áo phông cotton"), "重复实词"),
    ("副核心词-含人群词", dict(vn=BASE, sub_kw="áo phông bé trai"), "含人群词"),
    ("副核心词-只有品类词", dict(vn=BASE, sub_kw="áo phông"), "没有修饰词"),
    ("中文对照-生造词", dict(vn=BASE, zh="MIIUKA 男童保型T恤 柔软亲肤"), "生造词"),
    ("中文对照-品牌未前置", dict(vn=BASE, zh="男童2027纯棉T恤 MIIUKA 柔软亲肤"), "未把品牌词"),
    ("中文对照-缺品牌", dict(vn=BASE, zh="男童2027纯棉T恤 柔软亲肤"), "缺品牌词"),
    ("中文对照-缺失", dict(vn=BASE, zh=""), "缺中文对照"),
    ("修饰词-结构计数不足",
     dict(vn="Nam giới quần lót nam MIIUKA quần boxer nam quần lót nam quần boxer nam quần lót"),
     "修饰词仅"),
    ("品牌位-超窗", dict(vn="Bé trai 2027 cotton áo thun dài tay thoáng khí MIIUKA co giãn"),
     "超过 34"),
    ("格式-首字母小写", dict(vn=BASE[0].lower() + BASE[1:]), "首字母未大写"),
    ("格式-整条全大写", dict(vn=BASE.upper()), "全大写"),
    ("格式-NFD 分解", dict(vn=unicodedata.normalize("NFD", BASE)), "NFC"),
    ("分段-拼接不一致", dict(vn=BASE, segments=["Bé trai 2027 cotton áo thun", "MIIUKA"]),
     "分段拼接"),
    ("收尾-场景句", dict(vn=BASE, tail="mặc cả ngày không hầm"), "句子成分"),
]

print("=" * 78)
print("一、结构性规则拦截（应全部命中）")
print("=" * 78)
hit = 0
for name, kwargs, expect in CASES:
    ok, n, probs, warns = check_one(**kwargs)
    msgs = probs + warns
    found = [m for m in msgs if expect in m]
    if found:
        hit += 1
        print(f"[抓到] {name}: {found[0]}")
    else:
        print(f"[漏检!] {name}: {msgs}")

print(f"\n结构规则命中：{hit}/{len(CASES)}")

print("\n" + "=" * 78)
print("二、合规样本（应零误伤）")
print("=" * 78)
ok, n, probs, warns = check_one(
    BASE, main_kw=GOOD_KW[0], sub_kw=GOOD_KW[1], zh=GOOD_ZH,
    tail="thoáng khí êm da",
    segments=["Bé trai 2027 cotton áo thun", "MIIUKA", "mềm mịn thời trang",
              "áo phông co giãn", "thoáng khí êm da"])
print(f"{'[OK]' if ok else '[误伤]'} {n} 字符 {probs} {warns}")
print(f"\n阻断级误伤数：{0 if ok else 1}/1")

sys.exit(0 if hit == len(CASES) and ok else 1)
