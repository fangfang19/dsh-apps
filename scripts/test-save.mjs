/**
 * 表单保存路由的端到端测试。
 *
 * 真起一个 http 服务，挂上和宿主同形的 webServer / connection 服务，
 * 然后把 apply() 跑起来，走真实 HTTP 请求验证四条分支：
 *   正常保存 / 校验失败 / id 撞车 / 非 POST。
 *
 * 不依赖 dsh 正在运行，也不碰真实的 apps/ 目录——清单落在临时目录里。
 */

import { createServer } from 'node:http'
import { mkdtemp, mkdir, readFile, writeFile, rm } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import assert from 'node:assert/strict'

import { apply } from '../lib/index.js'

/* 一份最小可用的工作台定义，各用例在这上面改。 */
function sampleApp(over) {
  return Object.assign(
    {
      id: 'test-ops',
      name: '测试工作台',
      tag: '测试',
      summary: '用来验证保存链路能不能走通',
      persona: '你是测试助手，先给结论再展开。',
      tools: ['fs', 'skill'],
      starters: [
        { label: '看看今天的情况', prompt: '按最近七天给出整体概览，列出三个关键指标和异常原因。' },
      ],
    },
    over,
  )
}

async function main() {
  const root = await mkdtemp(join(tmpdir(), 'dsh-apps-test-'))
  const appsDir = join(root, 'apps')
  const userAppsDir = join(root, 'user-apps')
  await mkdir(appsDir, { recursive: false })

  /* 目录形态的清单：保存路由会往这里写 custom-<id>.json */
  await writeFile(
    join(appsDir, 'registry.json'),
    JSON.stringify({ version: '1.0.0', apps: [sampleApp({ id: 'seed', name: '种子工作台' })] }, null, 2),
  )

  const routes = new Map()
  const server = createServer((req, res) => {
    const url = new URL(req.url, 'http://127.0.0.1')
    const r = routes.get(url.pathname)
    if (!r) {
      res.statusCode = 404
      res.end()
      return
    }
    r(req, res)
  })

  const listeners = []
  const services = {
    logger: { info() {}, warn() {}, error() {} },
    webServer: {
      register({ kind, path, handler }) {
        assert.equal(kind, 'exact')
        routes.set(path, handler)
        return () => routes.delete(path)
      },
    },
    /* 同源校验：默认放行，专项用例里改成拒绝 */
    connection: {
      requestRejection: () => undefined,
    },
  }

  const ctx = {
    get: (k) => services[k],
    set() {},
    emit() {},
    on() { return () => {} },
    effect(fn) { listeners.push(fn()) },
    inject(deps, cb) {
      const ok = deps.every((d) => services[d])
      if (ok) cb(ctx)
      return () => {}
    },
  }

  apply(ctx, { registry: appsDir, userDir: userAppsDir })
  await new Promise((ok) => server.listen(0, '127.0.0.1', ok))
  const base = `http://127.0.0.1:${server.address().port}`

  const results = []
  async function post(path, payload, method = 'POST') {
    const r = await fetch(base + path, {
      method,
      headers: { 'content-type': 'application/json' },
      body: method === 'POST' ? JSON.stringify(payload) : undefined,
    })
    return { status: r.status, body: await r.json().catch(() => null) }
  }
  function check(name, cond, extra) {
    results.push({ name, ok: !!cond, extra })
    if (!cond) console.error('  ✗', name, extra ?? '')
    else console.log('  ✓', name)
  }

  try {
    /* 1. 正常保存 */
    let r = await post('/dsh-apps/save', { app: sampleApp() })
    check('正常保存返回 200', r.status === 200 && r.body?.ok === true, r)
    const written = join(userAppsDir, 'custom-test-ops.json')
    const doc = JSON.parse(await readFile(written, 'utf8'))
    check('落盘文件含 $schema 与 version', doc.$schema === './schema/app.v1.json' && doc.version === '1.0.0')
    check('落盘内容与提交一致', doc.apps[0].id === 'test-ops' && doc.apps[0].starters.length === 1)

    /* 2. 校验失败：id 不合规 */
    r = await post('/dsh-apps/save', { app: sampleApp({ id: 'Bad_ID' }) })
    check('非法 id 返回 422', r.status === 422, r)

    /* 2b. 校验失败：缺 persona */
    const noPersona = sampleApp({ id: 'x-y', persona: undefined })
    r = await post('/dsh-apps/save', { app: noPersona })
    check('缺 persona 返回 422', r.status === 422, r)

    /* 2c. 校验失败：未知字段 */
    r = await post('/dsh-apps/save', { app: sampleApp({ id: 'x-y2', nope: 1 }) })
    check('未知字段返回 422', r.status === 422, r)

    /* 3. id 撞车（撞 seed，也撞刚才写进去的 test-ops） */
    r = await post('/dsh-apps/save', { app: sampleApp({ id: 'seed', name: '撞名' }) })
    check('id 撞 seed 返回 409', r.status === 409, r)
    r = await post('/dsh-apps/save', { app: sampleApp() })
    check('id 撞已保存的返回 409', r.status === 409, r)

    /* 4. 方法不对 */
    r = await post('/dsh-apps/save', null, 'GET')
    check('GET 返回 405', r.status === 405, r)

    /* 5. 缺 app 字段 */
    r = await post('/dsh-apps/save', { a: 1 })
    check('缺 app 返回 400', r.status === 400, r)

    /* 6. 请求体不是 JSON */
    const bad = await fetch(base + '/dsh-apps/save', {
      method: 'POST',
      headers: { 'content-type': 'application/json' },
      body: '{{',
    })
    check('坏 JSON 返回 400', bad.status === 400, bad.status)

    /* 6b. content-type 不对 */
    const wrongType = await fetch(base + '/dsh-apps/save', {
      method: 'POST',
      headers: { 'content-type': 'text/plain' },
      body: JSON.stringify({ app: sampleApp({ id: 'ct-1' }) }),
    })
    check('非 JSON content-type 返回 415', wrongType.status === 415, wrongType.status)

    /* 7. 同源校验拒绝时直接短路 */
    services.connection.requestRejection = () => 403
    r = await post('/dsh-apps/save', { app: sampleApp({ id: 'nope-1' }) })
    check('跨源请求被拦（403）', r.status === 403, r)
    services.connection.requestRejection = () => undefined

    /* 8. 无 webServer 的环境不该抛错：这是浏览功能能用的前提 */
    let threw = null
    try {
      apply(
        {
          get: (k) => (k === 'logger' ? services.logger : undefined),
          set() {}, emit() {}, on() { return () => {} },
          effect() {}, inject() { return () => {} },
        },
        { registry: appsDir, userDir: userAppsDir },
      )
    } catch (e) {
      threw = e
    }
    check('无 webServer 时 apply 不抛错', threw === null, threw?.message)

    const badCount = results.filter((x) => !x.ok).length
    console.log(`\n${results.length - badCount}/${results.length} 通过`)
    if (badCount) process.exitCode = 1
  } finally {
    await new Promise((ok) => server.close(ok))
    for (const off of listeners) {
      if (typeof off === 'function') off()
    }
    await rm(root, { recursive: true, force: true })
  }
}

main().catch((e) => {
  console.error(e)
  process.exit(1)
})
