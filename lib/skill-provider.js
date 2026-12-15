/**
 * 随包技能提供方。
 *
 * 技能正文放在本包的 skills/ 目录，随插件一起分发，读取路径由
 * import.meta.url 推出，不依赖任何外部平台的安装位置。
 *
 * 注册成一个 SkillProvider 而不是往 customSkillDirs 里塞路径：
 * 路径形式要求构建期就知道对方机器上的绝对路径，而这里只需要知道
 * 自己在哪，插件装在哪儿都能用。
 */

import { readFile, readdir } from 'node:fs/promises'
import { existsSync, readdirSync } from 'node:fs'
import { dirname, join, resolve, sep } from 'node:path'
import { fileURLToPath } from 'node:url'

const HERE = dirname(fileURLToPath(import.meta.url))
const SKILLS_ROOT = resolve(HERE, '../skills')

/** 与本地目录提供方同档：用户自建的同名技能可以覆盖本包。 */
const RANK = 300

const PROVIDER_NAME = 'dsh-apps'

/** 技能名只允许 kebab-case，与注册表的校验一致。 */
const NAME_RE = /^[a-z0-9]+(?:-[a-z0-9]+)*$/

/**
 * 取 frontmatter。只处理 `key: value` 与 `>` / `|` 折叠标量，
 * 够覆盖 SKILL.md 的实际写法，不引入 YAML 依赖。
 */
function frontmatter(raw) {
  const m = raw.match(/^---\r?\n([\s\S]*?)\r?\n---/)
  if (!m) return {}
  const data = {}
  const lines = m[1].split(/\r?\n/)
  for (let i = 0; i < lines.length; i++) {
    const kv = lines[i].match(/^([A-Za-z_][\w-]*):\s*(.*)$/)
    if (!kv) continue
    const key = kv[1]
    let value = kv[2].trim()
    if (value === '>' || value === '|' || value === '>-' || value === '|-') {
      const buf = []
      while (i + 1 < lines.length && /^\s+\S/.test(lines[i + 1])) buf.push(lines[++i].trim())
      value = buf.join(' ')
    }
    data[key] = value.replace(/^["']|["']$/g, '')
  }
  return data
}

/** 正文去掉 frontmatter，保留原有排版。 */
function bodyOf(raw) {
  const m = raw.match(/^---\r?\n[\s\S]*?\r?\n---\r?\n?/)
  return (m ? raw.slice(m[0].length) : raw).trim()
}

/**
 * 列出包内技能。
 *
 * 只读 SKILL.md 的 frontmatter，正文等真正加载时再读——会话目录每次
 * 都会重新生成，把正文也读进来会白付一遍 IO。
 */
async function scan() {
  if (!existsSync(SKILLS_ROOT)) return []
  const out = []
  for (const entry of (await readdir(SKILLS_ROOT, { withFileTypes: true })).sort((a, b) =>
    a.name.localeCompare(b.name),
  )) {
    if (!entry.isDirectory() || !NAME_RE.test(entry.name)) continue
    const file = join(SKILLS_ROOT, entry.name, 'SKILL.md')
    if (!existsSync(file)) continue
    let data
    try {
      data = frontmatter(await readFile(file, 'utf8'))
    } catch {
      continue
    }
    // name 与 description 缺任意一个，注册表会整条丢掉，不如这里先说清楚
    if (!data.name || !data.description) continue
    if (!NAME_RE.test(data.name)) continue
    out.push({
      name: data.name,
      description: data.description,
      ...(data.whenToUse ? { whenToUse: data.whenToUse } : {}),
      invocation: { modelInvocable: true, userInvocable: true },
      source: PROVIDER_NAME,
      provider: PROVIDER_NAME,
      rank: RANK,
      locator: { path: file, directory: join(SKILLS_ROOT, entry.name) },
    })
  }
  return out
}

/**
 * 注册提供方。
 *
 * only 给数组就只放行列表里的技能，空数组表示一个都不放行；
 * 不给（undefined）才表示本包全部。工作台的 preset 通过它声明自己要哪几个，
 * 不让别的技能混进系统提示。
 */
export function registerSkillProvider(ctx, only) {
  const allow = Array.isArray(only) ? new Set(only) : undefined

  ctx.skills.registerProvider(() => ({
    name: PROVIDER_NAME,
    async list() {
      const all = await scan()
      return allow === undefined ? all : all.filter((s) => allow.has(s.name))
    },
    async get(candidate) {
      const dir = candidate?.locator?.directory
      const file = candidate?.locator?.path
      // 只读本包 skills/ 下的文件，locator 可能来自别处
      if (typeof dir !== 'string' || typeof file !== 'string') return undefined
      if (!resolve(dir).startsWith(SKILLS_ROOT + sep)) return undefined
      if (!existsSync(file)) return undefined

      const raw = await readFile(file, 'utf8')
      const data = frontmatter(raw)

      // 附属资料按相对路径提示，模型需要时自己读
      let resources = []
      try {
        resources = (await readdir(dir, { recursive: true }))
          .filter((f) => typeof f === 'string' && /\.(md|markdown)$/i.test(f) && !f.endsWith('SKILL.md'))
          .map((f) => f.split(sep).join('/'))
          .sort()
      } catch {
        resources = []
      }

      const hint = resources.length
        ? `\n\n## 随包参考资料\n\n本技能自带以下资料，需要时按相对路径读取：\n${resources.map((r) => `- \`${r}\``).join('\n')}\n`
        : ''

      return {
        ...candidate,
        content: bodyOf(raw) + hint,
        resourceBase: { kind: 'directory', path: dir },
      }
    },
  }))
}

/**
 * 插件入口。
 *
 * preset 挂的是这个模块本身，config.skillIds 决定放行哪几个技能。
 */
export const name = 'dsh-apps-skills'

/** 技能注册表就绪才能挂 provider。 */
export const inject = ['skills']

export function apply(ctx, config = {}) {
  registerSkillProvider(ctx, config.skillIds)
}

/** 包内技能清单，构建期用来核对工作台声明的 skillIds 是否都存在。 */
export function bundledSkillNames() {
  if (!existsSync(SKILLS_ROOT)) return []
  return readdirSync(SKILLS_ROOT, { withFileTypes: true })
    .filter((e) => e.isDirectory() && NAME_RE.test(e.name))
    .filter((e) => existsSync(join(SKILLS_ROOT, e.name, 'SKILL.md')))
    .map((e) => e.name)
    .sort()
}
