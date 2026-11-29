# dsh-law-offline — 法律顾问（离线版）

面向**普通人**的法律咨询 DSH 插件。装完即用，不需要联网。

## 它是什么

五格组成一个特化 Agent：

| 格子 | 内容 |
|---|---|
| 通用 LLM | DeepSeek（不变） |
| 特化 role | 「法律顾问」persona：面向老百姓，不说行话，先问事实再讲法律 |
| 特化 skill | `law-lookup`（怎么查法条）+ `law-advice-style`（怎么跟普通人讲） |
| 特化 tool | `tools/query_law.py`（查库）＋ `legal_*` 工具（审合同条款） |
| 特化知识库 | `data/law.db` — **1528 条法条结构** |

## 知识库内容

| 法律 | 条数 | 公布 |
|---|---|---|
| 中华人民共和国民法典 | 1260 | 2020-05-28 |
| 中华人民共和国劳动法 | 107 | 2018-12-29 |
| 中华人民共和国劳动合同法 | 98 | 2012-12-28 |
| 中华人民共和国消费者权益保护法 | 63 | 2013-10-25 |

**数据来源**：国家法律法规数据库（flk.npc.gov.cn）的官方条款树。
条款编号、所属编/章/节、公布与施行日期均为官方数据。1528 条全部配了模型生成的要点摘要。

## ⚠️ 能力边界（重要）

**库里有条款编号和结构，没有法条原文。**

- `summary` 是**模型生成的要点**，不是法条原文
- 引用具体表述必须查官方原文
- 建议标明「不是正式法律意见」

**为什么没有原文**：人大把法律原文的 PDF/docx 放在内网对象存储
（`flkoss.obs-bj2-internal.cucloud.cn` / `172.16.220.27`），公网访问不到。
这是数据源本身的设计，不是技术问题。

## 安装

```bash
dsh plugin --profile <profile> add file:/path/to/law_offline
```

**pnpm 会拦 postinstall**（`ERR_PNPM_IGNORED_BUILDS`），所以资产要手动铺一次：

```bash
node scripts/postinstall.js
```

它会把 `law.db`、`query_law.py`、`skills/` 铺到 `$DSH_HOME/law-offline/`。

然后把 `dsh-law-offline` 加进 profile 的 `bundles`：

```json
"dsh": { "profile": { "bundles": [ "...", "dsh-law-offline" ] } }
```

## 使用

新建会话，模式选「**法律顾问**」。

### 工具命令

```bash
python tools/query_law.py list                     # 库内四部法
python tools/query_law.py stats                    # 摘要覆盖率
python tools/query_law.py article 第四百六十四条     # 按条号
python tools/query_law.py find 押金                 # 关键词
python tools/query_law.py chapter 民法典 租赁        # 列某章全部条款
```

---

## 技术说明：preset 是怎么生效的

**这一段写给要改这个包的人。踩过坑，别再踩一遍。**

### 目录扫描机制已废弃

早期做法是把 preset 做成目录：

```
config/agent-presets/legal-advisor/
  preset.yml
  agent.cordis.yml
  skills/
```

再靠 `postinstall.js` 拷进 `~/.dsh/.agent-presets/legal-advisor/`，以为就注册了。

**但当前 DSH 的 `@deepseek-ai/dsh-agent-preset-registry` 不扫描任何目录**，
只认 `cordis.patch.yml` 里 `@deepseek-ai/dsh-agent-preset` 的声明行。

那套目录里写什么都没人读。表现是：插件装着、bundle 在、`include:` 显示 active，
**但模式列表里什么都没有**。财报离线版当初也栽在这里。

### 现在的方式：声明 + 资产分离

```
cordis.patch.yml          ← 声明行：id / name / description / order / plugins
$DSH_HOME/law-offline/    ← 资产：law.db、query_law.py、skills/
```

persona 里用 `$env:DSH_HOME`（pwsh）或 `$DSH_HOME`（bash）拼脚本绝对路径；
`skill-filesystem` 的 `customSkillDirs` 用 `process.env.DSH_HOME` 计算。

### 怎么验证真的能用

**不要看 `bundles` 里有没有、目录建没建、`include:` 是不是 active——这三样都能在没装好的时候成立。**

唯一判据是问注册表要列表，返回里有 `id` 且**没有 `broken` 字段**才算真能用：

```json
{"id":"legal-advisor","name":"法律顾问","order":6,"isDefault":false}
```

### 两个坑

1. **pnpm 拦 build script**：`ERR_PNPM_IGNORED_BUILDS`。要么 `pnpm approve-builds` 放行，
   要么手动 `node scripts/postinstall.js`。否则资产不会更新。
2. **`!!js` 标签**：`cordis.patch.yml` 里的 `!!js` 是 DSH 自定义标签，标准 YAML 解析器会报错，
   这是正常的，不影响 DSH 加载。

## 已知未做

- 司法解释、地方性法规、判例
- 法条原文（受限，见上）
- 可视化（目前只有文字和表格）
