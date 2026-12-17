# ECA 知识采集站（eca-knowledge-harvest）

**一个公开的共享资料库。** 用 GitHub 云端 runner 从公开来源拉取资料，存进本仓库；
任何人 / 任何 Agent 都可以 `git clone` / `git pull` 取回，也可以下令让它拉新资料或在已存资料里搜索。

> 给 Agent 读的版本在 [`AGENT_GUIDE.md`](AGENT_GUIDE.md) —— 如果你是一个 Agent，直接看那份。

## 定位（是什么 / 不是什么）

- **是**：采料工具（`scripts/`）+ 云端定时任务 + 拉到的公开资料（`data/`）。当公开资料库用。
- **不是**：任何项目的代码仓库。这里**没有**源码、图谱、记忆库、token 或个人数据。
- 拉到的是**公开条目的元数据/摘要**（标题/链接/摘要片段），不是全文、不是判定过的"知识"。
  拿去做什么（进不进某张图）由使用方自己那套判据决定。

## 为什么在云上

实测：Wikipedia API / Google News / DuckDuckGo 在本地网络常超时，GitHub 的海外 runner 能够着。
定时跑、结果自动 commit 回仓库，使用方一条 `git pull` 就拿到。本地够不着也不影响采料。

## 来源（公开、无需 API key）

| 源 key | 用途 | 说明 |
|---|---|---|
| `arxiv` | 论文标题/摘要/作者 | arXiv Atom API |
| `openalex` | 论文元数据/引用数/DOI | OpenAlex works API |
| `wikipedia` | 词条标题/摘要 | Wikipedia search API |
| `wikipedia_zh` | 中文词条标题/摘要 | 中文 Wikipedia search API |
| `crossref` | 论文 DOI/标题/期刊/年份 | Crossref works API |
| `europepmc` | 生物医学/生命科学文献（含预印本、OA） | Europe PMC REST API |
| `doaj` | 开放获取期刊文章 | DOAJ API |
| `gnews` | 新闻/资讯标题·链接·日期·来源 | **Google News RSS 搜索**（替代爬 Google 搜索页，无需 key、结构化） |

调研记录（2026-12-18 联网）：这批源都是免 key 的公开 API。 Semantic Scholar 匿名访问常被限流(429)、
Google Scholar 无 API 且爬取易遇 CAPTCHA，故都不用；改写 Google News RSS 拿 Google 系结果。`dblp`/
`wikidata`/`openlibrary`/`huggingface papers` 本地超时，暂未接入（需要时按同格式加函数即可）。

单源失败会跳过并在产出的 `errors` 栏出声，不影响其它源。

**自动去重**：云端产出前做两层去重——① 跨历史批次（这次和之前 `data/` 里已有的撞）② 本批次跨源
（arxiv/openalex/gnews 撞同一条）。判据 DOI 优先、否则归一化标题；判不了的保留（宁可重复不误删）。
去掉的条目留 `dedup` 审计栏，不静默丢。

## 三种用法

### 1. 取回已有资料
```bash
git clone https://github.com/2489742701/eca-knowledge-harvest.git
cd eca-knowledge-harvest && git pull
ls data/                       # 每次一目录：data/<UTC时间戳>/harvest.json
```

### 2. 在本地已存资料里搜索（不联网）
```bash
python scripts/search.py "knowledge graph"            # 人读
python scripts/search.py "causal" --source gnews      # 只搜某源
python scripts/search.py "graph" --json               # 机读（给 Agent）
```

### 3. 下令云端拉取新资料
GitHub 仓库 Actions 页手动 Run workflow 填 `topics` / `sources`，或调 API：
```bash
curl -X POST \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/repos/2489742701/eca-knowledge-harvest/actions/workflows/harvest.yml/dispatches \
  -d '{"ref":"main","inputs":{"topics":"graph neural network,causal inference","sources":"gnews,arxiv"}}'
```
`topics` / `sources` 都可留空（留空用 `config/topics.json` 的配置）。
拉完自动 commit，稍后 `git pull` 取回。

## 改主题源
改 `config/topics.json` 的 `topics` / `sources` / `per_topic`，提交即可；定时跑会用新配置。

## 安全
- 采料脚本**不读**任何环境变量 token、`~/.git-credentials` 或个人凭据。
- Action 提交只用 GitHub 内置 `GITHUB_TOKEN`（`permissions.contents: write`）。
- `.gitignore` 挡住 token/key/credentials 类文件。
- ⚠️ **公开仓库**：不要把任何私密资料提交进来。
