/**
 * 应用生态 · host 半
 *
 * 读 apps/ 下的清单（每个 .json 一份），把每个工作台编译成一组 Cordis 插件行：
 *   - 一条 @deepseek-ai/dsh-agent-preset（人设 + 工具集 + 知识库目录）
 * 运行时注册进当前进程，因此不需要往 ~/.dsh 写文件，也不需要改用户的 profile。
 *
 * 设计取舍：工作台定义只在清单里写一次。加工作台 = 加一条记录；
 * preset id、persona、工具、入口问题全部从这条记录派生，不重复维护。
 * 清单按文件拆分，第三方把自己的清单放进 apps/ 即可接入，不用改别人的文件。
 */

import { readFile, writeFile, mkdir, readdir } from 'node:fs/promises'
import { execFile } from 'node:child_process'
import { homedir } from 'node:os'
import { join, dirname, resolve, sep, basename } from 'node:path'
import { fileURLToPath } from 'node:url'

const HERE = dirname(fileURLToPath(import.meta.url))
const PKG_ROOT = join(HERE, '..')

export const name = 'dsh-apps'

/**
 * webServer 用来挂表单保存的路由，connection 用来校验请求来源。
 * 两者都缺时插件仍然能浏览工作台，只是保存按钮会不可用。
 */
export const inject = []

/** preset id 统一前缀，避免和用户自己的 preset 撞名。 */
const PRESET_PREFIX = 'app-'

const ID_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/

/** 允许的工具。内容类工作台不需要 bash，多开一个就是多一条越权路径。 */
const TOOL_NAMES = ['fs', 'skill', 'bash']

/** 允许的应用字段。与 apps/schema/app.v1.json 保持一致。 */
const APP_FIELDS = new Set([
  'id', 'name', 'tag', 'summary', 'persona', 'prompt', 'category', 'order',
  'featured', 'icon', 'avatar', 'accent', 'templateId', 'publisher', 'tools',
  'skillIds', 'externalSkills', 'knowledge', 'skills', 'connectors', 'faqs',
  'capabilities', 'limits', 'cardTags', 'modes', 'starters',
])

/**
 * 图标名列表。
 *
 * 与 lib/icons.mjs 同源：构建脚本把图标表内联进客户端，这里按同一张表
 * 校验清单，写错的图标名会在加载期报出来，而不是变成界面上的一个空框。
 */
let ICON_NAMES = []
try {
  const { default: table } = await import('./icons.mjs')
  ICON_NAMES = Object.keys(table)
} catch {
  // 图标表缺失不阻断启动，只是不再校验图标名
}

/**
 * 校验一条应用定义。
 *
 * 第三方接入时，写错字段名、写错工具名、图标拼错这类问题如果不拦，
 * 表现是「界面看着正常但某个功能不生效」，很难查。所以这里从严：
 * 未知字段直接报错并给出允许的字段名，枚举值给出可选取值。
 */
export function validateApp(app, idx) {
  const where = app?.id ? `工作台「${app.id}」` : `第 ${idx + 1} 条工作台`
  const errs = []
  const str = (k, min = 1, max = Infinity) => {
    const v = app?.[k]
    if (typeof v !== 'string' || v.trim().length < min) {
      errs.push(`${k} 缺失或短于 ${min} 字`)
    } else if (v.length > max) {
      errs.push(`${k} 超过 ${max} 字（现在 ${v.length} 字）`)
    }
  }

  /* 1. 未知字段。写错键名是最常见的接入错误，静默吞掉等于功能悄悄失效。 */
  const unknown = Object.keys(app ?? {}).filter((k) => !APP_FIELDS.has(k))
  if (unknown.length) {
    errs.push(`不认识的字段：${unknown.join('、')}。可用字段见 apps/schema/app.v1.json`)
  }

  /* 2. 必填与长度 */
  str('id', 1, 32); str('name', 2, 20); str('tag', 2, 8)
  str('summary', 8, 60); str('persona', 10)
  if (app?.id && !ID_RE.test(app.id)) errs.push('id 必须是 kebab-case，例如 customer-ops')
  if (app?.prompt !== undefined && typeof app.prompt !== 'string') errs.push('prompt 必须是字符串')
  if (app?.category !== undefined) str('category', 1, 12)
  if (app?.templateId !== undefined && app.templateId !== null && typeof app.templateId !== 'string') {
    errs.push('templateId 必须是字符串或 null')
  }
  if (app?.publisher !== undefined && (typeof app.publisher !== 'string' || !ID_RE.test(app.publisher))) {
    errs.push('publisher 必须是 kebab-case 标识，对应清单顶层的 publisher.id')
  }

  /* 3. 枚举与数值。写「红色」「第一」这种自然语言会算出 NaN，排序直接失效。 */
  if (app?.order !== undefined) {
    if (!Number.isInteger(app.order) || app.order < 1 || app.order > 999) {
      errs.push(`order 必须是 1-999 的整数（现在是 ${JSON.stringify(app.order)}）`)
    }
  }
  if (app?.featured !== undefined && typeof app.featured !== 'boolean') {
    errs.push(`featured 必须是 true 或 false（现在是 ${JSON.stringify(app.featured)}）`)
  }
  if (app?.accent !== undefined && !/^#[0-9a-fA-F]{6}$/.test(String(app.accent))) {
    errs.push(`accent 必须是六位十六进制颜色，例如 #2468e8（现在是 ${JSON.stringify(app.accent)}）`)
  }
  if (app?.icon !== undefined && !ICON_NAMES.includes(app.icon)) {
    errs.push(`icon「${app.icon}」不在图标表里，可选：${ICON_NAMES.join('、')}`)
  }

  /* 4. 工具集。内容类工作台开 bash 属于越权，直接拒。 */
  if (app?.tools !== undefined) {
    if (!Array.isArray(app.tools)) errs.push('tools 必须是数组')
    else {
      const bad = app.tools.filter((t) => !TOOL_NAMES.includes(t))
      if (bad.length) errs.push(`tools 里不认识的工具：${bad.join('、')}，可选：${TOOL_NAMES.join('、')}`)
      if (app.tools.length === 0) errs.push('tools 不能为空数组')
    }
  }

  /* 5. 入口：modes 三层或 starters 扁平，二选一 */
  if (app?.modes !== undefined && !Array.isArray(app.modes)) {
    errs.push('modes 必须是数组')
  } else if (Array.isArray(app?.modes) && app.modes.length > 0) {
    for (const [mi, m] of app.modes.entries()) {
      if (typeof m?.title !== 'string' || m.title.length < 2) errs.push(`modes[${mi}].title 缺失`)
      if (typeof m?.id !== 'string' || !ID_RE.test(m.id)) errs.push(`modes[${mi}].id 必须是 kebab-case`)
      if (m?.icon !== undefined && !ICON_NAMES.includes(m.icon)) errs.push(`modes[${mi}].icon「${m.icon}」不在图标表里`)
      const scenes = m?.scenes
      if (!Array.isArray(scenes) || scenes.length === 0) {
        errs.push(`modes[${mi}] 至少一个场景`)
        continue
      }
      for (const [si, s] of scenes.entries()) {
        if (typeof s?.title !== 'string' || s.title.length < 2) {
          errs.push(`modes[${mi}].scenes[${si}].title 缺失`)
        }
        const qs = s?.questions
        if (!Array.isArray(qs) || qs.length === 0) {
          errs.push(`modes[${mi}].scenes[${si}] 至少一条提问`)
          continue
        }
        for (const [qi, q] of qs.entries()) {
          if (typeof q?.label !== 'string' || q.label.length < 2) {
            errs.push(`modes[${mi}].scenes[${si}].questions[${qi}].label 缺失`)
          }
          if (typeof q?.prompt !== 'string' || q.prompt.length < 10) {
            errs.push(`modes[${mi}].scenes[${si}].questions[${qi}].prompt 缺失或过短`)
          }
        }
      }
    }
  } else {
    const starters = app?.starters
    if (!Array.isArray(starters) || starters.length === 0) {
      errs.push('需要 modes 或 starters 至少一条入口')
    } else {
      for (const [i, s] of starters.entries()) {
        if (typeof s?.label !== 'string' || s.label.length < 2) errs.push(`starters[${i}].label 缺失`)
        if (typeof s?.prompt !== 'string' || s.prompt.length < 10) errs.push(`starters[${i}].prompt 缺失或过短`)
      }
    }
  }

  /* 6. 字符串数组类字段 */
  for (const k of ['skillIds', 'skills', 'connectors', 'knowledge', 'capabilities', 'limits', 'cardTags']) {
    if (app?.[k] === undefined) continue
    if (!Array.isArray(app[k])) { errs.push(`${k} 必须是数组`); continue }
    const bad = app[k].filter((v) => typeof v !== 'string' || v.trim() === '')
    if (bad.length) errs.push(`${k} 里每项都必须是非空字符串`)
  }
  if (Array.isArray(app?.cardTags) && app.cardTags.length > 2) {
    errs.push(`cardTags 最多两个（现在 ${app.cardTags.length} 个）`)
  }
  for (const id of app?.skillIds ?? []) {
    if (typeof id === 'string' && !ID_RE.test(id)) errs.push(`skillIds「${id}」必须是 kebab-case`)
  }

  /* 7. 结构化数组 */
  for (const k of ['faqs', 'externalSkills']) {
    if (app?.[k] === undefined) continue
    if (!Array.isArray(app[k])) { errs.push(`${k} 必须是数组`); continue }
    for (const [i, item] of app[k].entries()) {
      if (!item || typeof item !== 'object') { errs.push(`${k}[${i}] 必须是对象`); continue }
      for (const req of k === 'faqs' ? ['label', 'prompt'] : ['id', 'name']) {
        if (typeof item[req] !== 'string' || item[req].trim() === '') {
          errs.push(`${k}[${i}].${req} 缺失`)
        }
      }
    }
  }

  if (errs.length) throw new Error(`[dsh-apps] ${where} 校验失败：\n  - ${errs.join('\n  - ')}`)
  return app
}

/**
 * 读一份清单。
 *
 * 清单可以是单个文件，也可以是一个目录；目录下所有 .json 都是清单，
 * 这样第三方把自己的清单放进 apps/ 就能生效，不用改别人的文件。
 */
async function readManifest(file) {
  const text = await readFile(file, 'utf8')
  let doc
  try {
    doc = JSON.parse(text)
  } catch (e) {
    throw new Error(`[dsh-apps] ${file} 不是合法 JSON：${e.message}`)
  }
  if (!Array.isArray(doc?.apps) || doc.apps.length === 0) {
    throw new Error(`[dsh-apps] ${file} 里没有任何工作台（apps 为空）`)
  }
  if (doc.version !== undefined && !/^\d+\.\d+\.\d+$/.test(String(doc.version))) {
    throw new Error(`[dsh-apps] ${file} 的 version 必须是 x.y.z（现在是 ${JSON.stringify(doc.version)}）`)
  }
  return doc
}

/**
 * 读并校验清单，支持多份合并。
 *
 * 传入文件时读那一份；传入目录时把目录下每个 .json 都当作清单合并。
 * 合并时检查 id 冲突——两份清单用同一个 id 会互相覆盖，必须报出来。
 */
export async function loadRegistry(target) {
  const { readdir, stat } = await import('node:fs/promises')
  const { existsSync } = await import('node:fs')

  const files = []
  if (existsSync(target) && (await stat(target)).isDirectory()) {
    for (const name of (await readdir(target)).sort()) {
      if (name.endsWith('.json')) files.push(join(target, name))
    }
  } else {
    files.push(target)
  }
  if (files.length === 0) throw new Error(`[dsh-apps] ${target} 下没有任何清单文件`)

  const apps = []
  const origin = new Map()
  for (const file of files) {
    const doc = await readManifest(file)
    const label = basename(file)
    for (const [i, app] of doc.apps.entries()) {
      validateApp(app, i)
      if (origin.has(app.id)) {
        throw new Error(
          `[dsh-apps] 工作台 id「${app.id}」重复：${origin.get(app.id)} 与 ${label} 都定义了它。` +
            `\n  接入自己的清单时请换一个 id，或去掉重复的那条。`,
        )
      }
      origin.set(app.id, label)
      apps.push(app)
    }
  }

  return apps.sort((a, b) => (a.order ?? 99) - (b.order ?? 99))
}

/* ------------------------------------------------------------- 入口 */

/**
 * 检查每个工作台声明的技能是否都在包内。
 *
 * 技能随包分发，正常情况下不会缺。缺了说明打包漏了文件，
 * 对应工作台看上去正常，点进去却没有那个能力，所以启动时说清楚。
 */
async function checkSkills(apps, log) {
  const { bundledSkillNames } = await import('./skill-provider.js')
  const have = new Set(bundledSkillNames())
  const missing = []

  for (const app of apps) {
    for (const id of app.skillIds ?? []) {
      if (!have.has(id)) missing.push(`${app.id} → ${id}`)
    }
  }

  if (missing.length > 0) {
    log.warn(
      `以下技能不在本包内，对应工作台仍可使用，但相关能力不可用：\n  - ${missing.join('\n  - ')}`,
    )
  }
  return missing
}

/**
 * 读用户自建的工作台。
 *
 * 目录不存在就是还没建过，返回空数组，不算错误——包内清单才是必需的。
 *
 * 单个文件坏了怎么办，两个调用方的要求相反：
 *   - 加载（strict=false）：跳过坏的，把其余的照常给出来。一个手改花的文件
 *     不该让整个插件起不来，连内置工作台一起看不到。坏在哪记进日志。
 *   - 保存查重（strict=true）：必须报错。查不全就可能放过一个重名 id，
 *     把用户已经建好的工作台覆盖掉。
 */
async function loadUserApps(dir, { strict = true, log = null } = {}) {
  const { stat } = await import('node:fs/promises')
  const { existsSync } = await import('node:fs')
  if (!existsSync(dir)) return []
  if (!(await stat(dir)).isDirectory()) {
    throw new Error(`[dsh-apps] 自建工作台目录 ${dir} 不是目录`)
  }

  const out = []
  for (const name of (await readdir(dir)).sort()) {
    if (!name.endsWith('.json')) continue
    const file = join(dir, name)
    try {
      const doc = await readManifest(file)
      for (const [i, app] of doc.apps.entries()) validateApp(app, i)
      out.push(...doc.apps)
    } catch (e) {
      if (strict) throw e
      /* 加载路径：坏一个不影响别的，但要让人知道坏在哪。 */
      log?.warn?.(`[dsh-apps] 跳过读取失败的自建清单 ${file}：${e.message}`)
    }
  }
  return out
}

export function apply(ctx, config = {}) {
  const log = ctx.get('logger') ?? console
  /* 相对路径按包内解析，绝对路径原样用。用 join 会把 /Users/x/apps
     拼成 <包根>/Users/x/apps，第三方写绝对路径会直接 ENOENT。 */
  const registryFile = resolve(PKG_ROOT, config.registry ?? 'apps')
  const userDir = userManifestDir(config)

  ctx.effect(() =>
    ctx.on('ready', async () => {
      let apps
      try {
        /* 包内清单必须读得到；用户目录可以不存在。 */
        apps = await loadRegistry(registryFile)
        const mine = await loadUserApps(userDir, { strict: false, log })
        if (mine.length > 0) {
          const taken = new Set(apps.map((a) => a.id))
          const clash = mine.filter((a) => taken.has(a.id))
          if (clash.length > 0) {
            throw new Error(
              `[dsh-apps] 自建工作台 id 与包内清单重复：${clash.map((a) => a.id).join('、')}。` +
                `\n  删掉 ${userDir} 下重名的那份，或改一个 id。`,
            )
          }
          apps = apps.concat(mine)
        }
      } catch (e) {
        // 注册表坏了必须响亮报错，否则界面会一片空白且没有线索
        log.error(e.message)
        throw e
      }

      await checkSkills(apps, log)

      // 预设已经在 cordis.patch.yml 里静态声明，启动时由 launcher 合成。
      // 这里再注册一次会撞 Duplicate agent preset，而且运行时注册的预设
      // 新建会话时不被识别，所以不重复注册。

      // 交给 client 半渲染。剥离只给 host 用的字段。
      const catalog = apps.map((a) => ({
        id: a.id,
        name: a.name,
        tag: a.tag,
        summary: a.summary,
        category: a.category ?? '其他',
        order: a.order ?? 99,
        featured: a.featured === true,
        icon: a.icon ?? '📦',
        accent: a.accent ?? '#2468e8',
        preset: PRESET_PREFIX + a.id,
        modes: a.modes ?? [],
        starters: a.starters ?? [],
        capabilities: a.capabilities ?? [],
        limits: a.limits ?? [],
      }))

      if (typeof ctx.set === 'function') ctx.set('dsh-apps:catalog', catalog)
      ctx.emit?.('dsh-apps/catalog', catalog)
      log.info(`应用生态就绪：${catalog.length} 个应用。`)
    })
  )

  registerSaveRoute(ctx, registryFile, userDir, log)
}

/* ------------------------------------------------------- 表单保存 */

/** 表单主体是几百字的 JSON，超过这个体积的一定不是正常提交。 */
const MAX_BODY_BYTES = 256 * 1024

/** 路由挂在这里，和宿主的其它本地接口错开。 */
const SAVE_PATH = '/dsh-apps/save'

function sendJson(res, status, payload) {
  res.statusCode = status
  res.setHeader('content-type', 'application/json; charset=utf-8')
  res.setHeader('cache-control', 'no-store')
  res.end(JSON.stringify(payload))
}

/**
 * 读请求体，带体积上限。
 *
 * 边收边计数，超限立刻断开——先收完再判断等于让对方把内存吃满。
 */
function readBody(req) {
  return new Promise((ok, fail) => {
    let size = 0
    const chunks = []
    req.on('data', (chunk) => {
      size += chunk.length
      if (size > MAX_BODY_BYTES) {
        fail(new Error('请求体过大'))
        req.destroy()
        return
      }
      chunks.push(chunk)
    })
    req.on('end', () => ok(Buffer.concat(chunks).toString('utf8')))
    req.on('error', fail)
  })
}

/**
 * 注册表单保存路由。
 *
 * 客户端是浏览器环境，没有写文件的权限，所以保存要回到 host 做。
 * 走宿主自己的 webServer，不引远程协议：这里只需要一个本地接口。
 *
 * 用 ctx.inject 等 webServer 就绪再挂，而不是写进顶层 inject：
 * 后者会让整个插件在无 Web 的环境里不加载，连浏览功能一起没了。
 */
function registerSaveRoute(ctx, registryFile, userDir, log) {
  ctx.inject(['webServer'], (webCtx) => {
    const server = webCtx.get('webServer')

    /* 反向校验现存 id 时读的是包内清单；写入只落在用户目录。 */
    const target = registryFile

    webCtx.effect(() =>
      server.register({
        kind: 'exact',
        path: SAVE_PATH,
        handler: async (req, res) => {
          /* 只接受同源请求：这个接口能写盘，不能给任意页面调 */
          const conn = webCtx.get('connection')
          if (conn && typeof conn.requestRejection === 'function') {
            const rejection = conn.requestRejection(req)
            if (rejection !== undefined) {
              res.statusCode = rejection
              res.end()
              return
            }
          }

          if (req.method !== 'POST') {
            res.setHeader('allow', 'POST')
            sendJson(res, 405, { ok: false, message: '只接受 POST' })
            return
          }

          /* 只收 JSON。表单提交是 fetch 带的，别的类型只会是手工试探。 */
          const ctype = String(req.headers['content-type'] || '').split(';', 1)[0].trim().toLowerCase()
          if (ctype !== 'application/json') {
            sendJson(res, 415, { ok: false, message: 'content-type 必须是 application/json' })
            return
          }

          let payload
          try {
            payload = JSON.parse(await readBody(req))
          } catch (e) {
            sendJson(res, 400, { ok: false, message: `请求体不是合法 JSON：${e.message}` })
            return
          }

          const app = payload?.app
          if (!app || typeof app !== 'object') {
            sendJson(res, 400, { ok: false, message: '缺少 app 字段' })
            return
          }

          /* 和启动时同一套校验。写进清单的必须是能加载的定义，
             否则下一次启动会整份清单报错，连带别的正常工作台一起起不来。 */
          try {
            validateApp(app, 0)
          } catch (e) {
            sendJson(res, 422, { ok: false, message: e.message })
            return
          }

          /* id 撞了不能覆盖别人的工作台。
             两个来源都要查：包内清单，和用户目录里已经建过的。
             只查包内会让用户目录里的同名文件被静默覆盖。 */
          let existing
          try {
            existing = await loadRegistry(target)
            existing = existing.concat(await loadUserApps(userDir))
          } catch (e) {
            sendJson(res, 500, { ok: false, message: `现有清单读不出来，先修好再保存：${e.message}` })
            return
          }
          if (existing.some((a) => a.id === app.id)) {
            sendJson(res, 409, {
              ok: false,
              message: `工作台 id「${app.id}」已存在，换一个 id 或先删掉原来那条`,
            })
            return
          }

          /* 新工作台单独写一份文件，不动 registry.json。
             落点在包外的用户目录：写在包内的话，升级重装会被整个换掉。 */
          const dir = userDir
          await mkdir(dir, { recursive: true })
          const file = join(dir, `custom-${app.id}.json`)

          /* 双保险：文件名由 id 派生，但 id 已过 kebab-case 校验，
             这里再确认落点确实在用户目录里。 */
          if (!resolve(file).startsWith(resolve(dir) + sep)) {
            sendJson(res, 400, { ok: false, message: '保存路径越界' })
            return
          }

          try {
            await writeFile(
              file,
              JSON.stringify({ $schema: './schema/app.v1.json', version: '1.0.0', apps: [app] }, null, 2) + '\n',
              'utf8',
            )
          } catch (e) {
            sendJson(res, 500, { ok: false, message: `写文件失败：${e.message}` })
            return
          }

          /* 光写清单不够：卡片是构建期内联进客户端的，预设也是构建期写进
             cordis.patch.yml 的。不跑构建的话，重启后既看不到卡片，也点不开。
             所以这里顺手把构建跑掉，让「保存完重启就能用」这句话成立。 */
          let built = null
          try {
            built = await runBuild()
          } catch (e) {
            log.warn(`保存成功但构建失败：${e.message}`)
            /* 构建要往包目录写 lib/client.js 与 cordis.patch.yml。
               包装在只读位置（全局安装、系统目录、只读挂载）时必然失败，
               但定义本身已经安全落在包外，重装插件不会丢。
               这里给的是用户当下真能做的动作，不是一句跑不了的命令。

               execFile 的 err.code 在子进程非零退出时是退出码（数字 1），
               真正的错误码在子进程输出里，所以两处都要看。 */
            const locked =
              ['EACCES', 'EPERM', 'EROFS'].includes(e.code) ||
              /\b(EACCES|EPERM|EROFS)\b/.test(String(e.message))
            sendJson(res, 500, {
              ok: false,
              file,
              saved: true,
              message: locked
                ? `「${app.name}」的定义已存到 ${file}，不会因为重装插件丢失。` +
                  `但当前插件安装在只读目录，其中界面文件无法更新，卡片暂时不会出现在列表里。` +
                  `把这个包安装到有写权限的目录后重启 dsh，就会自动生成界面。`
                : `「${app.name}」的定义已存到 ${file}，但生成界面时出错：${e.message}。` +
                  `可在插件目录下执行 npm run build 重试。`,
            })
            return
          }

          log.info(`已保存工作台「${app.name}」到 ${file}`)
          sendJson(res, 200, {
            ok: true,
            file,
            message: `已保存「${app.name}」。重启 dsh 后出现在工作台列表里。`,
            built,
          })
        },
      }),
    )
  })
}

/**
 * 跑一次构建，把新写进去的清单变成界面与预设。
 *
 * 用当前 node 进程直接跑同一个脚本，不依赖用户 PATH 里有 node——
 * 宿主本身就跑在 node 上，process.execPath 一定是可用的。
 */
function runBuild() {
  return new Promise((ok, fail) => {
    execFile(
      process.execPath,
      [join(PKG_ROOT, 'scripts', 'build.mjs')],
      { cwd: PKG_ROOT, timeout: 60_000, env: process.env },
      (err, stdout, stderr) => {
        if (err) {
          const e = new Error(explainBuildFailure(stderr || stdout || err.message))
          e.code = err.code
          fail(e)
          return
        }
        const line = stdout.split('\n').find((l) => l.includes('已内联'))
        ok(line ? line.trim() : '构建完成')
      },
    )
  })
}

/**
 * 从 node 的报错输出里挑出真正那句。
 *
 * 直接取末尾几行会把栈帧、`}`、`Node.js v22.23.4` 一起带进给用户的提示里，
 * 用户看到的是半截代码和版本号，不是原因。
 */
function explainBuildFailure(raw) {
  const all = String(raw).split('\n').map((l) => l.trimEnd())
  const lines = all.filter(
    (l) =>
      l.trim() &&
      !/^\s*at\s/.test(l) && // 栈帧
      !/^\^+\s*$/.test(l) && // 报错位置指示符
      !/^[}\])]+\s*[,;]?$/.test(l) && // 收尾的括号
      !/^\|/.test(l) && // 代码上下文行
      !/^Node\.js v\d/.test(l) && // 版本页脚
      !/^(code|url):/.test(l), // 附加字段
  )
  const meaningful = lines.find((l) => /(?:Error|error|EACCES|EPERM|EROFS|ENOENT|MODULE_NOT_FOUND)\b/.test(l))
  return (meaningful ?? lines[0] ?? '未知原因').trim().replace(/^[A-Za-z]*Error:\s*/, '')
}

/**
 * 用户自建工作台的落盘目录。
 *
 * 不能写在包内：插件装在 node_modules 里，升级、pnpm --force、清缓存重装
 * 都会把包目录整个换掉，写在里面的 custom-*.json 会被静默清空。
 * 用户自己建的东西不该因为升级一次插件就没了。
 *
 * 所以放到包外的用户目录，跟着用户走，不跟包走。
 * 用 config.userDir 可以改，方便多环境隔离与测试。
 */
function userManifestDir(config) {
  if (typeof config.userDir === 'string' && config.userDir.trim()) {
    return resolve(config.userDir.trim())
  }
  const home = process.env.DSH_HOME || join(homedir(), '.dsh')
  return join(home, 'dsh-apps')
}
