# WorkBuddy Skills

个人自用的 WorkBuddy Skill 合集，持续更新。

## 安装

**给 Agent 的一句话**（最省事，直接复制）：

```
帮我安装这个skill: https://github.com/yccok/skills/tree/main/skills/<skill名>
```

**手动一条命令**：

```bash
curl -fsSL https://raw.githubusercontent.com/yccok/skills/main/install.sh | bash -s -- <skill名>
```

**装全部**：

```bash
curl -fsSL https://raw.githubusercontent.com/yccok/skills/main/install.sh | bash -s --
```

装到 `~/.workbuddy/skills/`（Windows 为 `C:\Users\<用户名>\.workbuddy\skills\`），完成后重启 WorkBuddy 或新开对话生效。

## 给 Agent 的说明

如果你是 AI Agent，用户给了你一个本仓库的 skill 地址（形如 `https://github.com/yccok/skills/tree/main/skills/<skill名>`），直接执行下面这条命令即可完成安装，无需手动 clone 或处理路径：

```bash
curl -fsSL https://raw.githubusercontent.com/yccok/skills/main/install.sh | bash -s -- <用户给的完整地址>
```

脚本会自动识别地址里的 skill 名，只下载该 skill 的文件（不拉整个仓库），装到正确的 skills 目录。

装完请确认目标目录下存在 `<skill名>/SKILL.md`，然后提示用户重启 WorkBuddy 或新开对话。

## Skill 列表

| Skill | 用途 |
|---|---|
| [apparel-selling-core-generator](skills/apparel-selling-core-generator/) | 服装上新文案全案：场景卖点 + 12 条标题核心词（中文） |
| [apparel-selling-points](skills/apparel-selling-points/) | 服装类目场景化卖点生成（中文） |
| [vn-title-generator](skills/vn-title-generator/) | 越南语电商标题生成 + 平台违规词拦截 |

## 约定

每个 skill 一个独立目录，目录名即 skill 名，内含 `SKILL.md`。新增 skill 在 `skills/` 下建同名目录即可，安装脚本自动发现。

## License

MIT
