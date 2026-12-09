# vn-title-generator

越南语电商标题生成器（Shopee / TikTok Shop 越南站）。批量生成符合平台规则的越南语商品标题，配中文对照，自动拦截平台违规词。

## 安装

解压到 WorkBuddy 的 skills 目录：

```
Windows:  C:\Users\<你的用户名>\.workbuddy\skills\
macOS:    ~/.workbuddy/skills/
```

解压后目录结构应该是 `skills/vn-title-generator/SKILL.md`。装完重启 WorkBuddy 或新开一个对话即可生效。

## 用法

在对话里直接说：

```
帮我生成越南语标题，品牌词 MIIUKA

关键词：男童螺纹短袖、男童夏季短袖、男童百搭短袖
卖点：
纯棉透气，久穿不闷
落肩宽松，活动不受限
...
```

也可以直接调用：`/vn-title-generator`

## 输入需要什么

| 必填 | 说明 |
|---|---|
| 关键词 | 越南语或中文都行，中文会自动转越南语 |
| 商品卖点 | 材质 / 版型 / 工艺 / 场景 / 人群，越碎越好 |
| 品牌词 | 有授权的品牌名，会放在标题最前面 |

可选：热搜词（没有就说"无"）、类目。

## 产出规则

- 标题结构：品牌词 + 差异化精准关键词 + 修饰词（≥3）+ 卖点
- 长度 **85–90 字符**（越南语带声调字母算 1 字符）
- 无逗号、无 emoji、无特殊符号
- 精准关键词每条不同，卖点不重复堆叠
- 每条附中文对照（按越南真实语境意译，品牌词不翻译）
- 至少 16 条

输出格式：

```
<越南语标题>
<中文对照>
字符数：<数量>
```

## 违规词拦截

脚本会自动检测并拦截：

| 类别 | 后果 |
|---|---|
| 站外导流（`shopee` `zalo` `sđt` 网址 手机号） | Shopee 越南站第二次直接封号 |
| 绝对化用语（`tốt nhất` `số 1` `100%` `best`） | 越南《广告法》罚 1000–4000 万 VND |
| 医疗功效（`kháng khuẩn` `chữa bệnh` `slimming`） | 下架扣分 |
| 促销诱导（`sale` `giảm giá` `freeship`） | TikTok Shop 明令禁止 |
| 格式违规（emoji、特殊符号、关键词堆砌） | 降权、搜索屏蔽 |

严重度分两级：**HIGH**（封号/罚款级）直接阻断必须改；**MED**（需结合类目与授权判断）只警告。

完整词库见 `references/prohibited-words.md`。

## 目录结构

```
vn-title-generator/
├── SKILL.md                              # 规则、输出格式、工作流程
├── references/
│   ├── vn-lexicon.md                     # 越南语词库 + 10 条翻译陷阱
│   └── prohibited-words.md               # 平台违规词库（6 大类）
├── scripts/
│   └── check_titles.py                   # 校验脚本（长度/格式/违规词）
├── examples/
│   └── titles_miiuka_boy_tee.json        # 18 条男童短袖标题样例
└── test_banned.py                        # 违规词检测回归测试
```

## 单独使用校验脚本

```bash
python scripts/check_titles.py titles.json
python test_banned.py    # 回归测试：验证检出率与误伤率
```

依赖：Python 3（无第三方库）。

JSON 格式：

```json
{
  "brand": "MIIUKA",
  "titles": [{"vn": "越南语标题", "zh": "中文对照"}],
  "keywords": ["精准关键词"],
  "modifiers": ["修饰词"],
  "authorized_brands": ["MIIUKA"],
  "extra_banned": ["自定义禁词"]
}
```

## 自定义

- 改长度区间 / 品牌词 / 修饰词下限：改 `scripts/check_titles.py` 顶部的 `MIN_LEN`、`MAX_LEN`、`BRAND`、`MIN_MODIFIERS`
- 加禁词：往脚本中部对应的 `BANNED_TRAFFIC` / `BANNED_SUPERLATIVE` / `BANNED_MEDICAL` / `BANNED_PROMO` 列表加
- 换类目：编辑 `references/vn-lexicon.md` 的词根表

## 法规依据

- 越南第 87/2026/NĐ-CP 号法令（2026-05-15 生效）：绝对化用语罚款依据
- 越南第 12/2026/TT-BVHTTDL 号通知（2026-07-05 生效）：佐证要求
- Shopee 越南站《禁止站外交易政策》（2025-06-16 起二次违规冻结）
- TikTok Shop《商品发布规则（东南亚）》

平台规则持续更新，建议定期核对官方公告。
