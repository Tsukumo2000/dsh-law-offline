#!/usr/bin/env node
/**
 * postinstall — 把「法律顾问」preset 的运行资产铺到 $DSH_HOME/law-offline。
 *
 *   tools/query_law.py                                  ← 本包 tools/
 *   data/law.db                                         ← 本包 data/
 *   skills/law-lookup/SKILL.md                          ← 本包 assets/skills/
 *   skills/law-advice-style/SKILL.md                    ← 同上
 *
 * 为什么：preset 的声明由 cordis.patch.yml 里的 @deepseek-ai/dsh-agent-preset 行提供，
 * preset 本身不带文件复制能力；脚本与库必须落在稳定目录，再由 persona 用
 * shell 环境里的 DSH_HOME 拼路径。
 *
 * 旧版本这里会把整个 preset 目录拷进 $DSH_HOME/.agent-presets/legal-advisor/ 并往
 * SKILL.md 里烧绝对路径 —— 当前 DSH 的 preset 注册表不扫描目录，那套做法已失效。
 */
import fs from 'node:fs'
import path from 'node:path'
import os from 'node:os'
import { fileURLToPath } from 'node:url'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const PKG_ROOT = path.resolve(HERE, '..')
const DSH_HOME = process.env.DSH_HOME || path.join(process.env.USERPROFILE || os.homedir(), '.dsh')
const DEST = path.join(DSH_HOME, 'law-offline')
const SKILLS_SRC = path.join(PKG_ROOT, 'assets', 'skills')

function copy(from, to) {
  if (!fs.existsSync(from)) throw new Error(`缺少源文件: ${from}`)
  fs.mkdirSync(path.dirname(to), { recursive: true })
  fs.copyFileSync(from, to)
  console.log(`[dsh-law-offline] ${path.relative(DEST, to)}`)
}

function copyDir(src, dest) {
  fs.mkdirSync(dest, { recursive: true })
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    const s = path.join(src, entry.name)
    const d = path.join(dest, entry.name)
    if (entry.isDirectory()) copyDir(s, d)
    else fs.copyFileSync(s, d)
  }
}

copy(path.join(PKG_ROOT, 'tools', 'query_law.py'), path.join(DEST, 'tools', 'query_law.py'))
copy(path.join(PKG_ROOT, 'data', 'law.db'), path.join(DEST, 'data', 'law.db'))
if (fs.existsSync(SKILLS_SRC)) {
  copyDir(SKILLS_SRC, path.join(DEST, 'skills'))
  console.log('[dsh-law-offline] skills/ 已同步')
}
console.log(`[dsh-law-offline] 资产目录 = ${DEST}`)
