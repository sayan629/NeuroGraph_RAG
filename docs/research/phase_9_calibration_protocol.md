# Phase 9 Calibration Protocol

Threshold selection uses validation data only; split validation into method-selection and calibration
partitions or use nested folds, keeping related article/entity/question families together. Lock
threshold and configuration versions before the held-out test. Never alter Phase 7 production
defaults as a result of the experiment.

Measure support/contradiction classification, false support, false rejection, abstention precision,
recall, F1, answerable coverage, and risk versus coverage. Report uncertainty intervals and
dataset-transfer results separately. The Phase 6 `score` is not assumed probabilistic; its existing
`score_is_calibrated` field is authoritative. Only calculate Brier/ECE where scores have a meaningful
probability interpretation and complete labels; otherwise mark calibration unavailable. Compare the
default configuration and a separately versioned validation-calibrated configuration on the same
held-out examples.

No adjudicated calibration set or validated probability output is present. No threshold was tuned and
no probability-calibration claim is made in Phase 9.
