# 科小助 —— 中国科大校园生活多智能体问答助手

面向「一〇七杯」算力与智能体开发大赛（智能体赛道 · 本科生组）的项目实现。

科小助是一个基于大语言模型 + RAG（检索增强生成）+ 多智能体协作的校园信息问答助手：用户用自然语言提问，助手识别意图后，从校园公开知识库检索信息或调用结构化数据工具，返回**带来源引用**的准确答案，支持多轮对话。

---

## 目录

1. [功能特性](#1-功能特性)
2. [系统架构](#2-系统架构)
3. [目录结构](#3-目录结构)
4. [环境要求](#4-环境要求)
5. [快速开始](#5-快速开始)
6. [大模型 API 配置](#6-大模型-api-配置)
7. [知识库数据管理](#7-知识库数据管理)
8. [HTTP 接口文档](#8-http-接口文档)
9. [前端页面](#9-前端页面)
10. [自测](#10-自测)
11. [常见问题 FAQ](#11-常见问题-faq)

---

## 1. 功能特性

- **多智能体编排**：意图路由 Agent 将问题分发到 工具 Agent（校车查询）/ 知识库 Agent（RAG 问答）/ 通用 Agent（闲聊）
- **RAG 问答**：本地 TF-IDF（jieba 分词）+ 关键词重叠混合检索，无需外部 embedding 服务，跨平台零依赖
- **答案溯源**：回答附带知识来源（文档标题 + 官方 URL），可在前端点击跳转
- **工具调用**：校车时刻表结构化查询（`backend/data/bus.json`），支持按校区/线路关键词过滤
- **图形化设置面板**：桌面窗口或网页右上角「设置」即可配置 API Key / 接口地址 / 模型，保存即生效，支持一键测试连接、清除 Key，无需改代码或重启（后端也会自动生效）
- **桌面版 GUI**：点击 `run.bat` 直接弹出对话窗口（tkinter 实现，零额外依赖），也可选网页版
- **多轮对话**：两种界面均保留完整会话上下文
- **离线演示模式**：未配置 LLM API 时自动降级为规则回答，无 key 也能完整跑通调试；配置后由大模型生成自然语言回答
- **跨平台**：Windows / Linux / macOS 均可运行

## 2. 系统架构

```
用户 → Web 聊天界面（frontend/index.html，单页 HTML+JS）
         │  HTTP JSON
         ▼
      FastAPI 后端（backend/main.py）
         │
         ▼
     主控 Agent（orchestrator.py：意图路由 + 编排）
         │
         ├── 工具 Agent（tool_agent.py）→ 校车时刻工具（tools/bus.py → data/bus.json）
         ├── 知识库 Agent（rag_agent.py）→ RAG 检索（rag/retriever.py → data/*.md 索引）
         └── 通用 Agent（闲聊/引导，由 LLM 或内置兜底回答）
```

**回答流程**：

1. 路由：`router.py` 先尝试用 LLM 判断问题意图（`tool_bus` / `knowledge` / `general`），LLM 不可用时回退关键词规则
2. 分发：`orchestrator.py` 按意图调用对应子 Agent
3. 检索：知识库 Agent 将问题向量化，与文档片段做混合相似度排序（TF-IDF 余弦相似度 70% + 关键词重叠 30%），取 Top-K（默认 4）
4. 生成：把检索片段作为上下文交给 LLM 生成回答（要求标注 `[片段N]` 引用）；LLM 不可用时返回检索摘要

## 3. 目录结构

```
107/
├── README.md                    # 本文档
├── LICENSE                      # MIT 开源协议
├── requirements.txt             # Python 依赖
├── run.sh                       # Linux / macOS 一键启动（桌面 GUI）
├── run.bat                      # Windows 一键启动（桌面 GUI）
├── gui.py                       # 桌面版 GUI（tkinter，零额外依赖）
├── backend/
│   ├── __init__.py
│   ├── main.py                  # 网页版 FastAPI 入口（/api/chat、/api/settings、/api/health）
│   ├── config.py                # 配置（环境变量 + settings.json，LLM、检索参数）
│   ├── build_index.py           # 构建检索索引（python -m backend.build_index）
│   ├── verify.py                # 离线自测（python -m backend.verify）
│   ├── index_cache.pkl          # 生成的索引缓存（自动生成，勿提交）
│   ├── settings.json            # 配置保存文件（自动生成，含 API Key，勿提交）
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── llm.py               # LLM 客户端（OpenAI 兼容接口，含离线降级）
│   │   ├── router.py            # 意图路由（LLM + 关键词兜底）
│   │   ├── orchestrator.py      # 主控智能体
│   │   ├── rag_agent.py         # 知识库问答 Agent（RAG）
│   │   └── tool_agent.py        # 工具调用 Agent
│   ├── rag/
│   │   ├── __init__.py
│   │   ├── loader.py            # 文档加载（解析标题与来源）
│   │   ├── splitter.py          # 文档切分（段落累积 + 重叠）
│   │   └── retriever.py         # 混合检索（TF-IDF + 关键词重叠）
│   ├── tools/
│   │   ├── __init__.py
│   │   └── bus.py               # 校车时刻表查询工具
│   └── data/                    # 知识库数据（.md 文档 + bus.json）
└── frontend/
    └── index.html               # 单页聊天界面
```

## 4. 环境要求

- Python ≥ 3.10（已在 3.14 验证）
- pip
- 联网（可选）：仅在配置大模型 API 时需要；离线模式不联网

## 5. 快速开始

### 桌面版 GUI（推荐，傻瓜式）

**Windows**：双击 `run.bat`，脚本自动完成「建虚拟环境 → 装依赖 → 建索引」，然后**直接弹出桌面聊天窗口**，无需打开浏览器。

**Linux / macOS**：`bash run.sh`。有图形桌面环境时弹出桌面窗口；无桌面环境或缺少 tkinter 时自动切换为网页版（http://localhost:8000），并提示安装命令（`sudo apt install python3-tk`）。

窗口内即可完成全部操作：

- 输入问题回车对话（支持多轮）
- 右上角「设置」→ 配置 API Key / 接口地址 / 模型 → 「保存并测试连接」
- 顶部状态灯实时显示「大模型已连接 / 离线演示模式」
- 来源链接可直接点击跳转官方页面

### 网页版（可选，适合服务器/无桌面环境）

```bash
# 1. 创建虚拟环境并安装依赖
python -m venv .venv
.venv/bin/pip install -r requirements.txt        # Windows: .venv\Scripts\pip install -r requirements.txt

# 2. 构建知识库检索索引（新增/修改数据后需重新执行）
.venv/bin/python -m backend.build_index          # Windows: .venv\Scripts\python -m backend.build_index

# 3. 启动服务
.venv/bin/uvicorn backend.main:app --host 0.0.0.0 --port 8000
```

浏览器打开 **http://localhost:8000** 即可对话（同样支持网页内的设置面板）。

## 6. 大模型 API 配置

### 6.1 方式一：桌面/网页设置面板（推荐，傻瓜式）

**桌面版 GUI**：运行 `run.bat` 弹出窗口 → 点右上角 **「设置」** 按钮。

**网页版**：打开 http://localhost:8000 → 点击右上角 **「设置」**（或点击顶部的连接状态徽章）。

两种方式操作一致：

1. 输入 **API Key**（赛事「词元计划」分发的 key）
2. 输入 **接口地址 Base URL**（词元计划提供的 OpenAI 兼容地址，形如 `https://xxx/v1`）
3. 输入 **模型名称**（如 `deepseek-v4`、`GLM5.2`）
4. 点击 **「保存并测试连接」** —— 保存后会立即调用一次大模型验证连通性，弹出「保存成功，大模型连接正常」即配置完成

其他说明：

- 配置保存在 `backend/settings.json`，**保存即生效，无需重启服务**
- 设置面板会以掩码形式显示已保存的 Key（如 `sk-tes****789`），不会明文回传前端
- 「仅保存」只保存不测试；「清除已保存的 Key」可一键回到离线演示模式
- 空字段表示「保持不变」，不会覆盖已保存的值

### 6.2 方式二：环境变量（服务器部署用）

```bash
export LLM_API_KEY="组委会分发的 key"
export LLM_BASE_URL="词元计划提供的接口地址（OpenAI 兼容，形如 https://xxx/v1）"
export LLM_MODEL="deepseek-v4"    # 或 GLM5.2 等赛事可用模型
```

Windows PowerShell 对应写法：

```powershell
$env:LLM_API_KEY = "组委会分发的 key"
$env:LLM_BASE_URL = "https://xxx/v1"
$env:LLM_MODEL = "deepseek-v4"
```

**生效优先级**：环境变量 > `settings.json`（网页面板保存）> 默认值。即设置面板的 Key 只在未设置环境变量时生效，环境变量适合固定部署环境。

验证是否生效：启动后访问 `http://localhost:8000/api/health`，`llm_available` 应为 `true`。

### 6.3 环境变量总表

| 变量 | 默认值 | 说明 |
| ---- | ------ | ---- |
| `LLM_API_KEY` | 空 | 大模型 API key；为空时进入离线演示模式 |
| `LLM_BASE_URL` | 空 | API 地址，OpenAI 兼容格式（内部自动拼接 `/chat/completions`） |
| `LLM_MODEL` | `deepseek-v4` | 模型名称 |
| `LLM_TIMEOUT` | `30` | LLM 请求超时（秒） |
| `RETRIEVE_TOP_K` | `4` | 检索返回的片段数量 |

### 6.4 离线演示模式

未设置 `LLM_API_KEY` / `LLM_BASE_URL`（或调用失败）时，系统自动降级：

- 意图路由：使用关键词规则
- 知识库问答：返回检索到的片段摘要，并提示「离线演示模式」
- 闲聊：返回内置引导语

此模式无需联网，适合开发调试；正式使用请配置真实 API。

### 6.5 接入其他 OpenAI 兼容服务

任意提供 OpenAI 风格 `/chat/completions` 接口的服务均可接入（网页面板或环境变量均可）：

```bash
export LLM_BASE_URL="http://localhost:11434/v1"   # Ollama 本地模型
export LLM_API_KEY="ollama"
export LLM_MODEL="qwen2.5"
```

## 7. 知识库数据管理

### 7.1 文档格式（`backend/data/*.md`）

每个 `.md` 文件为一篇文档，约定格式：

```markdown
# 图书馆

> 来源：https://lib.ustc.edu.cn/本馆概况/日常开放时间

## 总体说明
正文内容……
```

- **第一行**：`# 标题`（作为来源展示名）
- **第二行**：`> 来源：URL`（回答中的引用链接）
- 正文用 `##` 二级标题分节，切分器按段落切块（约 300 字/块，带 80 字重叠）

### 7.2 结构化工具数据（`backend/data/bus.json`）

校车时刻走工具调用（不走 RAG），格式：

```json
{
  "note": "说明文字",
  "lines": [
    {
      "name": "东区—西区 校园巴士",
      "direction": "东区→西区",
      "departure": "东区北门",
      "arrival": "西区北门",
      "schedule": "工作日 7:30-21:30 每 15 分钟一班",
      "fare": "免费"
    }
  ]
}
```

用户问「东区到西区的校车」时，工具会按线路名/方向/站点与问题做关键词匹配，返回相关线路。

### 7.3 数据替换与重建索引

仓库自带的 `图书馆.md` 为官方公开数据，其余 .md 与 bus.json 均为**示例数据**（已标注），参赛前请替换为教务处、后勤集团、网络信息中心、体育教学部等官方公开信息，并注明来源 URL。

**修改任何 `.md` 后必须重新构建索引：**

```bash
.venv/bin/python -m backend.build_index
```

## 8. HTTP 接口文档

服务地址：`http://localhost:8000`

### 8.1 POST `/api/chat` — 对话

请求体（messages 为完整会话历史，支持多轮）：

```json
{
  "messages": [
    { "role": "user", "content": "图书馆几点开门" }
  ]
}
```

响应：

```json
{
  "reply": "东区图书馆服务台（2楼中）开放时间为周一至周日 8:00-22:00……",
  "sources": [
    { "title": "图书馆", "url": "https://lib.ustc.edu.cn/本馆概况/日常开放时间" }
  ],
  "intent": "knowledge"
}
```

| 字段 | 说明 |
| ---- | ---- |
| `reply` | 助手回答文本 |
| `sources` | 引用来源列表（`title` 文档名，`url` 官方链接，可能为空） |
| `intent` | 意图：`tool_bus`（校车）/ `knowledge`（知识问答）/ `general`（闲聊） |

调用示例（curl）：

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"messages":[{"role":"user","content":"校车几点发车"}]}'
```

### 8.2 GET `/api/health` — 健康检查

```json
{ "status": "ok", "llm_available": false, "model": "deepseek-v4" }
```

### 8.3 GET `/api/settings` — 读取配置

返回当前生效的大模型配置（Key 仅返回掩码，不泄露明文）：

```json
{
  "api_key_set": true,
  "api_key_masked": "sk-tes****789",
  "base_url": "https://xxx/v1",
  "model": "deepseek-v4",
  "llm_available": true
}
```

### 8.4 POST `/api/settings` — 保存配置

请求体（**字段为空字符串表示清除，`null` 或省略表示保持不变**）：

```json
{
  "api_key": "新的key",
  "base_url": "https://xxx/v1",
  "model": "deepseek-v4",
  "test": false
}
```

| 字段 | 说明 |
| ---- | ---- |
| `api_key` | 为空字符串则清除已保存的 Key |
| `base_url` | 接口地址，空字符串清除 |
| `model` | 模型名称，空字符串清除 |
| `test` | 设为 `true` 时保存后实际调用一次 LLM 验证连通性，响应中返回 `test_ok` |

保存后立即生效（无需重启），响应与 GET 相同；`test=true` 时多返回 `"test_ok": true/false`。

curl 示例：

```bash
curl -X POST http://localhost:8000/api/settings \
  -H "Content-Type: application/json" \
  -d '{"api_key":"sk-xxx","base_url":"https://xxx/v1","model":"deepseek-v4","test":true}'
```

## 9. 前端页面

### 9.1 桌面版 GUI（`gui.py`，默认方式）

Python 自带的 tkinter 实现，**无需任何额外依赖**。运行 `run.bat` / `bash run.sh` 直接弹出桌面窗口：

- 聊天区：用户/助手气泡区分显示，支持多轮对话
- 每条回答下方显示意图标签与引用来源，来源链接可点击（自动打开浏览器）
- 预置常见问题快捷按钮（校车 / 图书馆 / 办事流程）
- 顶部状态灯：绿=大模型已连接，黄=离线演示模式
- 「设置」窗口：API Key（可显示/隐藏）、接口地址、模型名；「保存并测试连接」「仅保存」「清除 Key」；保存即生效，无需重启
- 「清空对话」重置会话
- LLM 调用在后台线程执行，对话时界面不卡顿

### 9.2 网页版（`frontend/index.html`，可选）

`frontend/index.html` 为单页聊天界面，由 FastAPI 直接托管（访问 `/` 即得），功能与桌面版一致：

- 输入问题回车发送，支持多轮对话
- 每条回答展示意图标签与引用来源（可点击跳转官方页面）
- 底部预置三个常见问题快捷按钮
- 右上角显示大模型连接状态（绿点=已连接，黄点=离线演示模式），点击可打开设置面板
- **设置面板**：可视化配置 API Key / 接口地址 / 模型，支持「保存并测试连接」「仅保存」「清除 Key」，配置保存后立即生效
- 「清空对话」按钮重置会话
- 无需构建工具、无需安装 Node

## 10. 自测

不依赖 API key 的离线全流程自测：

```bash
.venv/bin/python -m backend.verify
```

覆盖：索引构建、检索质量、意图路由、多智能体编排、回答生成。全部通过输出「全部离线自测通过」。

## 11. 常见问题 FAQ

**Q：启动时提示端口被占用？**
换端口启动：`uvicorn backend.main:app --port 8001`，或先结束占用进程。

**Q：`llm_available` 一直是 false？**
未配置大模型。两种方式：网页「设置」面板填入 Key/地址/模型后点「保存并测试连接」，或设置 `LLM_API_KEY` / `LLM_BASE_URL` 环境变量后重启。

**Q：在网页上改了 API Key 需要重启服务吗？**
不需要。「设置」面板保存后立即生效（后端实时重新加载配置）。

**Q：API Key 保存在哪里？安全吗？**
保存在 `backend/settings.json`（纯本地文件，已加入 `.gitignore`，不会提交到 git）。接口回读时只返回掩码（如 `sk-tes****789`），不会把明文 Key 回传浏览器。注意不要将 `settings.json` 分享给他人。

**Q：环境变量和网页设置的 Key 哪个生效？**
环境变量优先。若部署时设置了 `LLM_API_KEY` 环境变量，网页设置面板中保存的 Key 不会生效（面板中会显示该环境变量的掩码）。

**Q：配置了 key 但回答仍是「离线演示模式」？**
服务端日志会打印 `[llm] 调用失败，降级离线模式: ...`，按提示检查 base_url 是否以 `/v1` 结尾、key 是否正确、网络是否可达。也可以在设置面板点「保存并测试连接」直接验证。

**Q：修改了 data 下的文档，回答没变化？**
检索用的是索引缓存 `backend/index_cache.pkl`，修改文档后需重新执行 `python -m backend.build_index`。

**Q：问校车问题返回了全部线路？**
工具按关键词匹配，问「东区到西区」只会返回同时命中两个地点的线路；若问题太宽泛（如只说「校车」）会返回全部线路。

**Q：检索不到相关内容？**
知识库目前文档有限，且大部分为示例数据。请先按第 7 节替换/补充官方数据并重建索引；也可提高 `RETRIEVE_TOP_K` 增加召回。

**Q：Windows 控制台中文乱码？**
仅为控制台编码显示问题，不影响功能；`run.bat` 已内置 `PYTHONIOENCODING=utf-8`，手动运行时请自行设置。

**Q：Linux 上运行 `run.sh` 报 tkinter 相关错误？**
桌面版 GUI 依赖 tkinter，Debian/Ubuntu 需先安装：`sudo apt install python3-tk`。无图形桌面环境的服务器请改用网页版（uvicorn 命令）。

**Q：桌面版和网页版配置的 API Key 是同一个吗？**
是。两者共用 `backend/settings.json`，任何一处保存后另一处重启即生效。

**Q：如何把服务部署到 Linux 服务器？**
与本地一致：克隆代码 → `bash run.sh`。如需长期运行建议配合 `systemd` 或 `nohup`，例如：
`nohup .venv/bin/uvicorn backend.main:app --host 0.0.0.0 --port 8000 > app.log 2>&1 &`

---

## 12. 开源协议

本项目基于 [MIT License](LICENSE) 开源。使用或分发本项目时，请保留版权声明与许可声明原文。

