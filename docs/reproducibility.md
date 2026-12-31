# Reproducibility

Start from the repository root using the environment in the README. No API credentials are needed for the offline commands.

```bash
python experiments/generate_dataset.py
python experiments/replay_results.py
python experiments/interaction_analysis.py
python -m unittest discover -v
```

The generator checks that deterministic reconstruction equals the committed task file without replacing it. Replay reads tasks, configuration, metadata and visible JSON strings. It checks SHA-256 hashes and each request prompt before rescoring. It regenerates task_results.jsonl, the statistical tables, Markdown summaries and figures in results/replay. Task-level equality is checked exactly. Floating-point CSV comparisons allow relative tolerance 1e-8 and absolute tolerance 1e-11. Rendering can vary with fonts and graphics libraries. The separate interaction command recomputes the GEE table only.

The reported metadata records the reconstruction environment. Collection-time Python and dependency versions were unavailable, so those historical versions have not been inferred. Request timestamps are UTC. A response timestamp marks the start of its request. Python seed 42 governs deterministic generation and shuffling. No API sampling seed was supplied. The collection schedule is described in experiment_design.md.

## Live runs

Set OPENAI_API_KEY in the shell through a secure mechanism. The example environment file is illustrative and is not read automatically. The UI also accepts a session-only password field. Never commit keys. Use the dashboard on a trusted local machine. This small command is billable.

```bash
python experiments/run_experiment.py --conditions minimal_baseline ai_observer --n-tasks 5 --output-dir results/live_run_small
python experiments/compare_runs.py results/reported_run results/live_run_small
```

Subsets take the first n tasks from the frozen bank, then shuffle requests. A live run saves raw records before scoring, per-task results, descriptive metrics and metadata. Authentication failures stop collection. HTTP 429 and server failures get up to two retries with backoff. The comparison command aligns valid records by task ID and condition and reports excluded rows. Use the full command in the README for complete inference. A complete live analysis goes into its own analysis directory. Partial runs do not get imputed scores or complete-sample inference.

The reported directory is protected from live and replay writes. Generated run directories are ignored by Git. To keep separate reproductions, copy the replay directory before rerunning.
