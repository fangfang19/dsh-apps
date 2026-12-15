/**
 * 打包前的守门脚本。
 *
 * 技能运行时会把 token、身份、拉取过的文档写进 `skills/<技能>/.cache/`。
 * 这些文件一旦进包或进仓库，等于把凭据发出去了。`package.json` 的 `files`
 * 是按目录整体放行的，`.gitignore` 管不到 npm 打包，所以在这里硬拦一次。
 *
 * 用法：由 prepack 自动调用。发现问题就以非零码退出，打包中止。
 */

import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { join, relative, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..')

/** 目录名命中即视为运行态产物，不该出现在分发内容里。 */
const FORBIDDEN_DIRS = new Set(['.cache', 'logs', 'node_modules', '__pycache__', '.venv', 'venv'])

/** 文件名命中即视为可能含凭据。 */
const FORBIDDEN_FILES = [/^access_token.*\.json$/i, /^identity.*\.json$/i, /\.log$/i, /^\.env/i]

const hits = []

function walk(dir) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = join(dir, entry.name)
    const rel = relative(ROOT, full)
    if (entry.isDirectory()) {
      if (FORBIDDEN_DIRS.has(entry.name)) {
        hits.push(rel + '/（整个目录）')
        continue
      }
      walk(full)
    } else if (FORBIDDEN_FILES.some((re) => re.test(entry.name))) {
      hits.push(rel)
    }
  }
}

/* 只查会进包的部分，dev 用的 scripts/ 顶层不在其中 */
for (const dir of ['skills', 'lib', 'apps', 'docs', 'assets']) {
  const p = join(ROOT, dir)
  if (existsSync(p) && statSync(p).isDirectory()) walk(p)
}

if (hits.length > 0) {
  console.error('[pack-guard] 以下内容不该出现在分发包里：')
  for (const h of hits) console.error('  - ' + h)
  console.error('\n这些是技能运行时生成的缓存，含 token 与身份信息。')
  console.error('确认后删除即可，运行时会自己重建。')
  process.exit(1)
}

/*
 * 第二类：npm 生命周期脚本引用到的文件，必须自己也在 files 里。
 *
 * 曾经踩过：prepack 指向 scripts/pack-guard.mjs，但 files 里没列它。
 * 本地打包正常（源目录里文件都在），别人解包后再 pack 就 MODULE_NOT_FOUND。
 * 这类问题在自己机器上永远复现不了，所以每次打包都验一遍。
 */
const problems = []

const pkg = JSON.parse(readFileSync(join(ROOT, 'package.json'), 'utf8'))
const files = pkg.files ?? []

/** 判断一个相对路径能否被 files 的某一条覆盖（目录前缀或通配）。 */
function covered(rel) {
  return files.some((rule) => {
    if (rule === rel) return true
    const dir = rule.replace(/\/\*.*$/, '').replace(/\/$/, '')
    if (rel === dir || rel.startsWith(dir + '/')) return true
    // 形如 apps/*.json 的通配
    const re = new RegExp('^' + rule.replace(/[.+^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '[^/]*') + '$')
    return re.test(rel)
  })
}

/* 生命周期脚本：装上包的人或 npm 自己会跑，缺文件就是硬故障 */
for (const [name, cmd] of Object.entries(pkg.scripts ?? {})) {
  const isLifecycle = ['prepack', 'prepare', 'prepublishOnly', 'postinstall'].includes(name)
  if (!isLifecycle) continue
  for (const m of String(cmd).matchAll(/scripts\/[A-Za-z0-9._-]+/g)) {
    if (!covered(m[0])) problems.push(`scripts.${name} 指向 ${m[0]}，但 files 里没列它`)
  }
}

/* 本地绝对路径：写进包里别人跑不了，也泄露了目录结构。
   文档里的 /Users/x、/Users/me 这类占位不算——那是教学示例。 */
const SKIP_DIRS = new Set(['node_modules', '.git'])
const PLACEHOLDER_USER = /^(x+|me|you|user|username|your[-_]?name|someone|example|test)$/i
function scanPaths(dir) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (SKIP_DIRS.has(entry.name)) continue
    const full = join(dir, entry.name)
    if (entry.isDirectory()) {
      scanPaths(full)
      continue
    }
    if (!/\.(md|json|mjs|js|py|ya?ml)$/.test(entry.name)) continue
    const text = readFileSync(full, 'utf8')
    for (const line of text.split('\n')) {
      const m = line.match(/\/Users\/([A-Za-z0-9._-]+)\//)
      if (m && !PLACEHOLDER_USER.test(m[1])) {
        problems.push(`${relative(ROOT, full)} 里有本机绝对路径：${line.trim().slice(0, 100)}`)
        break
      }
    }
  }
}
scanPaths(ROOT)

if (problems.length > 0) {
  console.error('[pack-guard] 以下问题会让分发包在别人那里跑不起来：')
  for (const p of problems) console.error('  - ' + p)
  process.exit(1)
}

console.log(`[pack-guard] 通过：无缓存凭据、无本机路径，${Object.keys(pkg.scripts ?? {}).length} 个脚本入口的文件都在包内`)
