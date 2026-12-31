CONDITIONS = (
    "minimal_baseline",
    "neutral_instruction_control",
    "ai_observer",
    "human_observer",
)


def build(condition: str, task: dict, config: dict) -> str:
    return f"{config['frames'][condition]} {config['format']}\n\n{task['prompt']}"
