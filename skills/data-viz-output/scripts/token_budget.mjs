#!/usr/bin/env node
/**
 * data-viz-output 上下文预算护栏（离线）
 *
 * 用法：
 *   NODE_PATH=<workspace>/node_modules node scripts/token_budget.mjs
 *   node scripts/token_budget.mjs            # 无分词器时降级为估算模式
 *
 * 护栏阈值 = 实测必要开销 × 1.15（保守口径 + 15% 余量）。
 * 口径：只计「运行时必读」；theme.css 虽大但需整块复制进 HTML，属必要开销。
 * 非运行时资料（example-custom.html 等）按 SKILL.md 声明不加载；被加载视为回归。
 */
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { createRequire } from 'module';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SKILL = path.resolve(HERE, '..');

// 真实分词器优先（createRequire 走 CJS 解析，识别 NODE_PATH）；
// 缺失则降级为估算：中英混排实测 α≈0.62，向上取整 0.7 保守估计。
let o200k = null;
let MODE = 'estimate';
try {
  const require = createRequire(import.meta.url);
  o200k = require('gpt-tokenizer/model/gpt-4o').encode;
  MODE = 'o200k';
} catch {
  console.log('[WARN] 未找到 gpt-tokenizer，降级为估算模式（chars × 0.7）');
  console.log('       精确值：npm i gpt-tokenizer 后设 NODE_PATH 重跑\n');
}
const count = (t) => (o200k ? o200k(t).length : Math.round([...t].length * 0.7));

const files = {
  'SKILL.md': 'SKILL.md',
  'design.md': 'references/design.md',
  'theme.css': 'references/theme.css',
  'theme-architecture.md': 'references/theme-architecture.md',
  'example-custom.html': 'references/example-custom.html',
};

const S = {};
console.log('=== 逐文件 token (' + MODE + ') ===');
console.log('文件'.padEnd(26), '字符'.padStart(7), 'token'.padStart(7));
for (const [k, v] of Object.entries(files)) {
  const t = fs.readFileSync(path.join(SKILL, v), 'utf8');
  S[k] = count(t);
  console.log(k.padEnd(26), String([...t].length).padStart(7), String(S[k]).padStart(7));
}

const base = S['SKILL.md'];
const scenarios = [
  ['S0 常驻层（每次触发必付）', ['SKILL.md']],
  ['S1 用法B 快出（查字段约束）', ['SKILL.md', 'design.md']],
  ['S2 手写 HTML 报告（典型）', ['SKILL.md', 'design.md', 'theme.css']],
  ['S3 复杂看板/多主题', ['SKILL.md', 'design.md', 'theme.css', 'theme-architecture.md']],
  ['S4 最坏（全部运行时资料）', ['SKILL.md', 'design.md', 'theme.css', 'theme-architecture.md']],
];

console.log('\n=== 场景预算 ===');
const res = {};
for (const [name, fs2] of scenarios) {
  const t = fs2.reduce((a, f) => a + S[f], 0);
  res[name] = t;
  console.log(name.padEnd(30), String(t).padStart(7),
    '  (常驻占比 ' + (base / t * 100).toFixed(0) + '%, 增量 +' + ((t - base) / base * 100).toFixed(0) + '%)');
}

// 无效加载项：SKILL.md 不应 @ 引用非运行时资料
const skillMd = fs.readFileSync(path.join(SKILL, 'SKILL.md'), 'utf8');
const atRefs = [...skillMd.matchAll(/@([\w./\-]+)/g)].map((m) => m[1]);
console.log('\n=== 无效加载项检查 ===');
console.log('SKILL.md 中的 @引用:', atRefs.length ? atRefs.join(', ') : '（无）');
const leakFiles = ['example-custom.html', 'assets/example.json'];
const leaked = atRefs.filter((r) => leakFiles.some((f) => r.includes(f)));
console.log((leaked.length ? '[FAIL] ' : '[PASS] ') + '未 @ 引用非运行时资料' +
  (leaked.length ? ' -> ' + leaked.join(', ') : ''));

// 阈值依据（不得随手调高，调高必须重写这段依据）：
// - 常驻 3900：实测 3638（o200k）。构成 = 定位 + 边界原则 + 加载路径 + 防错判据摘要
//   （事实卡同源 / 假设显式 / 分区基准 / 选型判据 / 证据链三要素 / 建议可验收 / 统计严谨性 /
//   自动洞察纪律）。摘要与 design.md 有重叠，但它是触发后第一段必读，删掉会让模型在读到
//   design.md 前就动手 —— 实测证明这几条是产出质量差距的主要来源，删了会退回基线水平。
//   余量 +7%，再涨需重新论证"必要项"，而不是改数字。
// - 典型 24500 / 最坏 27500：实测 23469 / 26163，余量 ≈4%~5%。
//   theme.css 实测 9428 tok（旧注"约 1.7 万"是估算模式数字，已更正）—— 属必要开销
//   （需整块复制进 HTML）；design.md 已涨至 10403 tok，增量见下条复核。
//   若要再降只能拆"基础令牌 / 完整组件原语"两档按需加载，这是唯一授权的降本路径。
// - 2026-09-23 复核：新增 `.pager` 分页原语（design.md 自检要求"长表必须分页"），
//   典型 17840→18312、最坏 20509→20981，各上调 1000。
// - 2026-09-28 复核（v2 升级 weisheng-html-output → data-viz-output）：按需求"在现有基础上
//   大幅增强"，design.md 新增 §4.9 统计严谨性（10 条纪律）、§4.10 分布与离散度、
//   §4.11 相关与双变量、§4.12 多维与流向、§4.13 自动洞察生成纪律，自检清单 12→16 项；
//   theme.css 新增 .boxplot/.hist/.scatter/.radar/.ci-band 五个原语；SKILL.md 同步增列引用。
//   实测：常驻 2997→3638、典型 18312→23469、最坏 20981→26163。增量全部来自上述增强项，
//   属"必要开销"而非冗余，故按同口径余量（+4%~7%）上调阈值。
//   **再涨不得再改数字**：先做 theme.css 的"基础令牌 / 完整组件原语"两档拆分按需加载。
const BUDGET = { 常驻: 3900, 典型: 24500, 最坏: 27500 };
console.log('\n=== 护栏断言 ===');
const checks = [
  ['常驻层 ≤ ' + BUDGET.常驻, res['S0 常驻层（每次触发必付）'], BUDGET.常驻],
  ['典型场景 ≤ ' + BUDGET.典型, res['S2 手写 HTML 报告（典型）'], BUDGET.典型],
  ['最坏情况 ≤ ' + BUDGET.最坏, res['S4 最坏（全部运行时资料）'], BUDGET.最坏],
];
let bad = leaked.length ? 1 : 0;
for (const [label, val, cap] of checks) {
  const ok = val <= cap;
  if (!ok) bad++;
  console.log((ok ? '[PASS] ' : '[FAIL] ') + label.padEnd(24) + String(val).padStart(7));
}

console.log('\n[INFO] 若误读非运行时示例 HTML，多付 ' + S['example-custom.html'] +
  ' tok（+' + (S['example-custom.html'] / res['S2 手写 HTML 报告（典型）'] * 100).toFixed(0) + '%）');
console.log('结论: 常驻层 ' + base + ' tok；典型 ' + res['S2 手写 HTML 报告（典型）'] +
  ' tok；最坏 ' + res['S4 最坏（全部运行时资料）'] + ' tok (' + MODE + ')');
process.exit(bad ? 1 : 0);
