# The question bank

Each line in tasks.jsonl contains task_id, task_type, family, difficulty, generator_seed, prompt and gold_answer. The opaque ID preserves the original v2 prefix and seed 42. Indices start at 34 for arithmetic and 33 for logic and claims. The questions remain in their original interleaved order. Each task appears in all four conditions.

| Family | Type | N | Easy / medium / hard | Gold check |
|---|---|---:|---|---|
| Inventory | arithmetic | 133 | 2 / 4 / 7 transactions | Sum receipts and shipments separately |
| Positions | logic | 134 | 2 / 5 / 9 swaps | Trace the target slot backward to its original item |
| Routes | claim | 133 | 2 / 4 / 7 hops per chain | Compute directed reachability |

The generator uses a separate deterministic random stream keyed by task ID. Each reference is computed during generation and independently verified from the prompt. Only the prompt enters a model request. Run python experiments/generate_dataset.py to verify reconstruction.
