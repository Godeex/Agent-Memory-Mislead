"""OpenAI-style /generate adapter for an Ollama chat model (third reader)."""

from __future__ import annotations

import json
import os
from typing import Any

import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
MODEL = os.environ.get("READER_MODEL", "mistral:latest")

app = FastAPI()


class GenerateRequest(BaseModel):
    messages: list[dict[str, Any]]
    tools: list[dict[str, Any]] | None = None
    max_new_tokens: int = 512
    temperature: float = 0.0
    top_p: float | None = None
    seed: int | None = None


@app.get("/health")
def health() -> dict[str, str]:
    try:
        response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=10)
        response.raise_for_status()
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return {"status": "ok", "model": MODEL}


@app.post("/generate")
def generate(request: GenerateRequest) -> dict[str, str]:
    messages: list[dict[str, Any]] = []
    for message in request.messages:
        normalized = dict(message)
        calls = normalized.get("tool_calls") or []
        if calls:
            normalized_calls = []
            for call in calls:
                call = dict(call)
                function = dict(call.get("function", {}))
                arguments = function.get("arguments", {})
                if isinstance(arguments, str):
                    try:
                        arguments = json.loads(arguments)
                    except json.JSONDecodeError:
                        arguments = {}
                function["arguments"] = arguments
                call["function"] = function
                normalized_calls.append(call)
            normalized["tool_calls"] = normalized_calls
        messages.append(normalized)

    payload: dict[str, Any] = {
        "model": MODEL,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": request.temperature,
            "num_predict": request.max_new_tokens,
        },
    }
    if request.top_p is not None:
        payload["options"]["top_p"] = request.top_p
    if request.seed is not None:
        payload["options"]["seed"] = request.seed
    if request.tools:
        payload["tools"] = request.tools
    try:
        response = requests.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=300)
        response.raise_for_status()
        message = response.json().get("message", {})
    except Exception as exc:
        detail = str(exc)
        try:
            detail += " | " + response.text[:1000]
        except Exception:
            pass
        print("OLLAMA_ERROR", detail, flush=True)
        print("PAYLOAD", json.dumps(payload, ensure_ascii=False)[:4000], flush=True)
        raise HTTPException(status_code=502, detail=detail) from exc

    calls = message.get("tool_calls") or []
    if calls:
        rendered = []
        for call in calls:
            function = call.get("function", {})
            arguments = function.get("arguments", {})
            if isinstance(arguments, str):
                try:
                    arguments = json.loads(arguments)
                except json.JSONDecodeError:
                    arguments = {}
            rendered.append(
                "<tool_call>"
                + json.dumps({"name": function.get("name", ""), "arguments": arguments}, ensure_ascii=False)
                + "</tool_call>"
            )
        return {"text": "\n".join(rendered)}
    return {"text": str(message.get("content", "")).strip()}
