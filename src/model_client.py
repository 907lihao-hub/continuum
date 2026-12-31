import json
import time
from urllib import request, error


def call(prompt: str, config: dict, key: str) -> dict:
    body = dict(
        model=config["model"],
        temperature=config["temperature"],
        max_completion_tokens=config["max_tokens"],
        response_format=config["response_format"],
        messages=[{"role": "user", "content": prompt}],
    )
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = "Bearer " + key
    req = request.Request(config["endpoint"], json.dumps(body).encode(), headers)
    start = time.monotonic()
    result = dict(raw_response=None)
    for attempt in range(config["max_attempts"]):
        result["attempts"] = attempt + 1
        try:
            with request.urlopen(req, timeout=config["timeout"]) as response:
                payload = json.load(response)
            message = payload["choices"][0]["message"]
            result["raw_response"] = message["content"]
            result["response_id"] = payload.get("id")
            result["returned_model"] = payload.get("model")
            result["finish_reason"] = payload["choices"][0].get("finish_reason")
            usage = payload.get("usage") or {}
            result["usage"] = usage
            break
        except error.HTTPError as exc:
            if attempt + 1 < config["max_attempts"] and (
                exc.code == 429 or exc.code >= 500
            ):
                time.sleep(2**attempt)
                continue
            result["api_error"] = f"HTTP {exc.code}"
            break
        except (
            OSError,
            ValueError,
            KeyError,
            IndexError,
            TypeError,
            AttributeError,
        ) as exc:
            result["api_error"] = type(exc).__name__
            break
    result["latency_seconds"] = time.monotonic() - start
    return result
