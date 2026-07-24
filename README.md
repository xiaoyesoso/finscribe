# FinScribe

> English | [中文](./README_ZH.md)

A production-grade AI financial research report generation service built on Claude Agent SDK. The Agent autonomously completes the entire workflow: financial data collection, metric calculation, visualization, peer comparison, risk assessment, and report assembly - all driven by natural language.

> **Tech Article** - Read the full deep-dive on how FinScribe replaces LangGraph with Claude Agent SDK, including architecture decisions, code walkthroughs, and financial formulas: [FinScribe 技术文章](./article/FinScribe技术文章.md)

## Key Features

- **Autonomous Agent Orchestration** - Claude Agent SDK with built-in 5-level context compression; no custom state machine needed
- **MCP Tool Integration** - AKShare financial data tools registered via `@tool` decorator; Agent calls them on demand
- **7 Standardized Skills** - Data collection, ratio calculation, visualization, competitor research, valuation modeling, report writing, report assembly
- **Real-time Streaming** - WebSocket pushes Agent thoughts, tool calls, and system status in real time
- **Docker Deployment** - Chinese mirror acceleration, ready out of the box
- **Bilingual UI** - Frontend supports instant Chinese/English language switching

## Architecture

```
User Input (Company / Stock Code / Years)
        │
        ▼
┌─────────────────────────────────┐
│        ClaudeSDKClient          │
│   (Agent Loop + Compression)    │
├─────────────────────────────────┤
│  MCP Tools (6)    │  Skills (7)  │
│  · Balance Sheet   │  · Data Coll │
│  · Income Stmt     │  · Ratios    │
│  · Cash Flow       │  · Visual    │
│  · Indicators      │  · Compet.   │
│  · Shareholders    │  · Valuation │
│  · Web Search      │  · Writing   │
│                    │  · Assembly  │
└─────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────┐
│       Data Persistence          │
│  data/financial_statements/     │
│  data/financial_ratios/         │
│  data/final_output/             │
└─────────────────────────────────┘
```

## Quick Start

### Docker (Recommended)

```bash
# Build and start
docker compose up -d

# View logs
docker compose logs -f

# Access the UI
open http://localhost:8000

# Stop
docker compose down
```

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Start web server
python server.py

# Or use CLI mode
python main.py "Generate financial report for Qingdao Beer SH600600, years 2023, 2024, 2025"
```

## Project Structure

```
├── agent.py              # Core agent logic (shared by CLI and server)
├── config.py             # Model backend configuration (Decision 7)
├── main.py               # CLI entry point
├── server.py             # FastAPI backend + WebSocket
├── Dockerfile            # Docker multi-stage build
├── docker-compose.yml    # Docker Compose orchestration
├── requirements.txt      # Python dependencies
├── tools/                # MCP financial data tools
│   └── akshare_tools.py  # 6 @tool functions
├── skills/               # 7 standardized skills
│   ├── financial_data_collection/
│   ├── financial_ratio_calculation/
│   ├── financial_visualization/
│   ├── competitor_research/
│   ├── valuation_modeling/
│   ├── report_writing/
│   └── report_assembly/
├── frontend/             # Web frontend
│   ├── index.html
│   ├── style.css
│   └── app.js
└── data/                 # Data persistence (CSV, charts, reports)
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Frontend page |
| GET | `/api/health` | Health check |
| POST | `/api/research` | Start research task |
| GET | `/api/research/{task_id}` | Get task status |
| GET | `/api/research/{task_id}/report` | Get report content |
| WS | `/ws/research/{task_id}` | Real-time message stream |

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Agent Framework | Claude Agent SDK |
| Backend | Python 3.12 + FastAPI + WebSocket |
| Frontend | HTML5 + CSS3 + Vanilla JS |
| Financial Data | AKShare |
| Data Processing | Pandas + NumPy + Matplotlib |
| Deployment | Docker + Docker Compose |

## Development Notes

- All code comments are in English
- Skills are independent - updating one analysis step doesn't affect others
- Adding a new data source only requires a new `@tool` function registered to `create_sdk_mcp_server`
- `config.py` applies model backend settings (Anthropic / Kimi / Aliyun / SiliconFlow) via `os.environ` direct assignment on import
- Docker build uses Chinese mirrors (USTC / Tsinghua PyPI / Taobao npm)

## License

MIT
