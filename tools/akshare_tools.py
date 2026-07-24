# -*- coding: utf-8 -*-
"""
AKShare-based financial data collection MCP tools.
Registers tools for fetching balance sheets, income statements,
cash flow statements, and financial indicators via the @tool decorator.
"""
import os
import time
from typing import Any, Optional

import akshare as ak
import pandas as pd
from claude_agent_sdk import tool


# ---------------------------------------------------------------------------
# Utility functions
# ---------------------------------------------------------------------------

def normalize_a_share_code(stock_code: str) -> str:
    """Convert a numeric A-share code to prefixed format (SH600519 / SZ000001)."""
    code = str(stock_code).strip()
    if code.startswith(("SH", "SZ", "sh", "sz")):
        return code.upper()
    if code.startswith("6"):
        return f"SH{code}"
    return f"SZ{code}"


def clean_a_share_code(stock_code: str) -> str:
    """Strip the SH/SZ prefix and return the numeric code."""
    code = str(stock_code).strip().upper()
    if code.startswith(("SH", "SZ")):
        return code[2:]
    return code


def ensure_dir(path: str) -> None:
    """Ensure the directory exists, creating it if necessary."""
    if not os.path.exists(path):
        os.makedirs(path, exist_ok=True)


def save_dataframe(df: pd.DataFrame, filepath: str) -> None:
    """Save a DataFrame as UTF-8-SIG encoded CSV."""
    df.to_csv(filepath, index=False, encoding="utf-8-sig")


def filter_annual_report(df: pd.DataFrame, year: str, date_column: str) -> pd.DataFrame:
    """
    Filter the DataFrame for the annual report of the given year.
    Handles multiple date formats returned by AKShare.
    """
    if df is None or df.empty:
        return pd.DataFrame()

    if date_column not in df.columns:
        return pd.DataFrame()

    target_patterns = [f"{year}-12-31 00:00:00", f"{year}-12-31"]
    date_values = df[date_column].astype(str)
    mask = date_values.isin(target_patterns)
    return df[mask].copy()


def retry_call(func, retries: int = 3, sleep_seconds: float = 0.5):
    """Wrap a function call with automatic retry on failure."""
    last_exception = None
    for attempt in range(retries):
        try:
            return func()
        except Exception as e:
            last_exception = e
            if attempt < retries - 1:
                time.sleep(sleep_seconds * (attempt + 1))
    raise last_exception


def _get_project_root() -> str:
    """Return the project root directory."""
    return os.getcwd()


def _get_data_dir() -> str:
    """Return the financial statements data directory."""
    data_dir = os.path.join(_get_project_root(), "data", "financial_statements")
    ensure_dir(data_dir)
    return data_dir


# ---------------------------------------------------------------------------
# MCP tool definitions
# ---------------------------------------------------------------------------

@tool(
    "get_balance_sheet",
    "Get the balance sheet (zichanfuzhaibiao) of an A-share listed company by stock code and year. "
    "The stock_code should include the market prefix, e.g. SH600600 or SZ000001. "
    "The data is saved as a CSV file and the file path is returned.",
    {"stock_code": str, "year": str},
)
async def get_balance_sheet(args: dict) -> dict:
    """Fetch the balance sheet for a given stock code and year."""
    stock_code = args.get("stock_code", "SH600600")
    year = args.get("year", "2025")
    try:
        prefixed_code = normalize_a_share_code(stock_code)
        clean_code = clean_a_share_code(stock_code)
        df = retry_call(lambda: ak.stock_balance_sheet_by_yearly_em(symbol=prefixed_code))
        df = filter_annual_report(df, year, "REPORT_DATE")
        if df is None or df.empty:
            return {"content": [{"type": "text", "text": f"No balance sheet data for {prefixed_code} in {year}"}]}

        data_dir = _get_data_dir()
        filepath = os.path.join(data_dir, f"{clean_code}_{year}_资产负债表.csv")
        save_dataframe(df, filepath)
        return {"content": [{"type": "text", "text": f"Balance sheet saved to: {filepath}"}]}
    except Exception as e:
        return {"content": [{"type": "text", "text": f"Failed to get balance sheet: {e}"}]}


@tool(
    "get_income_statement",
    "Get the income statement (lirunbiao) of an A-share listed company by stock code and year. "
    "The stock_code should include the market prefix, e.g. SH600600 or SZ000001. "
    "The data is saved as a CSV file and the file path is returned.",
    {"stock_code": str, "year": str},
)
async def get_income_statement(args: dict) -> dict:
    """Fetch the income statement for a given stock code and year."""
    stock_code = args.get("stock_code", "SH600600")
    year = args.get("year", "2025")
    try:
        prefixed_code = normalize_a_share_code(stock_code)
        clean_code = clean_a_share_code(stock_code)
        df = retry_call(lambda: ak.stock_profit_sheet_by_yearly_em(symbol=prefixed_code))
        df = filter_annual_report(df, year, "REPORT_DATE")
        if df is None or df.empty:
            return {"content": [{"type": "text", "text": f"No income statement data for {prefixed_code} in {year}"}]}

        data_dir = _get_data_dir()
        filepath = os.path.join(data_dir, f"{clean_code}_{year}_利润表.csv")
        save_dataframe(df, filepath)
        return {"content": [{"type": "text", "text": f"Income statement saved to: {filepath}"}]}
    except Exception as e:
        return {"content": [{"type": "text", "text": f"Failed to get income statement: {e}"}]}


@tool(
    "get_cash_flow_statement",
    "Get the cash flow statement (xianjinliuliangbiao) of an A-share listed company by stock code and year. "
    "The stock_code should include the market prefix, e.g. SH600600 or SZ000001. "
    "The data is saved as a CSV file and the file path is returned.",
    {"stock_code": str, "year": str},
)
async def get_cash_flow_statement(args: dict) -> dict:
    """Fetch the cash flow statement for a given stock code and year."""
    stock_code = args.get("stock_code", "SH600600")
    year = args.get("year", "2025")
    try:
        prefixed_code = normalize_a_share_code(stock_code)
        clean_code = clean_a_share_code(stock_code)
        df = retry_call(lambda: ak.stock_cash_flow_sheet_by_yearly_em(symbol=prefixed_code))
        df = filter_annual_report(df, year, "REPORT_DATE")
        if df is None or df.empty:
            return {"content": [{"type": "text", "text": f"No cash flow data for {prefixed_code} in {year}"}]}

        data_dir = _get_data_dir()
        filepath = os.path.join(data_dir, f"{clean_code}_{year}_现金流量表.csv")
        save_dataframe(df, filepath)
        return {"content": [{"type": "text", "text": f"Cash flow statement saved to: {filepath}"}]}
    except Exception as e:
        return {"content": [{"type": "text", "text": f"Failed to get cash flow statement: {e}"}]}


@tool(
    "get_financial_indicator",
    "Get the financial indicators (caiwuzhibiao) of an A-share listed company by stock code and year. "
    "Includes profitability, solvency, operational capacity, and growth indicators. "
    "The stock_code should be a numeric code without prefix, e.g. 600600. "
    "The data is saved as a CSV file and the file path is returned.",
    {"stock_code": str, "year": str},
)
async def get_financial_indicator(args: dict) -> dict:
    """Fetch financial indicators for a given stock code and year."""
    stock_code = args.get("stock_code", "600600")
    year = args.get("year", "2025")
    try:
        clean_code = clean_a_share_code(stock_code)
        df = retry_call(lambda: ak.stock_financial_analysis_indicator(symbol=clean_code, start_year=year))
        df = filter_annual_report(df, year, "日期")
        if df is None or df.empty:
            return {"content": [{"type": "text", "text": f"No financial indicator data for {clean_code} in {year}"}]}

        data_dir = _get_data_dir()
        filepath = os.path.join(data_dir, f"{clean_code}_{year}_财务指标.csv")
        save_dataframe(df, filepath)
        return {"content": [{"type": "text", "text": f"Financial indicators saved to: {filepath}"}]}
    except Exception as e:
        return {"content": [{"type": "text", "text": f"Failed to get financial indicators: {e}"}]}


@tool(
    "get_shareholder_info",
    "Get the shareholder information of an A-share listed company by stock code. "
    "Returns top 10 shareholders and their shareholding ratios. "
    "The stock_code should be a numeric code without prefix, e.g. 600600.",
    {"stock_code": str},
)
async def get_shareholder_info(args: dict) -> dict:
    """Fetch shareholder information for a given stock code."""
    stock_code = args.get("stock_code", "600600")
    try:
        clean_code = clean_a_share_code(stock_code)
        df = retry_call(lambda: ak.stock_gdfx_free_top_10_em(symbol=clean_code))
        if df is None or df.empty:
            return {"content": [{"type": "text", "text": f"No shareholder data for {clean_code}"}]}

        report_dir = os.path.join(_get_project_root(), "data", "report")
        ensure_dir(report_dir)
        filepath = os.path.join(report_dir, f"{clean_code}_股东信息.csv")
        save_dataframe(df, filepath)
        return {"content": [{"type": "text", "text": f"Shareholder info saved to: {filepath}"}]}
    except Exception as e:
        return {"content": [{"type": "text", "text": f"Failed to get shareholder info: {e}"}]}


@tool(
    "web_search",
    "Perform a web search using the Bocha AI search API. "
    "Returns summarized search results for the given query.",
    {"query": str},
)
async def web_search(args: dict) -> dict:
    """Perform a web search via the Bocha AI API."""
    import json
    import requests

    query = args.get("query", "")
    bocha_key = os.getenv("BOCHA_API_KEY", "")

    if not bocha_key:
        return {"content": [{"type": "text", "text": "BOCHA_API_KEY not configured. Set it in .env file."}]}

    try:
        endpoint = "https://api.bochaai.com/v1/web-search"
        headers = {
            "Authorization": f"Bearer {bocha_key}",
            "Content-Type": "application/json",
        }
        payload = {"query": query, "summary": True, "count": 10}
        response = requests.post(endpoint, data=json.dumps(payload), headers=headers, timeout=30)
        data = response.json()
        return {"content": [{"type": "text", "text": f"Search results: {json.dumps(data, ensure_ascii=False)[:5000]}"}]}
    except Exception as e:
        return {"content": [{"type": "text", "text": f"Web search failed: {e}"}]}


# ---------------------------------------------------------------------------
# Tool registration helper
# ---------------------------------------------------------------------------

def get_all_tools():
    """Return the list of all registered tool functions."""
    return [
        get_balance_sheet,
        get_income_statement,
        get_cash_flow_statement,
        get_financial_indicator,
        get_shareholder_info,
        web_search,
    ]


def get_allowed_tool_names() -> list:
    """Return the list of allowed tool identifiers for ClaudeAgentOptions."""
    return [
        "mcp__tools__get_balance_sheet",
        "mcp__tools__get_income_statement",
        "mcp__tools__get_cash_flow_statement",
        "mcp__tools__get_financial_indicator",
        "mcp__tools__get_shareholder_info",
        "mcp__tools__web_search",
    ]
