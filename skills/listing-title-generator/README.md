# listing-title-generator

越南语电商标题生成器（Shopee / TikTok Shop 越南站）。五段结构批量出标题，配严格对齐词序的中文对照，脚本自动查结构、查重复词、拦平台违规词。

## 安装

解压到 WorkBuddy 的 skills 目录：

```
Windows:  C:\Users\<你的用户名>\.workbuddy\skills\
macOS:    ~/.workbuddy/skills/
```

装完目录应为 `skills/listing-title-generator/SKILL.md`，重启 WorkBuddy 或新开对话生效。

## 用法

```
帮我生成越南语标题，品牌 MIIUKA，女童短袖
卖点：精梳棉、罗纹领、四色可选、尺码到 160
差异化核心词：纯棉、透气、宽松、撞色领口
```

也可以直接 `/listing-title-generator`。

## 标题结构

```
主核心词（人群词 + 修饰词 + 品类词）→ MIIUKA → 修饰词 → 副核心词（修饰词 + 品类词）→ 收尾
```

| 段 | 规则 |
|---|---|
| ① 主核心词 | 只放**客观属性**：年份 / 材质 / 版型 / 厚度 / 功能 / 季节 / 场景 / 风格。不许 `không…`、`…tốt`、颜色、长场景句 |
| ② 品牌 | 固定品牌词，落第 1–34 字符（超过 34 移动端看不到），中文不翻译 |
| ③ 修饰词 | 1–2 个，不与前后段重复 |
| ④ 副核心词 | 修饰词 + 品类词，**不含人群词**，与 ① 不共实词（共用 `áo` 除外） |
| ⑤ 收尾 | 短搜索词（`size đại`、`nhanh khô`、`4 màu`），不写句子 |

其他硬规则：85–90 字符、**首字母大写**（禁全大写）、无逗号、无 emoji、NFC 编码、主核心词最多复用 3 条、副核心词必须全不同；**中文对照品牌词置最前**（中文形容词前置，越南语后置），其余段按越南语词序，且不许生造词（保型/固色/罗纹）。

输出格式：

```
<越南语标题>
<中文对照>
字符数：<数量>
```

示例（注意品牌位置：越南语第 4 段，中文最前）：

```
Bé trai 2027 cotton áo thun MIIUKA mềm mịn thời trang áo phông co giãn thoáng khí êm da
MIIUKA 男童2027新款纯棉T恤 柔软亲肤时尚潮流 T恤弹力 透气亲肤
字符数：87
```

## 校验脚本

```bash
# 推荐：四段拼装 → 自动校验 → 出交付文件
python scripts/build_titles.py rows.json --txt 交付.txt --json 校验.json

# 已有成品标题，只校验
python scripts/check_titles.py titles.json

python test_banned.py      # 违规词回归：17 例全命中
python test_structure.py   # 结构规则回归：19 例全命中
```

依赖 Python 3，无第三方库。

`rows.json`（四段拆开填，脚本自动 NFC + 首字母大写 + 拼装 + 校验）：

```json
{
  "brand": "MIIUKA",
  "category": "男士内裤",
  "crowd_words": ["nam giới", "đàn ông", "thanh niên", "người lớn"],
  "stop_tokens": ["quần", "lót", "nam"],
  "rows": [
    {"main": "Nam giới gân dọc quần lót nam", "mid": "mẫu mới 2027",
     "sub": "quần boxer cotton mềm", "tail": "êm da thoáng mát",
     "zh": "MIIUKA 男士竖纹针织内裤 2027新款 柔软纯棉平角裤 亲肤透气凉爽"}
  ]
}
```

`titles.json` 是 `--json` 的产物，字段：`brand` `crowd_words` `stop_tokens` `titles[]`（`vn`/`zh`/`tail`/`segments`）`main_keywords` `sub_keywords`。

段落字符预算（总长 85–90 时四段合计 75–80）：主核心词 26–32 / 修饰词 10–16 / 副核心词 17–22 / 收尾 10–20。`build_titles.py` 会按预算提示哪段超了、还差几个字符。

## 校验范围

| 维度 | 检查项 |
|---|---|
| 格式 | 85–90 字符、首字母大写、全大写、禁用符号/emoji、连续空格、首尾空格、NFC、关键词堆砌 |
| 结构 | 品牌位 1–34、分段拼接一致性、修饰词 ≥3、重复铺货、前 12 字符同头 |
| 主核心词 | 缺人群词/品类词、否定式、评价式 `tốt`、颜色词、场景句、长度 |
| 副核心词 | 缺修饰词/品类词、含人群词、与主核心词撞实词、跨条重复 |
| 中文对照 | 缺失、缺品牌、品牌未置最前、生造词 |
| 违规词 | 站外导流 / 绝对化 / 医疗功效 / 促销诱导，含无声调变体 |
| 卖点分布 | 同功能组（透气/弹力/柔肤/耐穿）堆 ≥3 个 → 警告 |

严重度两级：**HIGH**（封号/罚款级）直接 FAIL；**MED**（需结合类目与授权判断）只警告。

## 目录结构

```
listing-title-generator/
├── SKILL.md                              # 五段结构、词位纪律、工作流程
├── references/
│   ├── vn-lexicon.md                     # 词库、人群词池、属性池、15 条翻译陷阱、NFC
│   ├── category-profiles.md              # 类目配置：品类词/人群词/共用词根/收尾池
│   └── prohibited-words.md               # 平台违规词库（6 大类）
├── scripts/
│   ├── build_titles.py                   # 四段拼装 + 自检 + 出交付文件
│   └── check_titles.py                   # 校验脚本
├── examples/
│   └── titles_miiuka_boy_tee.json        # 8 条五段结构样例（含 segments）
├── test_banned.py                        # 违规词回归
└── test_structure.py                     # 结构规则回归
```

## 自定义

- 长度 / 品牌 / 品牌位 / 复用上限：`scripts/check_titles.py` 顶部常量（`MIN_LEN` `MAX_LEN` `BRAND` `BRAND_POS_MAX` `MAX_MAIN_REUSE`）
- 加禁词：往 `BANNED_TRAFFIC` / `BANNED_SUPERLATIVE` / `BANNED_MEDICAL` / `BANNED_PROMO` 加
- 加人群词 / 颜色词 / 场景句：`DEFAULT_CROWD_WORDS` / `COLOR_TOKENS` / `SCENE_PHRASES`，或直接在 JSON 里传 `crowd_words`
- 换类目：编辑 `references/vn-lexicon.md` 的词根表，并同步 `CATEGORY_WORDS`

## 法规依据

- 越南第 87/2026/NĐ-CP 号法令（2026-05-15 生效）：绝对化用语罚款
- 越南第 12/2026/TT-BVHTTDL 号通知（2026-07-05 生效）：佐证要求
- Shopee 越南站《禁止站外交易政策》（2025-06-16 起二次违规冻结）
- TikTok Shop《商品发布规则（东南亚）》
