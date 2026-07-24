# AGENTS.md

This file provides project context and coding guidelines for AI coding assistants.

## Project Overview

**FinScribe** - a production-grade AI agent service built on Claude Agent SDK that generates in-depth equity research reports. It replaces the legacy LangGraph architecture.

Core pipeline: Financial statements collection -> Multi-dimensional analysis -> Peer benchmarking -> Moat analysis -> Risk assessment -> Report generation.

## Tech Stack

- **Language**: Python 3.12+
- **Core Framework**: Claude Agent SDK (`claude_agent_sdk`)
- **Async Runtime**: anyio
- **Financial Data Source**: AKShare (`akshare`), optional fallback TuShare
- **Web Backend**: FastAPI + WebSocket (uvicorn)
- **Frontend**: HTML5 + CSS3 + Vanilla JS (no framework)
- **Config Management**: python-dotenv (`.env` file)
- **Deployment**: Docker multi-stage build (Node.js + Python)
- **Spec-Driven Development**: OpenSpec (`openspec` CLI, schema: spec-driven)

## Key Architecture Decisions

1. **Claude Agent SDK replaces LangGraph** - Leverages SDK's built-in 5-level progressive context compression (Tool Result Budget -> Snip -> Microcompact -> Context Collapse -> Autocompact). No custom context management.
2. **MCP Server wraps financial data tools** - `@tool` decorator + `create_sdk_mcp_server` registers AKShare tools. Tools follow the "few and refined" principle.
3. **Skills + CLI paradigm** - 7 standardized Skills encapsulate report workflow steps. Business logic lives as scripts in each Skill's `scripts/` directory, executed via Bash tool.
4. **System prompt orchestration** - A 4-phase system prompt replaces LangGraph's explicit state graph. Phases: Data Collection -> Metric Calculation -> Analysis & Visualization -> Report Writing.
5. **`.claude/skills/` directory** - Skills are loaded via `skills="all"` in ClaudeAgentOptions. The `.claude/skills` symlink points to `../skills/`.
6. **Bocha AI Search** - Replaces built-in WebSearch (unavailable for non-Anthropic models). Registered as `web_search` MCP tool.
7. **`os.environ` direct assignment** - Use `os.environ["KEY"] = value` instead of `setdefault()` to correctly override pre-existing env vars (e.g. from cc-switch or IDE). Implemented in `config.py`.
8. **ClaudeSDKClient as primary interface** - `async with` context manager + `client.query()` / `client.receive_response()` for streaming.
9. **CSV persistence** - Financial statements saved as UTF-8-SIG CSV to `data/financial_statements/{stock_code}_{year}_{type}.csv`.
10. **Web frontend-backend separation** - FastAPI + WebSocket real-time push + native frontend with i18n (`data-i18n` attributes + JS dictionary + `localStorage`).
11. **Docker multi-stage build** - Stage 1: Node.js installs Claude Code CLI; Stage 2: Python installs dependencies. Chinese mirrors for acceleration (USTC / Tsinghua / npmmirror).

## Code Conventions

- Agent entry uses `anyio.run(main)` as the async entry point
- Tool functions use `@tool` decorator to declare metadata (name, Chinese description, parameter schema)
- Tool functions must include try/except error handling and retry mechanism (default 3 retries with increasing delay); on failure, return error text without breaking the Agent loop
- **Model config via `config.py`** - `os.environ` direct assignment (NOT `setdefault()`). Importing `config` triggers backend configuration as a side effect.
- MCP tool identifier format: `mcp__<server_name>__<tool_name>`, must be added to `allowed_tools`
- Stock codes carry market prefix (e.g. `SH600600`, `SZ000001`)
- All Python code comments must be in English
- Message text is sanitized via `_sanitize_text()` to strip control characters before JSON serialization

## Project Structure

```
Financial_Research_Report_Assistant/
├── AGENTS.md                  # This file
├── README.md                  # English README (primary)
├── README_ZH.md               # Chinese README
├── .env                       # Environment variables (gitignored)
├── .gitignore
├── agent.py                   # Core agent logic (shared by CLI and server)
├── config.py                  # Model backend configuration (Decision 7)
├── main.py                    # CLI entry point
├── server.py                  # FastAPI backend + WebSocket
├── requirements.txt           # Python dependencies
├── Dockerfile                 # Multi-stage build (Node.js + Python)
├── docker-compose.yml         # Docker Compose orchestration
├── .dockerignore
├── .claude/
│   └── skills -> ../skills    # Symlink for Skills loading
├── tools/                     # MCP financial data tools
│   ├── __init__.py
│   └── akshare_tools.py       # 6 @tool functions (balance sheet, income, cash flow, indicators, shareholders, web search)
├── skills/                    # 7 standardized Skills
│   ├── competitor_research/   # Competitor identification via web search
│   ├── financial_data_collection/  # Three financial statements collection
│   ├── financial_ratio_calculation/  # Profitability, solvency, operational ratios
│   ├── financial_visualization/  # Trend charts and comparison charts
│   ├── valuation_modeling/    # Valuation calculations (PE, PB, DCF)
│   ├── report_writing/        # Writing guidelines and templates
│   └── report_assembly/       # Final report assembly
├── frontend/                  # Web frontend
│   ├── index.html             # Three-column layout with i18n
│   ├── style.css              # Dark financial theme
│   └── app.js                 # WebSocket client, i18n dictionary, markdown rendering
├── data/                      # Data persistence
│   ├── financial_statements/  # CSV files (UTF-8-SIG)
│   ├── financial_ratios/      # Calculated ratio CSVs
│   ├── report/                # Interim reports (competitors.json etc.)
│   └── final_output/          # Final research reports (.md)
├── article/                   # Technical article (Markdown + PNG diagrams)
│   ├── FinScribe技术文章.md    # WeChat public account article
│   └── images/                # PNG architecture diagrams (+ SVG sources)
├── doc/                       # Reference materials (gitignored)
├── extra_doc/                 # Additional reference articles (gitignored)
└── openspec/                  # OpenSpec spec-driven development (gitignored)
    └── changes/financial-research-report-agent/
        ├── proposal.md
        ├── design.md          # 11 architecture decisions
        ├── tasks.md           # 8 groups, 58 tasks
        └── specs/             # 6 capability specs
```

## Environment Variables

The `.env` file is **optional**. When present, `config.py` loads it via `load_dotenv()` and applies model backend settings via `os.environ` direct assignment. When absent, the inherited environment (e.g. managed by Trae IDE or shell exports) is used as-is.

If you want to configure a specific backend, create `.env` with ONE backend block uncommented:

```
# Bocha AI Search (required for web_search MCP tool)
BOCHA_API_KEY=

# ---- Anthropic Native ----
# ANTHROPIC_API_KEY=sk-ant-xxxx

# ---- Kimi Backend (kimi-k2.6) ----
# ANTHROPIC_BASE_URL=https://api.kimi.com/coding/
# ANTHROPIC_MODEL=kimi-k2.6
# ANTHROPIC_SMALL_FAST_MODEL=kimi-k2.6
# KIMI_API_KEY=xxxx

# ---- Aliyun Tongyi Backend (qwen3.7-max) ----
# ANTHROPIC_BASE_URL=https://dashscope.aliyuncs.com/apps/anthropic
# ANTHROPIC_MODEL=qwen3.7-max
# ANTHROPIC_DEFAULT_HAIKU_MODEL=qwen3.7-max
# ANTHROPIC_DEFAULT_SONNET_MODEL=qwen3.7-max
# ANTHROPIC_DEFAULT_OPUS_MODEL=qwen3.7-max
# ALI_API_KEY=xxxx

# ---- SiliconFlow Backend (DeepSeek) ----
# ANTHROPIC_BASE_URL=https://api.siliconflow.cn
# ANTHROPIC_MODEL=deepseek-ai/DeepSeek-V4-Pro
# SILICONFLOW_API_KEY=xxxx
```

## Running the Service

```bash
# Web server (recommended)
python server.py
# or: python -m uvicorn server:app --host 0.0.0.0 --port 8000

# CLI mode
python main.py "Generate financial report for Qingdao Beer SH600600, years 2023, 2024, 2025"

# Docker
docker compose up -d
```

## OpenSpec Workflow

This project uses OpenSpec for spec-driven development. Active change: `financial-research-report-agent`.

Common commands:
- `openspec list` - List all changes
- `openspec validate financial-research-report-agent` - Validate change
- `openspec show financial-research-report-agent` - Show change details
- `openspec status` - Check task completion progress
- `openspec archive financial-research-report-agent` - Archive after implementation

Workflow: proposal -> specs -> design -> tasks -> implementation -> archive.

## Development Notes

- Do not build custom context management - trust and rely on Claude Agent SDK's built-in capabilities
- Adding a new data source only requires a new `@tool` function registered to `create_sdk_mcp_server` - no Agent core changes needed
- Skills are independent - updating one analysis step only requires updating the corresponding Skill
- `.env` contains API keys - never commit to version control
- The full report generation pipeline (4 phases) takes 20+ minutes; the Agent collects data for multiple competitors across multiple years
- `config.py` applies model backend settings on import (side effect) - import it before any module that uses `claude_agent_sdk`
