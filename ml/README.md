# ml

Training code for the scoring model. **Synthetic data only.**

## Train

From the repo root, in the scoring environment (see `services/scoring/README.md`):

    python ml/train.py

This generates 5,000 synthetic rows with the four features, draws a default label from a
logistic function of the features plus noise, trains a scikit-learn
`GradientBoostingClassifier`, prints the AUC on a held-out 20%, and writes
`services/scoring/model/model.joblib`.

## Notes

- Runs in a few seconds; seeds are fixed, so the result is reproducible.
- Features, in order: avgMonthlyIncomePaise, incomeStability, surplusRatio, lowBalanceDays.
- Retrain and recommit the model whenever the pinned scikit-learn version changes,
  because pickled models only load reliably on the version that created them.
- Only load model files you trained yourself.