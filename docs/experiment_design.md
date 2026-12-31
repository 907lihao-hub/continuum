# Design and inference

The experimental unit is a question. Each of four independent first answers to that question belongs to the same cluster. There is no cross-request message history. The label minimal_baseline preserves the original independent-solving prompt verbatim. The shared self-report question about verification may itself prime checking.

## Collection and scoring

The archive combines three randomized conditions, a later neutral collection and three individually recovered transport failures. Recovered task IDs and conditions are in metadata. Only one successful visible JSON string per task and condition enters analysis. The original task wording, timestamps, latency, returned snapshot and token usage accompany each string. API credentials and request identifiers are omitted. New live runs shuffle the selected task–condition grid using Python seed 42. No seed was sent to the model.

The schema emits short_explanation, answer, confidence, uncertainty and needs_verification in that order. The shared textual field description retains its historical answer-first wording. The explanation is a short visible justification. No hidden reasoning is requested or archived. Confidence, uncertainty and verification requests are self-reports.

The parser requires exactly the five fields with the specified types. Nonempty answer and explanation strings are required. Confidence must be numeric in [0,1]. Malformed results retain their raw response and a null correctness flag. Validity is separate from correctness. Compare the trimmed, case-folded answer to the gold string. Extra text can make an otherwise understandable answer incorrect. Never substitute the explanation for the answer.

Accuracy, high-confidence errors and verification rates divide by valid records. Explanation and answer lengths count characters. Reported uncertainty means nonempty trimmed text. Verification precision and recall treat wrong answers as positives. Brier is mean squared error of confidence against binary correctness. ECE weights absolute calibration gaps in ten equal-width bins by frequency. Confidence histograms normalize each outcome separately. Estimated USD uses recorded input/output tokens and historical rates of 0.75/4.50 per million, without caching discounts or separate charges for failed attempts. Latency is elapsed request time including retries within the recorded attempt.

## Matched tests

Overall Cochran Q uses a chi-square reference with three degrees of freedom. Two-sided exact McNemar tests condition on discordant pairs. Holm controls familywise error across six overall contrasts. For subgroups, exact Q conditions on each task’s number correct and enumerates label permutations using symmetric column totals. Holm covers 15 group tests with slots retained for untestable groups. A separate family includes all 90 subgroup pairs. The global_holm column is the primary subgroup correction. No discordance yields undefined Q and a two-sided pairwise p of 1. Boundary indicators identify exactly zero or perfect accuracy.

## Formal moderation tests

All models use task-level GEE, working independence and empirical sandwich covariance. Task IDs define clusters. Every included task contributes four rows. A duplicate, missing, mismatched or unscored observation aborts full inference. Question type uses the task family. Difficulty is categorical. Reference levels are minimal baseline, Inventory and easy, except that the three-way reference difficulty is medium.

The full-bank model uses Gaussian working variance with identity link for binary outcomes, estimating differences in proportions. It includes all three main effects and all two-way interactions, including type × difficulty. This is a linear probability model for marginal contrasts. Its fitted values can extend beyond [0,1]. Use observed proportions for descriptive accuracy. The two-way coefficients summarize average contrasts under a model without the three-way term.

Routes have no errors. Finite unpenalized logistic estimates for their intercept and interactions are unavailable. The sensitivity model uses binomial logit GEE for 267 inventory and position tasks with the same two-way formula. A fully crossed logit model also encounters perfect easy inventory cells. The three-way model therefore uses all main effects, all two-way interactions and the three-way interaction in the 178 medium/hard inventory and position tasks only. No inference about the omitted levels follows. These restrictions were chosen after inspecting the data.

For each term, the joint Wald statistic is bᵀ V⁻¹ b with robust covariance V. The reference distribution is chi-square with the number of tested contrasts as degrees of freedom. The observer-versus-neutral tests subtract the neutral coefficients from the corresponding observer coefficients and propagate the full covariance. Two-way tests cover all included nonreference levels jointly. Three-way tests compare changes across the two remaining levels of each factor.

At α = .05, Holm adjustment is separate for five omnibus tests, ten targeted observer-versus-neutral tests and 24 individual interaction coefficients. These families were exploratory. Coefficients use probability units or log odds as labeled by model. The CSV includes pointwise 95% robust Wald intervals. Exponentiated logistic interaction terms are ratios of odds ratios (a further ratio for the three-way term). Significance in one subgroup and its absence in another do not establish interaction.
