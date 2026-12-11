#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
越南语标题一键拼装 + 自检（配合 check_titles.py 使用）

把「主核心词 / 修饰词 / 副核心词 / 收尾」四段喂进来，自动完成：
  NFC 规范化 → 首字母大写 → 拼成标题 → 长度与品牌位自检 → 交付 txt

用法：
    python build_titles.py rows.json
    python build_titles.py rows.json --txt out.txt --json out.json

rows.json 格式：
{
  "brand": "MIIUKA",
  "category": "男士内裤",
  "crowd_words": ["nam giới", "đàn ông", "thanh niên", "người lớn"],
  "rows": [
    {"main": "Nam giới gân dọc quần lót nam", "mid": "mẫu mới 2027",
     "sub": "quần boxer cotton mềm", "tail": "êm da thoáng mát",
     "zh": "MIIUKA 男士竖纹针织内裤 2027新款 柔软纯棉平角裤 亲肤透气凉爽"}
  ]
}

各段字符预算（总长 85–90 时，四段合计 75–80）：
    主核心词 26–32 | 修饰词 10–16 | 副核心词 17–22 | 收尾 10–20
"""
import argparse
import json
import sys
import unicodedata

from check_titles import (BRAND_POS_MAX, MAX_LEN, MIN_LEN, check_keyword_sets,
                          check_one)

SEG_BUDGET = {"main": (26, 32), "mid": (10, 16), "sub": (17, 22), "tail": (10, 20)}


def compose(brand, main, mid, sub, tail):
    """拼装 + NFC + 首字母大写。"""
    parts = [p for p in (main, brand, mid, sub, tail) if p]
    vn = unicodedata.normalize("NFC", " ".join(parts))
    return vn[0].upper() + vn[1:]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("rows", help="rows.json")
    ap.add_argument("--txt", help="输出交付 txt 路径")
    ap.add_argument("--json", dest="json_out", help="输出校验用 JSON 路径")
    args = ap.parse_args()

    data = json.load(open(args.rows, encoding="utf-8"))
    brand = data.get("brand", "MIIUKA")
    crowd = data.get("crowd_words") or []
    stops = data.get("stop_tokens") or []
    category = data.get("category", "商品")
    rows = data["rows"]

    out = {"brand": brand, "crowd_words": crowd, "stop_tokens": stops,
           "main_keywords": [], "sub_keywords": [], "titles": []}
    all_ok = True
    warn_total = 0

    print(f"拼装 {len(rows)} 条 | 品牌 {brand} | 长度 {MIN_LEN}-{MAX_LEN} | "
          f"品牌位 <= {BRAND_POS_MAX}")
    print("-" * 78)

    for i, r in enumerate(rows, 1):
        main, mid, sub, tail = r["main"], r.get("mid", ""), r["sub"], r.get("tail", "")
        vn = compose(brand, main, mid, sub, tail)
        out["main_keywords"].append(main)
        out["sub_keywords"].append(sub)
        out["titles"].append({"vn": vn, "zh": r.get("zh", ""), "tail": tail,
                              "segments": [main, brand, mid, sub, tail]})

        n = len(vn)
        pos = vn.find(brand) + 1
        ok, _, probs, warns = check_one(
            vn, brand,
            main_kw=main, sub_kw=sub, zh=r.get("zh"),
            tail=tail or None, crowd_words=crowd or None,
            segments=[main, brand, mid, sub, tail], stop_tokens=stops or None)
        warn_total += len(warns)
        if not ok:
            all_ok = False

        # 段落预算诊断
        diag = []
        for key, val in (("main", main), ("mid", mid), ("sub", sub), ("tail", tail)):
            lo, hi = SEG_BUDGET[key]
            if val and not lo <= len(val) <= hi:
                diag.append(f"{key}={len(val)}(预算{lo}-{hi})")

        status = "OK  " if ok else "FAIL"
        print(f"[{status}] #{i:02d} {n:>3} 字符 品牌@{pos:<2} "
              f"段长 {len(main)}/{len(mid)}/{len(sub)}/{len(tail)}  {vn}")
        if r.get("zh"):
            print(f"              {r['zh']}")
        if not MIN_LEN <= n <= MAX_LEN:
            need = MIN_LEN - n if n < MIN_LEN else MAX_LEN - n
            verb = "加" if n < MIN_LEN else "减"
            print(f"              ✗ 长度不合格：需{verb} {abs(need)} 字符")
        for p in probs:
            if "长度" in p:
                continue
            print(f"              ✗ {p}")
        if diag:
            print(f"              ⚠ 段落超出预算：{', '.join(diag)}")
        for w in warns:
            print(f"              ⚠ {w}")

    kw_problems, _ = check_keyword_sets(
        out["main_keywords"], out["sub_keywords"], len(rows))
    print("-" * 78)
    for p in kw_problems:
        all_ok = False
        print(f"[FAIL] {p}")
    if not kw_problems:
        print(f"[OK  ] 主核心词 {len({k.lower() for k in out['main_keywords']})} 个不同 / "
              f"副核心词 {len(out['sub_keywords'])} 个无重复")

    if args.json_out:
        json.dump(out, open(args.json_out, "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
        print(f"校验 JSON 已写入 {args.json_out}")

    if args.txt:
        lines = [f"【{category} · 越南站标题 {len(rows)} 条（五段结构：主核心词 → {brand} → "
                 f"修饰词 → 副核心词 → 收尾）】", "", "```"]
        for t in out["titles"]:
            lines += [t["vn"], t["zh"], f"字符数：{len(t['vn'])}", ""]
        lines.append("```")
        open(args.txt, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print(f"交付文件已写入 {args.txt}")

    print("-" * 78)
    print(f"共 {len(rows)} 条 | {warn_total} 处警告")
    print("全部通过" if all_ok else "存在问题，需修正")
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
