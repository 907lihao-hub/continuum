# Results

reported_run is the frozen four-condition archive. raw_responses.jsonl contains the exact visible output strings and request metadata for the 1,600 selected answers. task_results.jsonl contains their parsed self-reports and scores. Join by task_id and condition. metadata.json identifies inputs, versions and recovery provenance.

The aggregate, confidence, statistical, subgroup and interaction CSV files contain the reported estimates. Empty cells mean unavailable or inapplicable. For the grouped tests, global_holm adjusts across groups. For interaction_tests.csv, filter kind to omnibus, observer_vs_neutral or coefficient. See the [model definitions](../docs/experiment_design.md).

Figures are regenerated from rows. replay is a disposable offline reproduction. Live folders are separate and ignored by Git.
