# -*- coding: utf-8 -*-
"""
akshare financial data collection utility functions.
Used to collect balance sheet, income statement, cash flow statement and
financial indicators of China A-share and Hong Kong listed companies.
"""

import os
import time
from typing import Callable, Optional

import akshare as ak
import pandas as pd


def normalize_a_share_code(stock_code: str) -> str:
    """
    Convert a plain numeric A-share code to the prefixed format (SH600519 / SZ000001).
    """
    code = str(stock_code).strip()
    if code.startswith(("SH", "SZ", "sh", "sz")):
        return code.upper()
    # Codes starting with 6 belong to Shanghai market, others to Shenzhen market
    if code.startswith("6"):
        return f"SH{code}"
    return f"SZ{code}"


def clean_a_share_code(stock_code: str) -> str:
    """
    Strip the SH/SZ prefix and return the plain numeric code.
    """
    code = str(stock_code).strip().upper()
    if code.startswith(("SH", "SZ")):
        return code[2:]
    return code


def ensure_dir(path: str) -> None:
    """Ensure that the directory exists."""
    if not os.path.exists(path):
        os.makedirs(path, exist_ok=True)


def save_dataframe(df: pd.DataFrame, filepath: str) -> None:
    """Save a DataFrame as a UTF-8-SIG encoded CSV file."""
    df.to_csv(filepath, index=False, encoding="utf-8-sig")


def filter_annual_report(df: pd.DataFrame, year: str, date_column: str) -> pd.DataFrame:
    """
    Filter the DataFrame to keep only the annual report rows for the given year.
    Compatible with the various date formats returned by different akshare endpoints.
    """
    if df is None or df.empty:
        return pd.DataFrame()

    if date_column not in df.columns:
        print(f"[警告] 数据中不存在日期列 '{date_column}'，可用列: {list(df.columns)}")
        return pd.DataFrame()

    target_patterns = [
        f"{year}-12-31 00:00:00",
        f"{year}-12-31",
    ]

    # Convert the date column to strings for comparison
    date_values = df[date_column].astype(str)
    mask = date_values.isin(target_patterns)
    return df[mask].copy()


def retry_call(func: Callable, retries: int = 3, sleep_seconds: float = 0.5):
    """
    Wrap a function call with automatic retry on failure.
    """
    last_exception = None
    for attempt in range(retries):
        try:
            return func()
        except Exception as e:
            last_exception = e
            print(f"[重试 {attempt + 1}/{retries}] 调用失败: {e}")
            if attempt < retries - 1:
                time.sleep(sleep_seconds * (attempt + 1))
    raise last_exception


def get_balance_sheet(stock_code: str, year: str, retries: int = 3) -> Optional[pd.DataFrame]:
    """
    Fetch the A-share balance sheet.
    :param stock_code: A-share code with SH/SZ prefix
    :param year: Year, e.g. 2024
    :return: DataFrame or None
    """
    try:
        df = retry_call(
            lambda: ak.stock_balance_sheet_by_yearly_em(symbol=stock_code),
            retries=retries,
        )
        return filter_annual_report(df, year, date_column="REPORT_DATE")
    except Exception as e:
        print(f"[错误] 获取资产负债表失败 ({stock_code}, {year}): {e}")
        return None


def get_income_statement(stock_code: str, year: str, retries: int = 3) -> Optional[pd.DataFrame]:
    """
    Fetch the A-share income statement.
    """
    try:
        df = retry_call(
            lambda: ak.stock_profit_sheet_by_yearly_em(symbol=stock_code),
            retries=retries,
        )
        return filter_annual_report(df, year, date_column="REPORT_DATE")
    except Exception as e:
        print(f"[错误] 获取利润表失败 ({stock_code}, {year}): {e}")
        return None


def get_cash_flow_statement(stock_code: str, year: str, retries: int = 3) -> Optional[pd.DataFrame]:
    """
    Fetch the A-share cash flow statement.
    """
    try:
        df = retry_call(
            lambda: ak.stock_cash_flow_sheet_by_yearly_em(symbol=stock_code),
            retries=retries,
        )
        return filter_annual_report(df, year, date_column="REPORT_DATE")
    except Exception as e:
        print(f"[错误] 获取现金流量表失败 ({stock_code}, {year}): {e}")
        return None


def get_financial_indicator(stock_code: str, year: str, retries: int = 3) -> Optional[pd.DataFrame]:
    """
    Fetch the A-share financial indicators.
    :param stock_code: Plain numeric A-share code
    :param year: Year
    """
    clean_code = clean_a_share_code(stock_code)
    try:
        df = retry_call(
            lambda: ak.stock_financial_analysis_indicator(symbol=clean_code, start_year=year),
            retries=retries,
        )
        return filter_annual_report(df, year, date_column="日期")
    except Exception as e:
        print(f"[错误] 获取财务指标失败 ({clean_code}, {year}): {e}")
        return None


def save_statement_if_valid(
    df: Optional[pd.DataFrame],
    output_dir: str,
    clean_code: str,
    year: str,
    statement_name: str,
    results: dict,
) -> None:
    """
    Save the DataFrame if it is valid, otherwise record an error.
    """
    if df is not None and not df.empty:
        path = os.path.join(output_dir, f"{clean_code}_{year}_{statement_name}.csv")
        save_dataframe(df, path)
        results["files"].append(path)
        print(f"  ✅ {statement_name}已保存: {path}")
    else:
        msg = f"{clean_code} {year} {statement_name}无数据"
        results["errors"].append(msg)
        print(f"  ⚠️ {msg}")


def collect_company_financial_data(
    stock_code: str,
    stock_name: str,
    market: str,
    years: list[str],
    output_dir: str,
    sleep_seconds: float = 0.5,
    retries: int = 3,
) -> dict:
    """
    Collect all financial data for a single company.
    :return: {"success": bool, "files": list, "errors": list}
    """
    ensure_dir(output_dir)
    results = {"success": True, "files": [], "errors": []}
    clean_code = clean_a_share_code(stock_code)

    for year in years:
        print(f"\n[开始] 采集 {stock_name}({clean_code}) {year} 年度财务数据...")

        if market == "A股":
            prefixed_code = normalize_a_share_code(stock_code)

            # Balance sheet
            df_zcfz = get_balance_sheet(prefixed_code, year, retries=retries)
            save_statement_if_valid(df_zcfz, output_dir, clean_code, year, "资产负债表", results)
            time.sleep(sleep_seconds)

            # Income statement
            df_lrb = get_income_statement(prefixed_code, year, retries=retries)
            save_statement_if_valid(df_lrb, output_dir, clean_code, year, "利润表", results)
            time.sleep(sleep_seconds)

            # Cash flow statement
            df_xjll = get_cash_flow_statement(prefixed_code, year, retries=retries)
            save_statement_if_valid(df_xjll, output_dir, clean_code, year, "现金流量表", results)
            time.sleep(sleep_seconds)

            # Financial indicators
            df_zb = get_financial_indicator(clean_code, year, retries=retries)
            save_statement_if_valid(df_zb, output_dir, clean_code, year, "财务指标", results)
            time.sleep(sleep_seconds)

        elif market == "港股":
            msg = f"港股数据采集暂未实现: {stock_name}({clean_code})"
            results["errors"].append(msg)
            print(f"  ⚠️ {msg}")
        else:
            msg = f"不支持的市场类型: {market}"
            results["errors"].append(msg)
            print(f"  ❌ {msg}")

    if results["errors"]:
        results["success"] = False

    return results


def read_csv_as_text(filepath: str, max_rows: Optional[int] = None) -> str:
    """
    Read a CSV file and format it as LLM-friendly text.
    """
    try:
        df = pd.read_csv(filepath, encoding="utf-8-sig")
        if max_rows:
            df = df.head(max_rows)
        return df.to_string(index=False)
    except Exception as e:
        return f"[读取失败] {filepath}: {e}"
