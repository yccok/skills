# 类目配置（category profiles）

每个类目一份配置，直接塞进 `build_titles.py` 的 rows.json。换类目**不用改脚本**。

字段说明：

| 字段 | 作用 |
|---|---|
| `category` | 交付文件标题里显示的品类名 |
| `crowd_words` | 主核心词可用的人群词，一组标题内要分化 |
| `category_words` | 品类词根（同义 2–3 个，主副核心词交替用） |
| `stop_tokens` | 主/副核心词比对时豁免的共用词根（品类必备词，如 `quần`/`lót`/`nam`） |
| `tail_pool` | 收尾短词库（真人在搜索框会敲的词） |
| `angles` | 主核心词可用的属性角度，避免 16 条撞同一角度 |

> `scripts/check_titles.py` 里已内置常见品类词与人群词；只有当新类目出现脚本不认识的品类词/共用词根时，才需要传 `stop_tokens`（或补 `CATEGORY_WORDS`）。

---

## 男童 / 女童短袖 T 恤

```json
{
  "crowd_words": ["bé gái", "con gái", "bé gái lớn", "trẻ em",
                  "bé trai", "con trai", "bé trai lớn"],
  "category_words": ["áo thun", "áo phông", "áo cộc tay", "áo tay ngắn"],
  "stop_tokens": ["áo", "thun", "phông", "cộc", "tay"],
  "tail_pool": ["size đại", "size 1-10 tuổi", "size 120-160", "4 màu", "cổ tròn",
                "cổ gân", "nhanh khô", "thấm hút mồ hôi", "bền màu", "không phai màu",
                "không xù lông", "co giãn", "form rộng", "thoáng khí", "mùa hè",
                "màu trơn", "mặc đôi chị em", "mặc lồng không phồng"],
  "angles": ["2027", "cotton", "vải gân", "form rộng", "mỏng nhẹ", "thoáng khí",
             "co giãn", "cổ tròn", "đi học", "thể thao", "mùa hè", "basic", "mềm mịn"]
}
```

注意：`cộc tay` 与 `tay ngắn` 共享 `tay`，两个核心词之间只能用一个。

---

## 男士内裤

```json
{
  "crowd_words": ["nam giới", "đàn ông", "thanh niên", "người lớn"],
  "category_words": ["quần lót nam", "quần boxer nam", "quần sịp nam"],
  "stop_tokens": ["quần", "lót", "sịp", "boxer", "nam"],
  "tail_pool": ["4 màu", "size M-3XL", "không cuộn", "không trượt", "không cọ da",
                "ngồi lâu không bí", "giặt không phai", "nhanh khô", "êm da",
                "thoáng mát", "co giãn tốt", "bền màu", "mỏng nhẹ"],
  "angles": ["gân dọc", "đũng cotton", "may phẳng", "cạp lửng", "cạp phẳng",
             "lưng dệt", "túi 3D", "mỏng nhẹ", "thoáng khí", "co giãn",
             "thể thao", "4 màu"]
}
```

注意：**平角款用 `quần boxer`，不要用 `quần sịp`**（`sịp` 在越南偏三角裤，写错会被投诉描述不符）。颜色名不进标题，`4 màu` 只表数量，色名填平台变体属性。

---

## 新增类目怎么配

1. 先定 2–3 个同义品类词（南部/北部用词差异是天然的差异化来源）。
2. 定 4 个人群词（主力 1 个 + 变体 3 个，含 1 个泛人群）。
3. 把品类词里**两个核心词无法避免共用**的词根写进 `stop_tokens`，否则会被判“重复实词”。
4. 收尾词库只收**搜索框里会出现的短词**，不收句子。
5. 属性角度凑到 12–16 个，一个角度一条标题，不够就在收尾上分化。

模板：

```json
{
  "brand": "MIIUKA",
  "category": "品类中文名",
  "crowd_words": ["主", "变体1", "变体2", "泛人群"],
  "stop_tokens": ["品类必备词根"],
  "rows": [
    {"main": "人群词 属性 品类词", "mid": "修饰词", "sub": "修饰 品类词",
     "tail": "短卖点", "zh": "MIIUKA 中文对照"}
  ]
}
```
