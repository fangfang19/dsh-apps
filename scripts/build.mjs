/**
 * 构建：从 apps/ 下的清单生成两样东西。
 *
 * 1. 把应用清单内联进 lib/client.js（浏览器包直接带数据，不依赖跨端传值）
 * 2. 生成 cordis.patch.yml（每个工作台一条 @deepseek-ai/dsh-agent-preset 行）
 *
 * 为什么 preset 要静态写进 patch：运行时注册的 preset 在新建会话时不被识别
 * （agent-preset/not-found），必须由 launcher 在启动时合成。
 *
 * 用法：node scripts/build.mjs
 */

import { readFile, writeFile } from 'node:fs/promises'
import { existsSync, readdirSync } from 'node:fs'
import { homedir } from 'node:os'
import { join, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..')
const SKILLS_ROOT = join(ROOT, 'skills')
const APPS_DIR = join(ROOT, 'apps')

const START = '/* @catalog:start */'
const END = '/* @catalog:end */'
const ICO_START = '/* @icons:start */'
const ICO_END = '/* @icons:end */'

/**
 * 读 apps/ 下所有清单合并。
 *
 * 第三方接入只需要放一份自己的 .json 进去，不改别人的文件。
 * id 冲突在这里就报错——两份清单用同一个 id 会互相覆盖，
 * 生成出来的预设也会撞名。
 */
/** 用户自建工作台存在包外，升级插件不会被清掉。 */
const USER_DIR =
  process.env.DSH_APPS_USER_DIR ||
  join(process.env.DSH_HOME || join(homedir(), '.dsh'), 'dsh-apps')

/**
 * 从两个来源收集清单：包内 apps/（随包发的）与用户目录（自己建的）。
 * 用户目录不存在就是没有自建工作台，属于正常情况，不报错。
 * 两边的 id 撞了同样要报错——预设 id 由工作台 id 派生，撞了会互相覆盖。
 */
const apps = []
const seenId = new Map()
for (const dir of [APPS_DIR, USER_DIR]) {
  if (!existsSync(dir)) continue
  const files = readdirSync(dir, { withFileTypes: true })
    .filter((e) => e.isFile() && e.name.endsWith('.json'))
    .map((e) => e.name)
    .sort()
  for (const name of files) {
    const doc = JSON.parse(await readFile(join(dir, name), 'utf8'))
    if (!Array.isArray(doc?.apps)) throw new Error(`${name} 里没有 apps 数组，不能当清单用`)
    for (const app of doc.apps) {
      if (seenId.has(app.id)) {
        const where = seenId.get(app.id)
        throw new Error(`工作台 id「${app.id}」重复：${where} 与 ${name} 都定义了它`)
      }
      seenId.set(app.id, name)
      apps.push(app)
    }
  }
}
apps.sort((a, b) => (a.order ?? 99) - (b.order ?? 99))
console.log(`已合并 ${seenId.size} 个工作台，来自 ${seenId.size > 0 ? new Set(seenId.values()).size : 0} 份清单`)


/* ---------------------------------------------- 0. 头像内联 */

/**
 * 头像按 72px 生成，base64 内联进客户端产物。
 * 走 data URI 而不是文件路径：client 半由宿主注入，没有可用的公共静态目录，
 * 相对路径会 404。四张合计约 13KB，内联开销可以忽略。
 */
async function avatarDataUri(app) {
  const rel = app.avatar ?? `assets/avatars-72/${app.id}.png`
  const p = join(ROOT, rel)
  if (!existsSync(p)) return null
  const buf = await readFile(p)
  return 'data:image/png;base64,' + buf.toString('base64')
}

/* ---------------------------------------------- 1. 内联清单到 client */

/**
 * 把 modes → scenes → questions 三层结构拍平。
 *
 * 胶囊栏只认一层扁平列表，所以除了保留三层供详情页用，还要给每条提问补上
 * 它所属 mode / scene 的标识，胶囊点开时才能按同一 scene 找回兄弟提问。
 */
/**
 * 拍平提问时丢掉只给内部用的标注。
 *
 * 清单里带着模板 id、专家 id 这类指向平台内部资源的标识，构建期用它们
 * 溯源，但客户端一个都用不到，白占产物体积还会外发内部资源编号。
 */
function flattenModes(modes) {
  const out = []
  for (const m of modes ?? []) {
    for (const s of m.scenes ?? []) {
      for (const q of s.questions ?? []) {
        out.push({
          mode: m.id,
          scene: s.id,
          label: q.label,
          prompt: q.prompt,
        })
      }
    }
  }
  return out
}

/** 客户端只认这几样，其余字段（含 expert 之类的内部标注）不进产物。 */
const CLIENT_MODES = (modes) =>
  (modes ?? []).map((m) => ({
    id: m.id,
    title: m.title,
    ...(m.icon ? { icon: m.icon } : {}),
    default: m.default === true,
    scenes: (m.scenes ?? []).map((s) => ({
      id: s.id,
      title: s.title,
      ...(s.icon ? { icon: s.icon } : {}),
      questions: (s.questions ?? []).map((q) => ({ label: q.label, prompt: q.prompt })),
    })),
  }))

/* 只带客户端真正读的字段。
   已验证不被读取的：skillIds（host 校验技能用）、faqs（详情页没渲染）、
   order 与 featured（排序与突出展示由 host 侧决定，界面按数组顺序渲染）。
   内联一份多出来就是几十 KB 的死数据，还会把内部技能编号带进浏览器产物。 */
const catalog = []
for (const a of apps) {
  const modes = a.modes ?? []
  catalog.push({
    id: a.id,
    name: a.name,
    tag: a.tag,
    summary: a.summary,
    category: a.category ?? '其他',
    icon: a.icon ?? '📦',
    avatar: await avatarDataUri(a),
    accent: a.accent ?? '#2468e8',
    preset: 'app-' + a.id,
    modes: CLIENT_MODES(modes),
    starters: modes.length ? flattenModes(modes) : (a.starters ?? []),
    capabilities: a.capabilities ?? [],
    /* 卡片上那两颗短标签。显式配，不从 capabilities 里切——那边是给人读的长句 */
    cardTags: a.cardTags ?? [],
    /* 工作台的四件套：引导提问已由 modes/starters 承载，这里补另三样 */
    skills: a.skills ?? [],
    connectors: a.connectors ?? [],
    prompt: a.prompt ?? a.persona ?? '',
    limits: a.limits ?? [],
  })
}

const clientPath = join(ROOT, 'lib/client.js')
let src = await readFile(clientPath, 'utf8')
const i = src.indexOf(START)
const j = src.indexOf(END)
if (i < 0 || j < 0) throw new Error('lib/client.js 里找不到 @catalog 标记')
const json = JSON.stringify(catalog, null, 2)
const next = src.slice(0, i + START.length) + json + src.slice(j)
if (next !== src) await writeFile(clientPath, next)

/* ------------------------------------------- 1b. 内联图标路径表 */

const { default: ICONS } = await import(join(ROOT, 'lib/icons.mjs'))
const isrc = await readFile(clientPath, 'utf8')
const ii = isrc.indexOf(ICO_START)
const ij = isrc.indexOf(ICO_END)
if (ii < 0 || ij < 0) throw new Error('lib/client.js 里找不到 @icons 标记')
/* 紧凑序列化：图标是数据不是给人读的代码，缩进展开会白占几百行 */
const ijson = JSON.stringify(ICONS)
const inext = isrc.slice(0, ii + ICO_START.length) + ijson + isrc.slice(ij)
if (inext !== isrc) await writeFile(clientPath, inext)

/* ------------------------------------------------- 2. 生成 patch 文件 */

/**
 * 核对工作台声明的技能都在包内。
 *
 * 技能随包分发，缺了就是真的缺了，不像以前那样换台机器才发现。
 * 构建时直接报出来，不用等到会话里技能目录是空的。
 */
const bundled = new Set(
  existsSync(SKILLS_ROOT)
    ? readdirSync(SKILLS_ROOT, { withFileTypes: true })
        .filter((e) => e.isDirectory() && existsSync(join(SKILLS_ROOT, e.name, 'SKILL.md')))
        .map((e) => e.name)
    : [],
)
for (const app of apps) {
  for (const id of app.skillIds ?? []) {
    if (!bundled.has(id)) console.warn(`  ! ${app.id}: 技能 ${id} 不在 skills/ 里，对应的能力会缺失`)
  }
}

/** 只装应用声明过的工具。内容应用不该有 bash。 */
function presetPlugins(app) {
  const tools = new Set(app.tools ?? ['fs', 'skill'])
  const rows = [
    { id: 'persona', name: '@deepseek-ai/dsh-persona', config: { prefix: app.persona } },
    { id: 'agent-instructions', name: '@deepseek-ai/dsh-agent-instructions', config: { maxBytes: 65536 } },
    { id: 'time-context', name: '@deepseek-ai/dsh-time-context' },
    { id: 'tool-fs', name: '@deepseek-ai/dsh-tool-fs', config: { applyPatch: false } },
  ]
  if (tools.has('skill')) {
    rows.push({ id: 'tool-skill', name: '@deepseek-ai/dsh-tool-skill' })
    // 技能随包分发，由本包的 provider 提供，skillIds 即放行名单。
    // 技能全在包外的工作台不挂这一行：挂了也是空目录，不如明确没有。
    const ids = app.skillIds ?? []
    if (ids.length > 0) {
      rows.push({
        id: 'skill-provider',
        name: 'dsh-apps/skill-provider',
        config: { skillIds: ids },
      })
    }
  }
  if (tools.has('bash')) rows.push({ id: 'tool-bash', name: '@deepseek-ai/dsh-tool-bash' })
  return rows
}

/** 缩进一段 YAML，保持可读。 */
function indent(lines, n) {
  const pad = ' '.repeat(n)
  return lines.map((l) => (l ? pad + l : l))
}

function yamlScalar(v) {
  if (typeof v === 'boolean' || typeof v === 'number') return String(v)
  const s = String(v)
  if (s === '') return "''"
  // 需要引号的情形：含特殊字符或以特殊字符开头
  if (/^[\s"'#&*!|>%@`{}\[\],-]/.test(s) || /: |:$| #|\n/.test(s)) {
    return JSON.stringify(s)
  }
  return s
}

function presetRow(app) {
  const out = [
    `- id: preset-app-${app.id}`,
    `  name: "@deepseek-ai/dsh-agent-preset"`,
    `  config:`,
    `    id: app-${app.id}`,
    `    name: ${yamlScalar(app.name)}`,
    `    description: ${yamlScalar(app.summary)}`,
    `    order: ${100 + (app.order ?? 99)}`,
    `    plugins:`,
  ]
  for (const p of presetPlugins(app)) {
    out.push(`      - id: ${p.id}`)
    out.push(`        name: "${p.name}"`)
    if (p.config) {
      out.push(`        config:`)
      for (const [k, v] of Object.entries(p.config)) {
        if (Array.isArray(v)) {
          if (v.length === 0) out.push(`          ${k}: []`)
          else {
            out.push(`          ${k}:`)
            for (const item of v) out.push(`            - ${yamlScalar(item)}`)
          }
        } else if (k === 'prefix') {
          // persona 是长文本，用块标量，保留换行
          out.push(`          ${k}: |`)
          for (const line of String(v).split('\n')) out.push(`            ${line}`)
        } else {
          out.push(`          ${k}: ${yamlScalar(v)}`)
        }
      }
    }
  }
  return out
}

const header = `# dsh-apps · bundle 层
#
# 这个文件由 scripts/build.mjs 从 apps/ 下的清单生成，不要手改。
# 改工作台请改 apps/ 下的 json，然后跑 npm run build。
#
# 结构：
#   - dsh-apps            工作台面板插件本体（左侧导航「工作台」+ 卡片面板）
#   - preset-app-<id>     每个工作台一条 Agent 预设：人设 + 工具集 + 知识库目录
#
# preset 必须在这里静态声明。运行时注册的预设新建会话时会报
# agent-preset/not-found，因为 launcher 只在启动时合成预设表。

- insert:
    - id: dsh-apps
      name: dsh-apps
      config:
        registry: apps
`

const rows = []
for (const app of apps) {
  rows.push('')
  rows.push(...indent(presetRow(app), 4))
}

const patchPath = join(ROOT, 'cordis.patch.yml')
await writeFile(patchPath, header + rows.join('\n') + '\n')

const kb = (Buffer.byteLength(json) / 1024).toFixed(1)
console.log(`已内联 ${catalog.length} 个应用到 lib/client.js（${kb} KB）`)
console.log(`已生成 cordis.patch.yml：1 个插件行 + ${apps.length} 个预设行`)
for (const a of apps) {
  const t = (a.tools ?? ['fs', 'skill']).join('+')
  const n = catalog.find((c) => c.id === a.id).starters.length
  console.log(`  app-${a.id.padEnd(10)} ${a.name.padEnd(16)} 入口 ${String(n).padStart(3)} · 工具 ${t}`)
}
