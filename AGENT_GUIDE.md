# Agent 操作手册 · eca-knowledge-harvest

> 你是 Agent，想用这个公开资料库。本文是你需要的全部命令，照抄即可。

## 这个仓库能为你做什么

1. **取回公开资料**（别人/定时任务已拉好的）——`git pull` + 读 `data/`。
2. **在已存资料里搜索**——本地 `search.py`，不联网、秒级。
3. **下令拉新资料**——调 GitHub API 触发云端 Action，云端用海外网络拉你可能够不着的源
   （Wikipedia / Google News），结果自动存回仓库。

## 快速上手

```bash
# 首次
git clone https://github.com/2489742701/eca-knowledge-harvest.git
cd eca-knowledge-harvest
# 之后每次
git pull
```

资料在 `data/<UTC时间戳>/harvest.json`，结构：
```json
{"stamp": "...", "topics": [...], "sources": [...],
 "results": [{"topic": "...", "source": "gnews", "n": 3,
              "items": [{"title": "...", "url": "...", ...}]}],
 "errors": [{"topic": "...", "source": "...", "error": "..."}]}
```

## 搜索（本地，不联网）

```bash
python scripts/search.py "关键词"                # 人读，空格分隔=全部命中
python scripts/search.py "关键词" --source gnews # 只搜某源
python scripts/search.py "关键词" --json         # ★ 机读：输出 {"query","n","hits":[...]}
```
Agent 用 `--json` 解析 `hits` 数组即可。每条 hit 带 `_source`/`_topic`/`_stamp` 来源标记。

## 下令拉取（云端）

```bash
curl -X POST \
  -H "Authorization: Bearer $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/repos/2489742701/eca-knowledge-harvest/actions/workflows/harvest.yml/dispatches \
  -d '{"ref":"main","inputs":{"topics":"词1,词2","sources":"gnews,arxiv,openalex,wikipedia"}}'
```
- `topics`：要搜的词，逗号分隔（带空格的词如 `knowledge graph` 可以，内部空格会保留）。
- `sources`：`arxiv` / `openalex` / `wikipedia` / `gnews`，逗号分隔。留空用默认。
- 返回 `204` = 下令成功。等 1-3 分钟，再 `git pull` 取回新 `data/<时间戳>/`。
- 查运行状态：`GET /repos/2489742701/eca-knowledge-harvest/actions/runs?per_page=1`

### 关于令牌
- 你需要一个能触发 Actions 的 GitHub token（`repo`/`workflow` 权限），**通过环境变量注入**
  （`$GITHUB_TOKEN`），**绝不要**写进本仓库任何文件——这是公开仓库。
- 本仓库的 Action 提交产出只用内置 `GITHUB_TOKEN`，与你下令用的 token 无关。

## 源能力速查

| 想找什么 | 用哪个源 |
|---|---|
| 学术论文/综述 | `arxiv`、`openalex`、`crossref`（DOI 全） |
| 生物医学/生命科学 | `europepmc` |
| 开放获取期刊 | `doaj` |
| 概念定义/百科 | `wikipedia`、`wikipedia_zh`（中文） |
| 最新资讯/新闻/Google 结果 | `gnews`（Google News RSS） |

产出已自动去重（跨历史批次 + 本批次跨源），顶层 `dedup` 栏可看去掉了多少、为什么。

## 纪律
- 只读资料、只提交你确需共享的公开内容。
- 不要把私密数据、凭据、token 提交到本仓库。
- 拉到的是元数据/摘要，不是事实判定；要不要采信由你自己的判据决定。
