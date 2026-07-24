#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Financial Research Report Assistant - CLI Entry Point

Uses the shared agent module. For the web server, run server.py instead.
"""
import sys
import anyio

from agent import run_agent, get_agent_info


async def main():
    """Main async entry point."""

    # Parse user input
    if len(sys.argv) > 1:
        user_query = " ".join(sys.argv[1:])
    else:
        user_query = "生成青岛啤酒SH600600的2025年金融研报，分析年份为2023、2024、2025"

    # Runtime info (backend resolved by config.py / Decision 7)
    info = get_agent_info()
    backend = info["backend"]
    backend_name = backend.get("backend", "unknown")
    base_url = backend.get("applied", {}).get("ANTHROPIC_BASE_URL", "(inherited)")
    model = backend.get("applied", {}).get("ANTHROPIC_MODEL", "(inherited)")

    print("=" * 60)
    print("Financial Research Report Assistant")
    print("=" * 60)
    print(f"Query: {user_query}")
    print(f"Backend: {backend_name}")
    print(f"Base URL: {base_url}")
    print(f"Model: {model}")
    print(f"MCP tools: {info['mcp_tools']}")
    print("=" * 60)

    # Run the agent and stream messages
    async for msg in run_agent(user_query):
        print(msg["text"])


if __name__ == "__main__":
    anyio.run(main)
