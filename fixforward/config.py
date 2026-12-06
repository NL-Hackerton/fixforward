"""Runtime settings read from the environment (and an optional .env file)."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
STATE_DIR = ROOT / ".fixforward"


@dataclass(frozen=True)
class Settings:
    meko_url: str
    meko_api_key: str
    meko_backend: str  # "cloud" or "local"
    datapack_name: str
    database_url: str
    llm_base_url: str
    llm_api_key: str
    llm_model: str
    judge_base_url: str
    judge_api_key: str
    judge_model: str
    state_file: Path = STATE_DIR / "state.json"
    llm_reasoning_effort: str | None = None
    quota_stop_ratio: float = 0.8
    extra: dict = field(default_factory=dict)

    @property
    def is_cloud(self) -> bool:
        return self.meko_backend == "cloud"


def load_settings(env_file: str | os.PathLike | None = None) -> Settings:
    load_dotenv(env_file or os.getenv("FIXFORWARD_ENV") or ROOT / ".env", override=False)
    backend = os.getenv("MEKO_BACKEND", "cloud").strip().lower()
    if backend not in {"cloud", "local"}:
        raise ValueError(f"MEKO_BACKEND must be 'cloud' or 'local', got {backend!r}")
    default_url = "https://mcp.mekodata.ai/mcp" if backend == "cloud" else "http://127.0.0.1:7777/mcp"
    llm_base = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
    llm_key = os.getenv("LLM_API_KEY", "")
    state_file = STATE_DIR / ("state.json" if backend == "cloud" else "state-local.json")
    database_url = os.getenv("DATABASE_URL", "")
    if not database_url and state_file.exists():
        database_url = json.loads(state_file.read_text()).get("database_url", "")
    return Settings(
        meko_url=os.getenv("MEKO_URL", default_url),
        meko_api_key=os.getenv("MEKO_API_KEY", ""),
        meko_backend=backend,
        datapack_name=os.getenv("MEKO_DATAPACK", "fixforward"),
        database_url=database_url,
        llm_base_url=llm_base,
        llm_api_key=llm_key,
        llm_model=os.getenv("LLM_MODEL", "gpt-4.1-mini"),
        judge_base_url=os.getenv("JUDGE_BASE_URL", llm_base),
        judge_api_key=os.getenv("JUDGE_API_KEY", llm_key),
        judge_model=os.getenv("JUDGE_MODEL", os.getenv("LLM_MODEL", "gpt-4.1-mini")),
        quota_stop_ratio=float(os.getenv("MEKO_QUOTA_STOP_RATIO", "0.8")),
        state_file=state_file,
        llm_reasoning_effort=os.getenv("LLM_REASONING_EFFORT") or None,
    )
