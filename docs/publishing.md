# 接入一份自己的工作台

面向想把自己场景做成工作台、随插件一起分发的团队。照这份文档做，你的工作台会和自带的四个一样出现在左侧导航里。

## 1. 放一份清单

在 `apps/` 下新建一个 `.json`，文件名随意，内容是：

```json
{
  "$schema": "./schema/app.v1.json",
  "version": "1.0.0",
  "publisher": {
    "name": "你的团队名",
    "id": "your-team",
    "homepage": "https://example.com",
    "license": "MIT"
  },
  "apps": [
    {
      "id": "your-demo",
      "name": "你的工作台",
      "tag": "两到四个字",
      "summary": "一句话说清这个工作台做什么，八到六十字。",
      "persona": "你是……助手。先给结论再展开。取不到数据时说清楚是权限、未开通还是未采集。",
      "publisher": "your-team",
      "order": 50,
      "tools": ["fs", "skill"],
      "icon": "layout-grid",
      "accent": "#2468e8",
      "modes": [
        {
          "id": "daily",
          "title": "日常",
          "scenes": [
            {
              "id": "scene_1",
              "title": "场景名",
              "questions": [
                { "label": "点开会发出去的那句话", "prompt": "实际发给模型的完整提问，写清楚背景、口径和要什么输出。" }
              ]
            }
          ]
        }
      ]
    }
  ]
}
```

`apps/` 下的每个 `.json` 都会被读进来合并，你不必改别人的文件。

## 2. 会拦住什么

构建和加载各校验一遍，写错直接报错，不会静默失效。

| 错误 | 报错长什么样 |
|---|---|
| 字段名写错 | `不认识的字段：colour。可用字段见 apps/schema/app.v1.json` |
| 工具名写错 | `tools 里不认识的工具：network，可选：fs、skill、bash` |
| `order` 写成「第一」 | `order 必须是 1-999 的整数（现在是 "第一"）` |
| `accent` 写成「红色」 | `accent 必须是六位十六进制颜色，例如 #2468e8` |
| 图标名不存在 | `icon「rocket」不在图标表里，可选：…` |
| id 与别人撞了 | `工作台 id「scrm」重复：你的.json 与 registry.json 都定义了它` |

图标只能取这 19 个：`arrow-left`、`arrow-up-right`、`building`、`chart-column`、`chart-no-axes-column-increasing`、`chevron-down`、`layout-grid`、`message-square`、`message-square-check`、`pen-line`、`plus`、`search`、`send`、`sparkle`、`target`、`user-round`、`user-round-plus`、`user-round-search`、`users`。

## 3. 技能怎么带

技能放 `skills/<技能名>/SKILL.md`，`SKILL.md` 的 frontmatter 必须有 `name`（kebab-case）和 `description`。

工作台用 `skillIds` 声明自己要哪几个：

```json
"skillIds": ["your-skill"]
```

只有声明过的才进这个工作台的技能清单，别的不会被加载。没带技能就留空数组，工作台仍然可以用，只是没有技能。

这条只管本包 `skills/` 下的技能。运行环境自己的技能目录（项目下 `.dsh/skills`、`.agents/skills`，用户目录下 `~/.dsh/skills`、`~/.agents/skills`）由宿主统一加载，`skillIds` 约束不到。如果对方机器上这些目录有内容，工作台也会看到它们。

技能不在本包、需要用户另外装的，写 `externalSkills` 说明，它只影响详情页展示，不参与挂载：

```json
"externalSkills": [{ "id": "some-skill", "name": "某技能", "source": "某个插件" }]
```

## 4. 工具集怎么选

| 值 | 给什么能力 | 什么时候要 |
|---|---|---|
| `fs` | 读写工作区文件 | 基本都要 |
| `skill` | 调用技能 | 有 `skillIds` 就要 |
| `bash` | 执行命令 | 只在确实需要跑脚本时开 |

内容类、问答类工作台不要开 `bash`。多开一个就是多一条越权路径，没有实际需要就别开。

## 5. 自检

```bash
npm run build
```

构建会合并清单、生成 `cordis.patch.yml`，并把每个工作台的入口数和工具集打出来。有技能缺失或字段写错会在这一步报错。

改完重启 `dsh web` 或 Desktop，刷新网页不会重新加载后端插件。

界面上点「+ 创建 → 填写表单」保存时，这一步构建由插件自己跑，不用另外执行。表单只收 `id`、`name`、`tag`、`summary`、`persona`、`tools`、`starters`，存成 `~/.dsh/dsh-apps/custom-<id>.json`——**包外**，不在 `apps/` 里。要配技能、连接器、图标、多场景这些，保存后直接改那份文件再跑一次构建。

放包外是必须的：插件装在 `node_modules` 里，升级插件或者 `pnpm install --force` 都会把整个包目录换掉，写在 `apps/` 下的自建内容会被静默清空。构建脚本与运行时都会读这个目录，两处 id 都参与查重。

## 6. 字段参考

完整契约见 [`apps/schema/app.v1.json`](../apps/schema/app.v1.json)。必填只有五个：`id`、`name`、`tag`、`summary`、`persona`，入口（`modes` 或 `starters`）也必须有一份。
