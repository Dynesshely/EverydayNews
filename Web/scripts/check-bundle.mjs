import { readdirSync, statSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import path from 'node:path'

const assetsDir = fileURLToPath(new URL('../dist/assets/', import.meta.url))
const files = readdirSync(assetsDir).filter((f) => f.endsWith('.js'))
const rows = files
  .map((f) => ({ f, size: statSync(path.join(assetsDir, f)).size }))
  .sort((a, b) => b.size - a.size)

const entry = rows.find((r) => r.f.startsWith('index-'))
const total = rows.reduce((s, r) => s + r.size, 0)
const kb = (n) => (n / 1024).toFixed(1) + ' KB'

console.log('JS chunks:', rows.length, '| total', kb(total))
for (const r of rows.slice(0, 8)) console.log(' ', r.f, kb(r.size))

// 基线：2026-12-20 单 bundle 1,377,393 B；拆出 TrendChart 后入口 ~779 KB。
// 预算先定 800 KB，后续再把 naive-ui 拆 vendor 时收紧。
const LIMIT = Number(process.env.BUNDLE_LIMIT_KB || 800) * 1024
if (!entry) {
  console.error('entry chunk index-*.js not found')
  process.exit(1)
}
if (entry.size > LIMIT) {
  console.error('entry bundle ' + kb(entry.size) + ' exceeds budget ' + kb(LIMIT))
  process.exit(1)
}
console.log('entry bundle OK:', kb(entry.size), '<=', kb(LIMIT))