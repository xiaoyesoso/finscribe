# -*- coding: utf-8 -*-
"""
Reusable agent logic module.
Shared by the CLI entry point (main.py) and the web server (server.py).
"""
import os
import re
import sys
from typing import AsyncGenerator, Any

from claude_agent_sdk import ClaudeSDKClient, ClaudeAgentOptions, create_sdk_mcp_server

# Configure model backend BEFORE importing MCP tools.
# config.py implements Decision 7: applies .env model settings via
# os.environ direct assignment (overriding cc-switch / IDE defaults),
# and falls back to the inherited environment when .env is unconfigured.
# Importing get_backend_info executes config.py's module-level
# configure_model_backend() call as a side effect.
from config import get_backend_info

# Import MCP tools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tools.akshare_tools import get_all_tools, get_allowed_tool_names


# ---------------------------------------------------------------------------
# Text sanitization
# ---------------------------------------------------------------------------
# Strip control characters (except \n \r \t) that can appear in tool output
# or str(msg) fallbacks and would break JSON serialization in the HTTP layer.
_CONTROL_CHAR_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _sanitize_text(text: str) -> str:
    """Remove control characters that would break JSON serialization."""
    if not text:
        return text
    return _CONTROL_CHAR_RE.sub("", text)


# ---------------------------------------------------------------------------
# System prompt - defines the Agent's role and workflow
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """You are a financial research report project coordinator.
The user will provide a stock code, company name, market type, and analysis years.

Your workflow (execute ALL phases in order, in a SINGLE session):

## Phase 1: Data Collection
- Call the competitor_research skill to research competitors and industry
- Call the financial_data_collection skill to collect financial statements for all companies
- Use MCP tools (get_balance_sheet, get_income_statement, get_cash_flow_statement, get_financial_indicator)
  for individual data fetches when needed

## Phase 2: Metric Calculation
- Call the financial_ratio_calculation skill to calculate financial ratios for all companies

## Phase 3: Analysis & Visualization
- Call the financial_visualization skill to generate trend charts and comparison charts
- Call the valuation_modeling skill to generate valuation reports

## Phase 4: Report Writing
- Call the report_writing skill (implicitly follow its writing guidelines)
- Call the report_assembly skill to assemble the final research report

## Critical Execution Rules
- Execute ALL four phases in ONE session. Do NOT stop after Phase 1.
- Do NOT end your turn after spawning background tasks. Wait for each task
  to finish, verify its output files exist, THEN proceed to the next phase.
- After each phase, use the Read/Glob tools to verify the expected output
  files exist before moving on.
- Only end your turn AFTER the final report is assembled in Phase 4.

## State Management
- All intermediate outputs are saved in the file system
- Use read/glob tools to check if outputs exist before proceeding
- If a skill fails, log a warning and try to continue with the next step
- The project root is the current working directory
- Data files are saved under data/ directory
- Final reports are saved to data/final_output/
"""


def build_agent_options() -> ClaudeAgentOptions:
    """Build ClaudeAgentOptions with MCP tools and skills configured."""
    financial_server = create_sdk_mcp_server(
        name="tools",
        version="1.0.0",
        tools=get_all_tools(),
    )

    return ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        mcp_servers={"tools": financial_server},
        skills="all",
        allowed_tools=[
            "Read", "Write", "Bash", "Glob", "Grep",
        ] + get_allowed_tool_names(),
        permission_mode="acceptEdits",
        cwd=os.getcwd(),
        max_turns=50,
    )


def get_agent_info() -> dict:
    """Return runtime info about the agent (backend, tool count) for logging."""
    return {
        "backend": get_backend_info(),
        "mcp_tools": len(get_all_tools()),
        "allowed_tools": get_allowed_tool_names(),
    }


def _extract_text(msg: Any) -> str:
    """Extract human-readable text from an SDK message."""
    # SystemMessage
    subtype = getattr(msg, "subtype", None)
    if subtype == "init":
        data = getattr(msg, "data", {})
        model = data.get("model", "unknown")
        tools = data.get("tools", [])
        return f"[System] Agent initialized | Model: {model} | Tools: {len(tools)} loaded"

    if subtype and subtype.startswith("thinking_tokens"):
        return ""  # Skip token counting noise

    if subtype == "api_retry":
        data = getattr(msg, "data", {})
        attempt = data.get("attempt", "?")
        return f"[Retry] API retry attempt {attempt}..."

    # AssistantMessage
    content = getattr(msg, "content", None)
    if content:
        parts = []
        for block in content:
            block_type = getattr(block, "type", None) or getattr(block, "__class__", type(block)).__name__
            if block_type == "TextBlock" or block_type == "text":
                text = getattr(block, "text", "")
                if text:
                    parts.append(text)
            elif block_type == "ToolUseBlock" or block_type == "tool_use":
                name = getattr(block, "name", "unknown")
                parts.append(f"[Tool Call] {name}")
        return "\n".join(parts) if parts else ""

    # UserMessage (tool results)
    if hasattr(msg, "content") and isinstance(msg.content, list):
        for block in msg.content:
            if isinstance(block, dict) and block.get("type") == "tool_result":
                text = ""
                content_list = block.get("content", [])
                if isinstance(content_list, list):
                    for item in content_list:
                        if isinstance(item, dict) and item.get("type") == "text":
                            text = item.get("text", "")
                elif isinstance(content_list, str):
                    text = content_list
                if text:
                    return f"[Tool Result] {text[:200]}"

    # ResultMessage
    if hasattr(msg, "result"):
        return f"[Done] {getattr(msg, 'result', '')}"

    return str(msg)


async def run_agent(query: str, on_message=None) -> AsyncGenerator[dict, None]:
    """
    Run the agent with the given query and yield messages as dicts.

    Each yielded dict has:
        - type: "system" | "assistant" | "tool_result" | "result"
        - text: human-readable text
        - raw: string representation of the message

    If on_message callback is provided, it will be called for each message.
    """
    options = build_agent_options()

    async with ClaudeSDKClient(options=options) as client:
        await client.query(query)

        async for msg in client.receive_response():
            text = _sanitize_text(_extract_text(msg))
            subtype = getattr(msg, "subtype", None)

            # Determine message type.
            # NOTE: ResultMessage must be checked BEFORE subtype, because the
            # SDK's ResultMessage carries a `subtype` attribute (e.g. "result").
            # If subtype is checked first, the final result is misclassified as
            # "system" and task-completion detection in server.py never fires.
            if hasattr(msg, "result"):
                msg_type = "result"
            elif subtype:
                msg_type = "system"
            elif hasattr(msg, "content") and isinstance(msg.content, list):
                # Check if it's a tool result
                is_tool_result = any(
                    isinstance(b, dict) and b.get("type") == "tool_result"
                    for b in msg.content
                )
                msg_type = "tool_result" if is_tool_result else "assistant"
            else:
                msg_type = "assistant"

            if not text:
                continue

            message_data = {
                "type": msg_type,
                "text": text,
            }

            if on_message:
                try:
                    on_message(message_data)
                except Exception:
                    pass

            yield message_data
