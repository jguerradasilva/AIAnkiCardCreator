"""Small dependency-free client for the Gemini Interactions REST API."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


API_URL = "https://generativelanguage.googleapis.com/v1beta/interactions"


class GeminiError(Exception):
    """An error returned while contacting Gemini."""


@dataclass
class GeminiReply:
    text: str
    interaction_id: str
    model: str


def create_interaction(
    *, api_key: str, model: str, prompt: str, previous_interaction_id: str | None
) -> GeminiReply:
    """Send one chat turn and return the generated text and conversation id."""
    # A 503 means temporary capacity pressure on Google's side. Retrying with
    # exponential backoff makes a short outage invisible to the user, without
    # retrying invalid keys, invalid requests, or exhausted quotas.
    models = [model]
    fallback_model = "gemini-3.5-flash-lite"
    if model != fallback_model:
        models.append(fallback_model)
    last_503_detail = ""

    for selected_model in models:
        body: dict[str, object] = {"model": selected_model, "input": prompt}
        if previous_interaction_id:
            body["previous_interaction_id"] = previous_interaction_id
        request = Request(
            API_URL,
            data=json.dumps(body).encode("utf-8"),
            headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
            method="POST",
        )
        for attempt in range(3):
            try:
                with urlopen(request, timeout=90) as response:
                    payload = json.loads(response.read().decode("utf-8"))
                break
            except HTTPError as exc:
                detail = exc.read().decode("utf-8", errors="replace")
                if exc.code == 503:
                    last_503_detail = detail
                    if attempt < 2:
                        time.sleep(2**attempt)
                        continue
                    # Try the lightweight fallback when the preferred model is full.
                    break
                raise GeminiError(f"Gemini respondeu HTTP {exc.code}: {detail}") from exc
            except URLError as exc:
                raise GeminiError(f"Não foi possível conectar ao Gemini: {exc.reason}") from exc
        else:  # pragma: no cover - the loop either breaks or raises
            continue
        if "payload" in locals():
            break
    else:
        raise GeminiError(
            "Os modelos Gemini estão temporariamente indisponíveis. "
            f"Última resposta: {last_503_detail}"
        )

    if payload.get("status") == "failed":
        raise GeminiError(str(payload.get("error") or "A solicitação falhou."))

    text_parts: list[str] = []
    for step in payload.get("steps", []):
        if step.get("type") != "model_output":
            continue
        for content in step.get("content", []):
            if content.get("type") == "text":
                text_parts.append(content.get("text", ""))
    text = "".join(text_parts).strip()
    if not text:
        raise GeminiError("O Gemini não retornou texto para esta solicitação.")
    return GeminiReply(
        text=text,
        interaction_id=payload.get("id", ""),
        model=selected_model,
    )
