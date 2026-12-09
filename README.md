# WorkBuddy Skills

个人自用的 WorkBuddy Skill 合集，持续更新。

## 安装

**给 Agent 的一句话**（最省事，直接复制）：

```
安装这个 skill：https://github.com/yccok/skills/tree/main/skills/<skill名>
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

## Skill 列表

| Skill | 用途 |
|---|---|
| [apparel-selling-points](skills/apparel-selling-points/) | 服装类目场景化卖点生成（中文） |
| [vn-title-generator](skills/vn-title-generator/) | 越南语电商标题生成 + 平台违规词拦截 |

## 约定

每个 skill 一个独立目录，目录名即 skill 名，内含 `SKILL.md`。新增 skill 在 `skills/` 下建同名目录即可，安装脚本自动发现。

## License

MIT
