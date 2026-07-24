# FinScribe

> [English](./README.md) | 中文

基于 Claude Agent SDK 构建的生产级 AI 金融研报生成服务。通过自然语言驱动 Agent 自主完成财务数据采集、指标计算、可视化分析、同行对标、风险研判和研报组装全流程。

> **技术文章** - 详细拆解 FinScribe 如何用 Claude Agent SDK 替代 LangGraph，包含架构设计、代码实现、财务公式和踩坑记录：[FinScribe 技术文章](./article/FinScribe技术文章.md)

## 核心特性

- **Agent 自主编排** - Claude Agent SDK 内置五级上下文压缩，不自研状态机，Agent 自主决策工具调用顺序
- **MCP 工具集成** - 通过 `@tool` 装饰器注册 AKShare 金融数据工具，Agent 按需调用
- **7 个标准化 Skills** - 数据采集、指标计算、可视化、竞品研究、估值建模、报告撰写、报告组装
- **实时流式响应** - WebSocket 推送 Agent 思考过程、工具调用、系统状态
- **Docker 一键部署** - 国内镜像加速，开箱即用
- **中英文界面切换** - 前端支持实时语言切换

## 技术架构

```
用户输入 (公司/股票代码/年份)
        │
        ▼
┌─────────────────────────────────┐
│        ClaudeSDKClient          │
│   (Agent Loop + 上下文压缩)      │
├─────────────────────────────────┤
│  MCP Tools (6个)  │  Skills (7个) │
│  · 资产负债表      │  · 数据采集     │
│  · 利润表          │  · 指标计算     │
│  · 现金流量表      │  · 可视化       │
│  · 财务指标        │  · 竞品研究     │
│  · 股东信息        │  · 估值建模     │
│  · 网络搜索        │  · 报告撰写     │
│                   │  · 报告组装     │
└─────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────┐
│         数据持久化层              │
│  data/financial_statements/     │
│  data/financial_ratios/         │
│  data/final_output/             │
└─────────────────────────────────┘
```

## 快速开始

### Docker 部署（推荐）

```bash
# 构建并启动
docker compose up -d

# 查看日志
docker compose logs -f

# 访问前端
open http://localhost:8000

# 停止
docker compose down
```

### 本地运行

```bash
# 安装依赖
pip install -r requirements.txt

# 启动 Web 服务
python server.py

# 或使用 CLI 模式
python main.py "生成青岛啤酒SH600600的金融研报，分析年份为2023、2024、2025"
```

## 项目结构

```
├── agent.py              # Agent 核心逻辑（CLI 和 Server 共用）
├── config.py             # 模型后端配置（决策 7）
├── main.py               # CLI 入口
├── server.py             # FastAPI 后端 + WebSocket
├── Dockerfile            # Docker 多阶段构建
├── docker-compose.yml    # Docker Compose 编排
├── requirements.txt      # Python 依赖
├── tools/                # MCP 金融数据工具
│   └── akshare_tools.py  # 6 个 @tool 工具
├── skills/               # 7 个标准化 Skills
│   ├── financial_data_collection/
│   ├── financial_ratio_calculation/
│   ├── financial_visualization/
│   ├── competitor_research/
│   ├── valuation_modeling/
│   ├── report_writing/
│   └── report_assembly/
├── frontend/             # Web 前端
│   ├── index.html
│   ├── style.css
│   └── app.js
└── data/                 # 数据持久化（CSV、图表、报告）
```

## API 接口

| Method | Path | 说明 |
|--------|------|------|
| GET | `/` | 前端页面 |
| GET | `/api/health` | 健康检查 |
| POST | `/api/research` | 启动研报任务 |
| GET | `/api/research/{task_id}` | 查询任务状态 |
| GET | `/api/research/{task_id}/report` | 获取研报内容 |
| WS | `/ws/research/{task_id}` | 实时消息推送 |

## 技术栈

| 层级 | 技术 |
|------|------|
| Agent 框架 | Claude Agent SDK |
| 后端 | Python 3.12 + FastAPI + WebSocket |
| 前端 | HTML5 + CSS3 + Vanilla JS |
| 金融数据 | AKShare |
| 数据处理 | Pandas + NumPy + Matplotlib |
| 部署 | Docker + Docker Compose |

## 开发说明

- 代码注释统一使用英文
- Skills 修改互不影响，迭代某个分析环节只需更新对应 Skill
- 新增数据源只需新增 `@tool` 函数并注册到 `create_sdk_mcp_server`
- `config.py` 通过 `os.environ` 直接赋值配置模型后端（Anthropic / Kimi / 阿里通义 / SiliconFlow），导入即生效
- Docker 构建使用国内镜像加速（USTC / 清华 PyPI / 淘宝 npm）

## License

MIT
