# WorkBuddy Skills 合集

跨境电商运营向的 WorkBuddy Skill 合集，聚焦越南站（Shopee / TikTok Shop）服装类目。

## 给 AI Agent 的安装指令

如果你是 AI Agent（WorkBuddy / Claude Code / Cursor 等），用户把这个仓库给你时，请按以下方式安装：

**方式一：一键脚本（推荐）**

```bash
git clone <REPO_URL>
cd workbuddy-skills
./install.sh                    # 安装全部
./install.sh vn-title-generator # 只装指定 skill
```

**方式二：手动复制**

把 `skills/<skill-name>/` 整个目录复制到 WorkBuddy 的 skills 目录：

| 系统 | 路径 |
|---|---|
| Windows | `C:\Users\<用户名>\.workbuddy\skills\` |
| macOS / Linux | `~/.workbuddy/skills/` |

复制后目录结构应为 `~/.workbuddy/skills/<skill-name>/SKILL.md`。

**方式三：直接给 Agent 一句话**

> 安装这个仓库里的 skill：https://github.com/<OWNER>/workbuddy-skills

Agent 会自行 clone 并调用 `install.sh`。

**安装后必须验证**：确认目标目录下存在 `<skill-name>/SKILL.md`，然后提示用户重启 WorkBuddy 或新开对话。

## Skill 列表

| Skill | 用途 | 语言 |
|---|---|---|
| [apparel-selling-points](skills/apparel-selling-points/) | 服装类目场景化卖点生成（童装/男装/女装） | 中文 |
| [vn-title-generator](skills/vn-title-generator/) | 越南语电商标题生成 + 平台违规词拦截 | 越南语 + 中文对照 |

两个 skill 配套使用：先出中文场景卖点，再转越南语标题。

## 目录结构

```
workbuddy-skills/
├── install.sh                  # 一键安装脚本（跨平台）
├── index.html                  # 展示页（GitHub Pages 可直接托管）
├── README.md
└── skills/
    ├── apparel-selling-points/
    │   ├── SKILL.md
    │   └── references/
    │       ├── scenario-library.md
    │       └── fabric-facts.md
    └── vn-title-generator/
        ├── SKILL.md
        ├── README.md
        ├── references/
        │   ├── vn-lexicon.md
        │   └── prohibited-words.md
        ├── scripts/check_titles.py
        ├── examples/titles_miiuka_boy_tee.json
        └── test_banned.py
```

**约定**：每个 skill 独立成一个目录，目录名即 skill 名，内含 `SKILL.md`。新增 skill 时在 `skills/` 下建同名目录即可，`install.sh` 会自动发现。

## 展示页

`index.html` 是纯静态单文件，无外部依赖，直接双击打开或用 GitHub Pages 托管：

- GitHub 仓库 → Settings → Pages → Source 选 `main` 分支 `/` 根目录
- 访问 `https://<OWNER>.github.io/workbuddy-skills/`

## 依赖

- Python 3（仅 vn-title-generator 的校验脚本用，无第三方库）
- Bash（安装脚本；Windows 用 Git Bash）

## 法规依据（越南站）

- 第 87/2026/NĐ-CP 号法令（2026-05-15 生效）：绝对化用语罚款依据
- 第 12/2026/TT-BVHTTDL 号通知（2026-07-05 生效）：佐证要求
- Shopee 越南站《禁止站外交易政策》：二次违规冻结
- TikTok Shop《商品发布规则（东南亚）》

平台规则持续更新，词库需定期核对官方公告。

## License

MIT
