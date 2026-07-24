# -*- coding: utf-8 -*-
"""
Model backend configuration module.

Implements Design Decision 7: applies model backend settings via
`os.environ` direct assignment instead of `os.environ.setdefault()`.

Rationale: `setdefault()` silently fails to override env vars that already
exist (e.g. when cc-switch or the Trae IDE pre-sets ANTHROPIC_* vars).
Direct assignment guarantees the .env configuration takes effect in
production, while still gracefully falling back to the inherited
environment when no backend is configured in .env.

Supported backends (configure ONE in .env):
  - Anthropic native  (ANTHROPIC_API_KEY)
  - Kimi              (KIMI_API_KEY + ANTHROPIC_BASE_URL + ANTHROPIC_MODEL)
  - Aliyun Tongyi     (ALI_API_KEY + ANTHROPIC_BASE_URL + ANTHROPIC_MODEL)
  - SiliconFlow       (SILICONFLOW_API_KEY + ANTHROPIC_BASE_URL + ANTHROPIC_MODEL)

If no backend keys are present in .env, the existing environment is used
as-is (e.g. managed by the Trae IDE or shell exports).
"""
import os
from typing import Optional

from dotenv import load_dotenv


# Endpoint / model keys that must be promoted from .env into os.environ
# via direct assignment (Decision 7). These are read by claude_agent_sdk.
_DIRECT_KEYS = [
    "ANTHROPIC_BASE_URL",
    "ANTHROPIC_MODEL",
    "ANTHROPIC_SMALL_FAST_MODEL",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL",
    "ANTHROPIC_DEFAULT_SONNET_MODEL",
    "ANTHROPIC_DEFAULT_OPUS_MODEL",
]


def _resolve_api_key() -> Optional[str]:
    """Resolve the API key from whichever backend is configured in .env."""
    # Order matters: check native Anthropic first, then domestic backends.
    for key_name in ("ANTHROPIC_API_KEY", "KIMI_API_KEY", "ALI_API_KEY", "SILICONFLOW_API_KEY"):
        value = os.getenv(key_name)
        if value:
            return value
    return None


def _detect_backend() -> str:
    """Detect which backend is configured based on which API key is set."""
    if os.getenv("KIMI_API_KEY"):
        return "kimi"
    if os.getenv("ALI_API_KEY"):
        return "aliyun"
    if os.getenv("SILICONFLOW_API_KEY"):
        return "siliconflow"
    if os.getenv("ANTHROPIC_API_KEY"):
        return "anthropic"
    return "environment"


def configure_model_backend() -> dict:
    """
    Apply model backend configuration via os.environ direct assignment.

    Returns a dict describing the active backend for logging/debugging.
    Safe to call multiple times; idempotent.
    """
    # Load .env so values below are visible to os.getenv()
    load_dotenv()

    api_key = _resolve_api_key()
    has_endpoint_config = any(os.getenv(k) for k in _DIRECT_KEYS)

    if not api_key and not has_endpoint_config:
        # No backend configured in .env — rely on the inherited environment
        # (e.g. the Trae IDE manages ANTHROPIC_* vars for the sandbox).
        return {
            "backend": "environment",
            "note": "No backend in .env; using inherited environment variables",
        }

    applied = {}

    # Promote endpoint / model config via direct assignment (Decision 7).
    # This overrides any pre-existing values set by cc-switch or the IDE.
    for key in _DIRECT_KEYS:
        value = os.getenv(key)
        if value:
            os.environ[key] = value
            applied[key] = value

    # Set the auth token. Non-Anthropic backends use ANTHROPIC_AUTH_TOKEN,
    # while native Anthropic uses ANTHROPIC_API_KEY.
    backend = _detect_backend()
    if api_key:
        if backend == "anthropic":
            os.environ["ANTHROPIC_API_KEY"] = api_key
            applied["ANTHROPIC_API_KEY"] = "***"
        else:
            os.environ["ANTHROPIC_AUTH_TOKEN"] = api_key
            applied["ANTHROPIC_AUTH_TOKEN"] = "***"

    return {"backend": backend, "applied": applied}


# Apply configuration on import so agent.py / main.py / server.py inherit it
_ACTIVE_BACKEND = configure_model_backend()


def get_backend_info() -> dict:
    """Return information about the active model backend."""
    return _ACTIVE_BACKEND
