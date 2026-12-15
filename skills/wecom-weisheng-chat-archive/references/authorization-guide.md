# 授权与连接引导

本 Skill 取数前必须有可用的微盛会话存档凭证。**鉴权按优先级自动推进：先自动（读配置/缓存 → 连接器 → 机器人上下文），全部失败后才向用户索取 APP KEY，索取话术固定**。任一来源有效即可继续；全部不可用时，必须**明确引导用户完成连接或授权，并停止取数**，不得虚构数据或抛异常栈。

## 一、鉴权优先级（从高到低自动尝试，不需要用户判断版本）

### 第 1 级：已配置的 APP KEY（读配置/缓存优先）

- 持久化配置（状态目录 `config.json` 的 `app_key`）或环境变量 `SCRM_APP_KEY` 已存在时，直接使用，省去一次兑换往返。
- `chat_archive.py` 入口会自动读取持久化配置注入环境变量（`activate_persisted_key`），无需手动设置。

### 第 2 级：WorkBuddy 连接器（weisheng-scrm）——本机默认场景

- 凭证来源：WorkBuddy 已连接的 `weisheng-scrm` 连接器（底层为云端 Claw 长连接，配置 `channels.wecom.botId`）。
- 工作原理：连接器已连接且已授权时，本 Skill 的 `scrm.py` 直接从 openclaw 通道配置读取 `botId` 并推导会话存档凭证，**用户无需手动配置 APP KEY**。
- 如何确认状态：连接器面板中 `weisheng-scrm` 显示 `connected` 即就绪；显示 `disconnected` 或授权过期则需要连接/重新授权。

### 第 3 级：企微机器人上下文自动初始化（sender_id + bot_id）

- 企微机器人场景能取得 `sender_id` 时，可一键自动初始化：

  ```bash
  SCRM_NON_INTERACTIVE=1 python3 scripts/chat_archive.py setup-context --bot-id <bot_id>
  ```

- 自动获取并持久化 APP KEY，无需用户手工输入。

### 第 4 级：全部失败后，才向用户索取 APP KEY（固定话术）

只有前三级都拿不到、且需要显式密钥时，才向用户索取。索取话术**固定、简短（一两句）、给获取路径、给一句隐私承诺**，不解释鉴权原理：

> 暂时查不了聊天记录。请把你的**微盛 APP KEY** 发给我，我重新查一次。
> 获取路径：**企业微信 → 工作台 → 企微管家 → 我的 → 我的 APP KEY**。
> 这个 KEY 只会用于本次查询的鉴权，不会泄露给其他地方，也不会出现在回复里。

收到用户发来的 KEY 后，通过标准输入配置并重试：

```bash
SCRM_NON_INTERACTIVE=1 python3 scripts/chat_archive.py set-app-key --stdin
```

配置完成后重新发起查询。

## 二、首次自检与授权流程

时间范围已明确后、读取会话前，依次运行：

```bash
python3 scripts/chat_archive.py check-env
python3 scripts/chat_archive.py check-identity
python3 scripts/chat_archive.py capabilities
```

- `check-env` 会按上面的优先级探测当前可用的凭证来源（先 APP KEY，再连接器，再机器人上下文）。任一路径可用即视为就绪。
- **只要任一来源有效**，即可跳过授权、继续 `check-identity` 与 `capabilities`。
- **所有来源都无效**时，按下面的降级引导处理，不进入取数。

## 三、降级引导话术（必须会用）

### 连接器未连接 / 未授权

> 查询会话存档需要先完成微盛 SCRM 的连接与授权。当前 `weisheng-scrm` 连接器处于未连接或未授权状态，我无法读取数据。请让管理员在 WorkBuddy 连接器管理页完成 `weisheng-scrm` 的连接与授权（凭证由管理员预配置，无需你直接提供密钥）；连接就绪后告诉我，我再重新发起查询。

### APP KEY 缺失（无可用连接器时）

> 查询会话存档需要有效的微盛 APP KEY。请在企业微信「工作台 → 企微管家 → 我的 → 我的 APP KEY」复制你的密钥，然后我通过安全方式（标准输入）帮你配置，不会把密钥写入命令、日志或回答中。配置完成后即可查询。

### 二者都不可用 / 能力不可用

> 当前环境既无可用的 `weisheng-scrm` 连接器，也未配置微盛 APP KEY，无法读取会话存档。请先完成上述任一授权方式，我再继续；在授权完成前我不会取数或给出虚构结论。

## 四、凭证安全红线

- APP KEY、access token、身份缓存与日志只保存在用户状态目录（默认 `~/.codex/state/wecom-weisheng-chat-archive`，可用 `SCRM_STATE_DIR` 覆盖），不写入可分发的 Skill 目录、分析报告或任何输出内容。
- 状态目录权限应为 `0700`，凭证及会话数据文件权限应为 `0600`。
- 绝不在命令参数、对话回答或日志中输出完整明文密钥。
- 原始消息缓存、分析产物、日志脱敏与任务结束后的处置遵循 @references/privacy-and-retention.md。

## 五、边界提醒

- 不要要求用户判断“专区版 / 密钥版 / 连接器版”；由本 Skill 根据当前可用凭证自动选择接口与字段。
- 安装、扫码授权或连接需要用户操作时，**必须停在该步骤**，不得声称“已连接成功 / 已授权”。
- 凭证有效不代表会话存档已开通或被许可读取：以 `capabilities` 实际返回的能力矩阵（`messages` / `metadata` / `conversation_ids` / `unavailable`）为准。
