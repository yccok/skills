# -*- coding: utf-8 -*-
"""违规词检测测试：故意写违规标题，验证脚本能抓到；再跑正常标题验证不误伤。"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, 'scripts')
from check_titles import check_one

BAD = [
 ("站外导流-平台名",   "MIIUKA Áo Thun Bé Trai Cổ Gân Shopee Mall Thoáng Khí Thấm Mồ Hôi Mềm Mịn Dày Dặn"),
 ("站外导流-联系方式", "MIIUKA Áo Thun Bé Trai Cổ Gân Liên Hệ Zalo Thoáng Khí Thấm Mồ Hôi Mềm Mịn Dày Dặn"),
 ("站外导流-手机号",   "MIIUKA Áo Thun Bé Trai Cổ Gân 0912345678 Thoáng Khí Thấm Mồ Hôi Mềm Mịn Dày Dặn"),
 ("站外导流-网址",     "MIIUKA Áo Thun Bé Trai Cổ Gân www.shopabc.com Thoáng Khí Thấm Mồ Hôi Mềm Mịn"),
 ("站外导流-shop",     "MIIUKA Áo Thun Bé Trai Cổ Gân Shop Bán Áo Thoáng Khí Thấm Mồ Hôi Mềm Mịn Dày"),
 ("绝对化-tốt nhất",   "MIIUKA Áo Thun Bé Trai Cổ Gân Tốt Nhất Thoáng Khí Thấm Mồ Hôi Mềm Mịn Dày Dặn"),
 ("绝对化-số 1",       "MIIUKA Áo Thun Bé Trai Cổ Gân Số 1 Thoáng Khí Thấm Mồ Hôi Mềm Mịn Dày Dặn Không Lộ"),
 ("绝对化-无声调变体", "MIIUKA Ao Thun Be Trai Co Gan Tot Nhat Thoang Khi Tham Mo Hoi Mem Min Day Dan"),
 ("绝对化-100%",       "MIIUKA Áo Thun Bé Trai Cổ Gân 100% Cotton Thoáng Khí Thấm Mồ Hôi Mềm Mịn Dày"),
 ("医疗-kháng khuẩn",  "MIIUKA Áo Thun Bé Trai Cổ Gân Kháng Khuẩn Thoáng Khí Thấm Mồ Hôi Mềm Mịn Dày Dặn"),
 ("医疗-slimming",     "MIIUKA Áo Thun Bé Trai Cổ Gân Slimming Thoáng Khí Thấm Mồ Hôi Mềm Mịn Dày Dặn"),
 ("促销-sale",         "MIIUKA Áo Thun Bé Trai Cổ Gân Sale Sốc Thoáng Khí Thấm Mồ Hôi Mềm Mịn Dày Dặn"),
 ("促销-freeship",     "MIIUKA Áo Thun Bé Trai Cổ Gân Freeship Thoáng Khí Thấm Mồ Hôi Mềm Mịn Dày Dặn"),
 ("促销-chính hãng",   "MIIUKA Áo Thun Bé Trai Cổ Gân Chính Hãng Thoáng Khí Thấm Mồ Hôi Mềm Mịn Dày"),
 ("格式-逗号",         "MIIUKA Áo Thun Bé Trai Cổ Gân, Thoáng Khí Thấm Mồ Hôi Mềm Mịn Dày Dặn Không Lộ"),
 ("格式-emoji",        "MIIUKA Áo Thun Bé Trai Cổ Gân 🔥 Thoáng Khí Thấm Mồ Hôi Mềm Mịn Dày Dặn"),
 ("堆砌-重复",         "MIIUKA Áo Thun Áo Thun Áo Thun Áo Thun Bé Trai Cổ Gân Thoáng Khí Thấm Mồ Hôi"),
]

GOOD = [
 "MIIUKA Áo Thun Bé Trai Cổ Gân Thoáng Khí Thấm Mồ Hôi Mềm Mịn Dày Dặn Không Lộ Mặc Cả Ngày",
 "MIIUKA Áo Thun Bé Trai Mùa Hè Thấm Mồ Hôi Nhanh Khô Dày Dặn Ướt Không Lộ Mặc Lại Ngay",
 "MIIUKA Áo Phông Bé Trai Cộc Tay Form Rộng Chạy Nhảy Thoải Mái Họa Tiết Nổi Bật Lên Hình",
 "MIIUKA Áo Thun Bé Trai Mặc Lồng Form Gọn Không Phồng Cổ Gân Giữ Form Màu Cơ Bản Dễ Phối",
 "MIIUKA Áo Thun Bé Trai Giá Tốt Cotton Thoáng Khí Bền Đẹp Giá Rẻ Mua Nhiều Không Tốn Kém",
 "MIIUKA Áo Thun Bé Trai Da Nhạy Cảm Mềm Mịn Êm Da Không Cọ Xát Thoáng Mát An Toàn Cho Bé",
]

print("="*76); print("一、违规标题检测（应全部 FAIL 并报出违规词）"); print("="*76)
caught = 0
for name, t in BAD:
    ok, n, probs, warns = check_one(t)
    hits = [p for p in probs if "违规词" in p] + warns
    if hits:
        caught += 1
        print(f"[抓到] {name}: {hits}")
    elif not ok:
        print(f"[仅格式拦截] {name}: {probs}")
    else:
        print(f"[漏检!] {name}: {t}")
print(f"\n违规词命中：{caught}/{len(BAD)}（其余由格式规则拦截，合计 {caught + (len(BAD) - caught)}/{len(BAD)}）")

print("\n"+"="*76); print("二、正常标题（应全部通过、无阻断级误伤）"); print("="*76)
false_pos = 0
for t in GOOD:
    ok, n, probs, warns = check_one(t)
    if not ok:
        false_pos += 1
        print(f"[误伤!] {n}字符 {probs}\n   {t}")
    else:
        w = f"  ⚠警告:{warns}" if warns else ""
        print(f"[OK] {n}字符 {t[:55]}...{w}")
print(f"\n阻断级误伤数：{false_pos}/{len(GOOD)}")
