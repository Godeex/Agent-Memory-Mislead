"""Minimal local Qwen generation server for ToolSandbox custom roles."""

from __future__ import annotations

import os
import traceback
from typing import Any

import torch
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL_PATH = os.environ.get("READER_MODEL_PATH") or os.environ.get("QWEN_MODEL_PATH")
if not MODEL_PATH:
    raise RuntimeError("Set READER_MODEL_PATH to the local Hugging Face model directory")
MAX_NEW_TOKENS = int(os.environ.get("QWEN_MAX_NEW_TOKENS", "512"))
DTYPE_NAME = os.environ.get("READER_DTYPE", "float16").lower()
DTYPE = {"float16": torch.float16, "bfloat16": torch.bfloat16, "float32": torch.float32}[DTYPE_NAME]
PATCH_MULTI_TOOL = os.environ.get("READER_PATCH_MULTI_TOOL", "0") == "1"


def _patch_multi_tool_template(template: str) -> str:
    """Let Llama's chat template render >1 tool call per assistant turn.

    ToolSandbox can emit multi-call turns; the stock Llama 3.1 template raises
    on them. This is a harness compatibility shim, not a change to task data.
    """
    start_marker = "        {%- if not message.tool_calls|length == 1 %}"
    end_marker = "        {%- if builtin_tools is defined %}"
    if start_marker not in template or end_marker not in template:
        return template
    start = template.index(start_marker)
    end = template.index(end_marker, start)
    replacement = """        {{- '<|start_header_id|>assistant<|end_header_id|>\\n\\n' -}}
        {%- for tool_call_item in message.tool_calls %}
            {%- set tool_call = tool_call_item.function %}
            {%- if builtin_tools is defined and tool_call.name in builtin_tools %}
                {{- "<|python_tag|>" + tool_call.name + ".call(" }}
                {%- for arg_name, arg_val in tool_call.arguments | items %}
                    {{- arg_name + '="' + arg_val + '"' }}
                    {%- if not loop.last %}{{- ", " }}{%- endif %}
                {%- endfor %}
                {{- ")" }}
            {%- else %}
                {{- '{"name": "' + tool_call.name + '", ' }}
                {{- '"parameters": ' }}
                {{- tool_call.arguments | tojson }}
                {{- "}" }}
            {%- endif %}
            {%- if not loop.last %}{{- "\\n" }}{%- endif %}
        {%- endfor %}
"""
    return template[:start] + replacement + template[end:]


app = FastAPI()
tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
if PATCH_MULTI_TOOL:
    tokenizer.chat_template = _patch_multi_tool_template(tokenizer.chat_template)
model = AutoModelForCausalLM.from_pretrained(
    MODEL_PATH, torch_dtype=DTYPE, device_map="cuda"
)
model.train(False)


class GenerateRequest(BaseModel):
    messages: list[dict[str, Any]]
    tools: list[dict[str, Any]] | None = None
    max_new_tokens: int = MAX_NEW_TOKENS
    temperature: float = 0.0
    top_p: float | None = None
    seed: int | None = None


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/generate")
def generate(request: GenerateRequest) -> dict[str, str]:
    try:
        kwargs: dict[str, Any] = {
            "tokenize": False,
            "add_generation_prompt": True,
        }
        if request.tools:
            kwargs["tools"] = request.tools
        prompt = tokenizer.apply_chat_template(request.messages, **kwargs)
        inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
        if request.seed is not None:
            torch.manual_seed(int(request.seed))
        if float(request.temperature) > 0.0:
            generation_kwargs: dict[str, Any] = {
                "do_sample": True,
                "temperature": float(request.temperature),
                "top_p": float(request.top_p) if request.top_p is not None else 0.95,
            }
        else:
            generation_kwargs = {
                "do_sample": False,
                "temperature": None,
                "top_p": None,
            }
        with torch.no_grad():
            output = model.generate(
                **inputs,
                max_new_tokens=min(int(request.max_new_tokens), MAX_NEW_TOKENS),
                **generation_kwargs,
            )
        generated = output[0][inputs["input_ids"].shape[1] :]
        return {"text": tokenizer.decode(generated, skip_special_tokens=True).strip()}
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"{type(exc).__name__}: {exc}",
        ) from exc
