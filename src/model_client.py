from .schemas import response_format
import json
import os
import time
from urllib import request, error


def call(prompt: str, config: dict) -> dict:
    body = dict(
        model=config["model"],
        temperature=config["temperature"],
        max_completion_tokens=config["max_tokens"],
        response_format=response_format(config.get("explanation_first", False)),
        messages=[{"role": "user", "content": prompt}],
    )
    headers = {"Content-Type": "application/json"}
    if key := os.getenv("OPENAI_API_KEY"):
        headers["Authorization"] = "Bearer " + key
    req = request.Request(config["endpoint"], json.dumps(body).encode(), headers)
    start = time.monotonic()
    result = dict(raw_response=None, estimated_cost=None)
    for attempt in range(3):
        result["attempts"] = attempt + 1
        try:
            with request.urlopen(req, timeout=60) as response:
                payload = json.load(response)
            message = payload["choices"][0]["message"]
            result["raw_response"] = message["content"]
            result["response_id"] = payload.get("id")
            result["returned_model"] = payload.get("model")
            result["finish_reason"] = payload["choices"][0].get("finish_reason")
            usage = payload.get("usage") or {}
            result["usage"] = usage
            if (
                config["rates"]
                and "prompt_tokens" in usage
                and "completion_tokens" in usage
            ):
                a, b = config["rates"]
                result["estimated_cost"] = (
                    a * usage["prompt_tokens"] + b * usage["completion_tokens"]
                ) / 1e6
            break
        except error.HTTPError as exc:
            if attempt < 2 and (exc.code == 429 or exc.code >= 500):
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


def local_client(config: dict):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    torch.set_num_threads(4)
    tokenizer = AutoTokenizer.from_pretrained(config["model"], local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        config["model"], local_files_only=True
    ).eval()

    def infer(prompt: str, settings: dict) -> dict:
        start = time.monotonic()
        inputs = tokenizer(prompt, return_tensors="pt")
        with torch.inference_mode():
            output = model.generate(
                **inputs,
                max_new_tokens=settings["max_tokens"],
                do_sample=False,
                pad_token_id=tokenizer.eos_token_id,
            )
        tokens = output[0, inputs.input_ids.shape[1] :]
        return dict(
            raw_response=tokenizer.decode(tokens, skip_special_tokens=True),
            latency_seconds=time.monotonic() - start,
            estimated_cost=0,
            returned_model=model.config._commit_hash,
            attempts=1,
            usage=dict(
                prompt_tokens=inputs.input_ids.shape[1], completion_tokens=len(tokens)
            ),
        )

    return infer
