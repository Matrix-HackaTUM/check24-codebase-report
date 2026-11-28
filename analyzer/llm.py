import hashlib
import json
import os
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

import httpx
from dotenv import load_dotenv

URL = "https://llm.hackatum.check24.de/api/v1/proxy/openai/auto/v1/chat/completions"
CACHE_DIR = Path("cache/llm")
USAGE_LOG = CACHE_DIR / "usage.jsonl"
DEFAULT_MODEL = "gpt-6-luna"
TIMEOUT = 120
RETRIES = 3


class LLMError(RuntimeError):
    pass


@dataclass
class Usage:
    calls: int = 0
    cached: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost: float = 0.0
    models: set = field(default_factory=set)
    analysis: dict = field(default_factory=lambda: {
        "requests": 0, "prompt_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0, "cost_usd": 0.0,
    })

    def account(self, usage: dict) -> None:
        self.analysis["requests"] += 1
        self.analysis["prompt_tokens"] += usage.get("prompt_tokens", 0)
        self.analysis["completion_tokens"] += usage.get("completion_tokens", 0)
        self.analysis["reasoning_tokens"] += (usage.get("completion_tokens_details") or {}).get("reasoning_tokens", 0)
        self.analysis["cost_usd"] += float(usage.get("cost") or 0)

    def analysis_totals(self) -> dict:
        return {**self.analysis, "cost_usd": round(self.analysis["cost_usd"], 6)}

    def as_dict(self) -> dict:
        return {
            "calls": self.calls,
            "cached": self.cached,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "cost_reported": round(self.cost, 4),
            "models": sorted(self.models),
        }


class Client:
    def __init__(self, dry_run: bool = False):
        load_dotenv(Path(".env"))
        self.key = os.environ.get("LLM_API_KEY", "").strip()
        self.model = os.environ.get("LLM_MODEL", DEFAULT_MODEL).strip()
        self.dry_run = dry_run
        self.usage = Usage()
        self._lock = threading.Lock()
        if not self.key and not dry_run:
            raise LLMError("LLM_API_KEY is not set (put it in .env)")

    def complete(self, messages: list[dict], max_tokens: int = 2000) -> str | None:
        body = {"model": self.model, "messages": messages, "temperature": 0, "max_tokens": max_tokens}
        key = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
        path = CACHE_DIR / key[:2] / f"{key}.json"
        if path.is_file():
            entry = json.loads(path.read_text())
            with self._lock:
                self.usage.cached += 1
                self.usage.account(entry.get("usage") or {})
            return entry["content"]
        if self.dry_run:
            return None

        data = self._post(body)
        choice = data["choices"][0]
        content = choice["message"].get("content") or ""
        usage = data.get("usage") or {}
        with self._lock:
            self.usage.calls += 1
            self.usage.prompt_tokens += usage.get("prompt_tokens", 0)
            self.usage.completion_tokens += usage.get("completion_tokens", 0)
            self.usage.cost += float(usage.get("cost") or 0)
            self.usage.models.add(data.get("model", "?"))
        if choice.get("finish_reason") != "stop" or not content.strip():
            raise LLMError(f"incomplete response (finish_reason={choice.get('finish_reason')}), not cached")

        with self._lock:
            self.usage.account(usage)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"request": body, "content": content, "model": data.get("model"), "usage": usage}))
        with self._lock, USAGE_LOG.open("a") as log:
            log.write(json.dumps({"ts": int(time.time()), "key": key, "model": data.get("model"), "usage": usage}) + "\n")
        return content

    def _post(self, body: dict) -> dict:
        headers = {"Authorization": f"Bearer {self.key}"}
        for attempt in range(RETRIES):
            try:
                r = httpx.post(URL, headers=headers, json=body, timeout=TIMEOUT)
            except httpx.HTTPError as e:
                if attempt == RETRIES - 1:
                    raise LLMError(f"gateway unreachable: {e}") from e
                time.sleep(2 ** attempt)
                continue
            if r.status_code in (401, 403):
                raise LLMError(f"gateway rejected the API key ({r.status_code}): {r.text[:200]}")
            if r.status_code in (429, 500, 502, 503, 504) and attempt < RETRIES - 1:
                time.sleep(2 ** attempt * 2)
                continue
            if r.status_code >= 400:
                raise LLMError(f"gateway error {r.status_code}: {r.text[:200]}")
            return r.json()
        raise LLMError("gateway retries exhausted")


USAGE_STAGES = ("judge", "describe", "drift", "summary")


def save_usage(out: Path, stage: str, client: Client) -> dict:
    path = out / "usage.json"
    data = json.loads(path.read_text()) if path.is_file() else {}
    data["model"] = client.model
    data[stage] = client.usage.analysis_totals()
    stages = [data[s] for s in USAGE_STAGES if s in data]
    data["total"] = {k: round(sum(s[k] for s in stages), 6) if k == "cost_usd" else sum(s[k] for s in stages)
                     for k in stages[0]}
    path.write_text(json.dumps(data, sort_keys=True, indent=2) + "\n")
    return data["total"]
