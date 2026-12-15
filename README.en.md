# Workbenches: a business workbench ecosystem for DeepSeek Harness

> Package a prompt, skills, connectors, knowledge and starter questions into a workbench you can use right away. Once installed, a **Workbenches** entry appears in the left sidebar — open a card and start working, without wiring a data source or writing prompts from scratch first.

`dsh-apps` gives every business scenario its own isolated session environment: its own persona, its own tool set, its own starter questions. The catalog is a single JSON file — add one entry and you get one more card plus a matching agent preset.

![Workbench list](screenshots/01-app-market.png)

## What a workbench is made of

| Part | Field | Purpose |
|---|---|---|
| Prompt | `prompt` | Sets persona and conventions: conclusion first or list first, how to report missing data |
| Skills | `skills` / `skillIds` | Which existing skills this workbench uses |
| Connectors | `connectors` | Which data sources it depends on; install and authorize them separately |
| Starter questions | `modes` / `starters` | What to ask first, grouped by scenario |

The skills a workbench declares are the only ones in its system prompt. The skills themselves ship inside the package under `skills/`, ready to use on install.

To pin a skill, say in `prompt` which situation it covers; in a session you can also name it after a slash. Connectors must be installed and authorized in the plugin manager before their tools appear.

## Interface

| Workbench list | Workbench detail |
|---|---|
| ![Workbench list](screenshots/01-app-market.png) | ![Workbench detail](screenshots/02-app-detail.png) |
| **Click an entry to start a session** | **Create a new workbench** |
| ![New session](screenshots/03-app-start-session.png) | ![Create dialog](screenshots/04-app-create.png) |
| **Default state: one row of business modes** | **Opened state: the row swaps to that mode's questions** |
| ![Mode pills](screenshots/05-app-dock.png) | ![Mode questions](screenshots/06-app-questions.png) |

### The single-row dock in a session

Inside a workbench session, a one-row dock sits above the composer:

- **Default state**: one row of business modes. Click one to enter that mode.
- **Opened state**: the left side becomes a `← mode name` back button, and the right side swaps to the questions under that mode. Click a question to fill the full prompt into the composer, edit it and send.

When the row overflows it scrolls horizontally with a fade at the right edge. A mode with 5 questions and one with 25 occupy exactly the same height. The dock only renders for sessions belonging to a workbench.

### Detail page

Tabs by business; the active tab lists every scenario under that business with its questions. The header states the scale: `5 类业务 · 28 个场景 · 115 条提问`. Below it come **Configuration** (prompt, skills, connectors), **What it can do** and **Boundaries**.

Clicking any question creates a session, fills the full prompt into the composer and starts it with that workbench's agent preset.

## Bundled workbenches

| Workbench | Category | What it is for | Scenarios | Entries | Tools |
|---|---|---|---:|---:|---|
| 微盛AI企微管家 | 私域运营 | Acquisition, conversion, insight, analytics and daily operations inside WeCom | 28 | 115 | fs + skill |
| AI 创作工作台 | 内容生产 | From topic to copy to visuals, in one pass | 7 | 25 | fs + skill |
| 会话复盘 | 销售管理 | Read chat records to find buying signals, objections and risks | 8 | 30 | fs + skill |
| 运营看板 | 数据分析 | Turn numbers scattered across systems into one readable view | 6 | 22 | fs + skill + bash |

Workbench names, prompts and starter questions are written in Chinese because they target Chinese-market operators. The plugin mechanism itself is language-neutral.

### 微盛AI企微管家

**Business → scenario → question** three-level structure — 5 businesses, 28 scenarios, 115 questions, opening on 运营分析.

| Business | Scenarios | Questions |
|---|---|---:|
| 企微获客 | 活码拉新 · 找企业 · 找联系人 · 线上获客 · 拉新周报 | 21 |
| 营销转化 | 新客培育 · 老客复购 · 客户分层运营 · 客户群运营 · 营销任务规划 · 营销内容创作 | 25 |
| 客户洞察 | 客户画像 · 客户需求 · 兴趣偏好 · 客户机会 · 客群洞察 · 客户跟进 | 24 |
| 运营分析 | 运营总览 · 聊天记录分析 · 渠道效果 · 客户流失 · 群发与朋友圈 · 客户群数据 | 25 |
| 快捷操作 | 查客户 · 查客户群 · 查聊天记录 · 群发管理 · 跟进记录管理 | 20 |

Boundaries: group chat content reads group messages once the chat archive is authorized; without it you see group profile and member info. Order and deal amounts depend on whether an order system is connected. Churn is asked in two places — 客户流失 for who deleted the employee, 老客复购 for who has not bought in a long time.

### The other four

Same three-level structure, on a narrower set of businesses.

| Workbench | Businesses | Scenarios |
|---|---|---|
| AI 创作工作台 | 文案起稿 · 素材与配图 · 交付前检查 | 朋友圈 · 群发与私信 · 长文与公众号 · 配图画面 · 内容计划 · 合规与事实 · 投放前确认 |
| 会话复盘 | 复盘一个客户 · 看团队 · 找机会与风险 | 沟通全貌 · 需求与判断 · 产出跟进 · 整体沟通 · 话术质检 · 意向识别 · 风险预警 · 主题洞察 |
| 运营看板 | 经营总览 · 异常排查 · 数据交付 | 日报与周报 · 周期对比 · 异常发现 · 口径核对 · 表格整理 · 看板呈现 |

## Install

Requires DeepSeek Harness Desktop or the `web` profile, with `dsh` in the range this package declares: `>=0.2.2-rc.5 <0.3.0`. Below that range `dsh plugin add` refuses to load the bundle.

```bash
# Desktop-provided CLI
dsh plugin --profile desktop add dsh-apps

# Default web profile
dsh plugin --profile web add dsh-apps
```

For local development, symlink and register the package as a bundle:

```bash
ln -sfn /path/to/dsh-apps ~/.dsh/plugins/dsh-apps
```

```json
{
  "dsh": { "profile": { "bundles": ["...", "dsh-apps"] } },
  "dependencies": { "dsh-apps": "file:plugins/dsh-apps" }
}
```

Fully restart `dsh web` or the Desktop app after install or upgrade. Reloading the page does not reload backend plugins.

### Skill dependencies

Skills ship with the package under `skills/`, so a workbench has its skills as soon as it is installed. `skillIds` decides which of the bundled skills are loaded.

The host's own skill directories are not governed by `skillIds`: `.dsh/skills` and `.agents/skills` under the project, plus `~/.dsh/skills` and `~/.agents/skills`, are loaded whenever they exist. To control those, change the directories themselves.

| Workbench | Bundled | Install separately |
|---|---|---|
| 微盛AI企微管家 | `wecom-weisheng-scrm`, `weisheng-scrm-follow-add`, `wecom-weisheng-chat-archive` | — |
| AI 创作工作台 | `private-traffic-marketing` | `weisheng-help-center-docs` |
| 会话复盘 | `wecom-weisheng-chat-archive` | — |
| 运营看板 | `data-viz-output`, `dashboard-builder` | — |

With all of them installed the workbenches are fully capable. Missing ones are skipped: the workbench still opens and answers questions, only that part of its capability is unavailable, and the startup log names what is missing rather than failing silently.

This package only controls the skills inside its own `skills/`. The host also loads the project and user skill directories listed above; a workbench definition cannot restrict those.

## Usage

1. Click **Workbenches** in the left sidebar to see all cards.
2. Narrow the list with the search box or the category chips.
3. Open a card to see scenarios and questions by business.
4. Click an entry to start a session with the prompt pre-filled, then send.
5. In-session, keep switching angles: click a mode in that row → the row swaps to its questions → click one.
6. To add your own workbench: click **+ 创建**.

## Adding a workbench

**+ 创建** offers three entry points:

- **Fill a form**: identifier, name, group, one-line summary, persona, the tools it needs, and one or two starter questions. Saving writes `apps/custom-<id>.json` and re-runs the build; restart dsh and it shows up in the list. The form asks only for what a working workbench actually needs — skills, connectors and icons can be added later.
- **Create in a conversation**: starts a session with the prompt pre-filled. The assistant first asks who the workbench serves, what the user's first question is, and which directories or skills it needs to read, then produces a complete definition following the field constraints.
- **Paste JSON**: the panel holds a complete template; save it as a new `.json` under `apps/`, or append it to an existing catalog's `apps` array.

The form path already runs the build for you. For the other two, the last step is manual: run `npm run build`, restart dsh.

## Configuration

Default bundle config in `cordis.patch.yml`:

```yaml
- id: dsh-apps
  name: dsh-apps
  config:
    registry: apps
```

`registry` points at the catalog. Presets are generated from the same file, so re-run `npm run build` after editing it.

### Workbench definition fields

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | Unique id; preset id becomes `app-<id>` |
| `name` | yes | Card title |
| `tag` | yes | Small label on the card, more specific than `category` |
| `summary` | yes | One-line description, clamped to two lines on the card |
| `category` | no | Drives the category chips; defaults to a catch-all group |
| `order` | no | Sort order, also sets preset order (`100 + order`) |
| `featured` | no | Marks the workbench as commonly used |
| `icon` | no | lucide icon name (see `lib/icons.mjs`), defaults to `sparkle` |
| `avatar` | no | Round avatar image path, defaults to `assets/avatars-72/<id>.png` |
| `accent` | no | Theme colour, defaults to `#2468e8` |
| `persona` | yes | Persona prefix written into `@deepseek-ai/dsh-persona` |
| `prompt` | no | Prompt shown in the detail page config block; falls back to `persona` |
| `skills` | no | Skill names; business names, not internal ids |
| `skillIds` | no | Which bundled skills this workbench uses, drawn from `skills/`; an empty array means no skills |
| `connectors` | no | Connector names this workbench depends on; install and authorize them in the plugin manager |
| `cardTags` | no | The two short tags on a card, ideally four characters or fewer |
| `knowledge` | no | Extra skill directories to mount, for material the package does not carry |
| `tools` | no | Tool set: `fs` / `skill` / `bash`, defaults to `fs+skill` |
| `modes` | no | Three-level structure: business → scenario → question |
| `starters` | no | Flat entry list, each with `group` / `label` / `prompt` |
| `faqs` | no | FAQ list, each with `label` / `prompt` |
| `capabilities` | no | Items under "what it can do" |
| `limits` | no | Items under "boundaries" |

`modes` and `starters` are alternatives. With `modes`, the build flattens the three levels into `starters` carrying `mode` / `scene` ids — both forms render identically.

```json
{
  "modes": [
    {
      "id": "ops",
      "title": "运营分析",
      "icon": "chart-no-axes-column-increasing",
      "default": true,
      "scenes": [
        {
          "id": "scene_ops_1",
          "title": "运营总览",
          "questions": [
            { "label": "出一份今天的运营日报", "prompt": "the full prompt…" }
          ]
        }
      ]
    }
  ]
}
```

`icon` takes a lucide icon name, looked up in the table in `lib/icons.mjs`. To use an icon not in that table, add an entry.

## Compatibility

| Item | Notes |
|---|---|
| Host | DSH Desktop or `web` profile with `dsh.bundle.patch` support |
| Plugin shape | Dual-sided: host half `lib/index.js`, client half via `window.__ModuleLoader__` |
| Slots | `sidebar.panellist` for the nav entry, keyed `main` slot for the panel, `conversation.input.dock` for the in-session dock |
| Session creation | Needs host `uiWorkspace.startSession`; without it entry buttons only warn |
| In-session dock | Ownership is read from the session's `agentPreset` projection; sessions without an `app-` prefix get no dock |
| Presets | Agent presets must be declared statically and generated into `cordis.patch.yml` at build time |
| Data sources | Data comes through the relevant connector (e.g. Weisheng SCRM, Qixin Huiyan); install and authorize it to use it |
| Connector authorization | Done in the plugin manager. Until authorized, that connector's tools do not appear and the model says the data is unavailable |
| Adding workbenches | Form saving runs the build itself; hand-edited catalogs still need `npm run build` plus a host restart |

The plugin owns the catalog, the card UI, preset row generation and the dock. Session creation, tool execution, permissions and approvals belong to DSH Host.

## Development

Rebuild after editing a catalog, otherwise both cards and presets stay stale. `build.mjs` ships with the package, so this works right after install:

```bash
npm run build     # inline the catalog and avatars, regenerate cordis.patch.yml
```

The avatar and screenshot tasks only exist in the source repository. They need Python and Playwright, and are not published. They look up `dsh` themselves, or you can point them with `DSH_BIN`:

```bash
npm run avatars   # regenerate the four avatars (256px + 72px)
npm run shots     # generate avatars, then start dsh web and capture screenshots
```

You do not need either one to edit a catalog. Avatars are already generated; replacing `assets/avatars-72/<id>.png` is faster.

```
dsh-apps/
├── apps/                  catalogs; every .json in here counts as one
│   ├── registry.json      the four bundled workbenches
│   └── schema/            app.v1.json, the field contract
├── docs/publishing.md     how to add your own workbench
├── skills/                skills shipped with the package
├── sources/               internal export, not in the repo (gitignored)
├── assets/avatars/        source avatars, 256px
├── assets/avatars-72/     72px avatars, inlined at build time
├── lib/index.js           host half: load and validate the catalog
├── lib/client.js          client half: cards / detail / search / create panel / session dock
├── lib/icons.mjs          lucide icon path table
├── cordis.patch.yml       build output: one plugin row plus one preset row per workbench
├── scripts/               build, avatar, screenshot and verification scripts (only build.mjs ships)
└── screenshots/           interface captures
```

Everything between `@catalog:start` and `@catalog:end` in `lib/client.js` is written by the build script. To change an avatar, replace `assets/avatars-72/<id>.png` or point `avatar` at another file in the catalog.

## Security and limits

- The plugin reads and stores no credentials. Workbench definitions have no token, secret or connection-string fields.
- The catalog is static data; `persona` and `prompt` are plain text.
- Entry buttons only call the host's `startSession` to fill the input box. They do not send for you and do not run any tool automatically.
- Dock pills only replace the draft in the input box; they never trigger a send.
- `tools` can trim permissions but cannot escalate: a workbench declaring `fs+skill` gets no `bash`, and final execution still goes through the host permission chain.
- **+ 创建** only writes a `custom-<id>.json` next to the catalog; it never edits an existing catalog and never hot-loads. Cards are inlined into the client at build time — saving runs the build, but the page needs a restart to pick up the new bundle.
- Form saving goes through the host route `POST /dsh-apps/save`, which only accepts same-origin requests. Without a web environment the route is not registered and the rest of the plugin works as usual.

## License

MIT
