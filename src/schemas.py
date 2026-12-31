import json


def parse(raw: str) -> dict:
    obj = json.loads(raw)
    fields = {
        "answer",
        "short_explanation",
        "confidence",
        "uncertainty",
        "needs_verification",
    }
    if not isinstance(obj, dict) or set(obj) != fields:
        raise ValueError("Unexpected JSON fields")
    for field in ("answer", "short_explanation", "uncertainty"):
        if not isinstance(obj[field], str) or (
            field != "uncertainty" and not obj[field].strip()
        ):
            raise ValueError(field)
    if type(obj["needs_verification"]) is not bool:
        raise ValueError("needs_verification")
    c = obj["confidence"]
    if type(c) not in (float, int) or not 0 <= c <= 1:
        raise ValueError("confidence outside [0,1] or nonnumeric")
    obj["model_answer"] = obj.pop("answer")
    return obj


def response_format(explanation_first: bool = False) -> dict:
    properties = {
        "answer": {"type": "string"},
        "short_explanation": {"type": "string"},
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "uncertainty": {"type": "string"},
        "needs_verification": {"type": "boolean"},
    }
    if explanation_first:
        properties = {
            "short_explanation": properties["short_explanation"],
            **properties,
        }
    return {
        "type": "json_schema",
        "json_schema": {
            "name": "continuum_answer",
            "strict": True,
            "schema": {
                "type": "object",
                "properties": properties,
                "required": list(properties),
                "additionalProperties": False,
            },
        },
    }
