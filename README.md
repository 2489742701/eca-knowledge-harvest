# ECA 知识采集站（eca-knowledge-harvest）

一个**独立的公开仓库**，只做一件事：用 GitHub 的云端 runner 从公开学术 API
拉取条目，写成 JSON 存进本仓库，供本地 `git pull` 下来用。

## 它是什么 / 不是什么

- 是：采料工具（`scripts/harvest.py`）+ 定时/手动触发的 Action + 拉到的资料（`data/`）。
- 不是：符号机器的代码仓库。这里**没有**任何主项目源码、`memories.json`、图谱、
  符号层、token 或个人数据。
- 拉到的东西是**公开学术条目的元数据与摘要**（标题/作者/年份/DOI/摘要片段），
  不是论文全文，也不是经过判定的"知识"——进不进图谱由主项目那套人工闸决定。

## 为什么放云上

GitHub Actions 的 runner 在海外，能访问部分本地网络够不着的站点
（实测：Wikipedia API 本地 20s 超时，云端可用；arXiv / OpenAlex 两边都通）。
定时跑、结果自动 commit 回仓库，本地一条 `git pull` 就拿到。

## 源（公开 API，无需 key）

| 源 | 用途 | 认证 |
|---|---|---|
| arXiv Atom API | 论文标题/摘要/作者 | 无 |
| OpenAlex works API | 论文元数据/引用数/DOI | 无 |
| Wikipedia search API | 词条标题/摘要片段 | 无 |

单源失败会**跳过并出声**，不影响其它源（见每次产出里的 `errors` 栏）。

## 怎么用

**改主题**：编辑 `config/topics.json` 的 `topics`，提交即可。

**临时拉指定词**（这也是符号机器"下令"的口）：
在 GitHub 仓库 Actions 页手动 Run workflow 填 `topics`，或调 API：

```bash
curl -X POST \
  -H "Authorization: Bearer <YOUR_TOKEN>" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/repos/2489742701/eca-knowledge-harvest/actions/workflows/harvest.yml/dispatches \
  -d '{"ref":"main","inputs":{"topics":"graph neural network,causal inference"}}'
```

**本地取回**：
```bash
git pull
ls data/            # 每次一目录：data/<UTC时间戳>/harvest.json
```

## 安全

- 脚本**不读取**任何环境变量 token、`~/.git-credentials` 或个人凭据。
- Action 提交产出只用 GitHub 内置的 `GITHUB_TOKEN`（`permissions.contents: write`）。
- `.gitignore` 挡住 token/key/credentials 类文件。
- ⚠️ 这是**公开仓库**：只放可公开的东西；不要把任何私密资料提交进来。
