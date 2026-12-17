"""Train the TrustLend default-risk model on synthetic data.

Run from the repo root:  python ml/train.py
"""
import time
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

SEED = 42
ROWS = 5_000
# Order matters: the service reads this list from the saved file.
FEATURES = ["avgMonthlyIncomePaise", "incomeStability", "surplusRatio", "lowBalanceDays"]
OUTPUT = Path(__file__).resolve().parents[1] / "services" / "scoring" / "model" / "model.joblib"


def make_dataset(rng: np.random.Generator):
    # Median income about Rs 25,000 a month (2,500,000 paise), clipped to Rs 5,000-200,000.
    income = rng.lognormal(mean=np.log(2_500_000), sigma=0.5, size=ROWS)
    income = np.clip(income, 500_000, 20_000_000).round().astype(int)
    stability = rng.beta(5, 2, size=ROWS)
    surplus = np.clip(rng.normal(0.2, 0.25, size=ROWS), -1.0, 1.0)
    low_days = np.clip(rng.poisson(5, size=ROWS), 0, 90)

    # Default probability is a logistic function of the features plus random noise.
    income_z = (np.log(income) - np.log(2_500_000)) / 0.5
    logit = (
        -1.0
        - 0.5 * income_z
        - 2.5 * (stability - 0.7)
        - 3.0 * (surplus - 0.2)
        + 0.08 * (low_days - 5)
        + rng.normal(0, 0.5, size=ROWS)
    )
    default = rng.random(ROWS) < 1 / (1 + np.exp(-logit))

    X = np.column_stack([income, stability, surplus, low_days]).astype(float)
    return X, default.astype(int)


def main():
    started = time.time()
    rng = np.random.default_rng(SEED)
    X, y = make_dataset(rng)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=SEED, stratify=y
    )

    model = GradientBoostingClassifier(n_estimators=150, max_depth=3, random_state=SEED)
    model.fit(X_train, y_train)

    auc = roc_auc_score(y_test, model.predict_proba(X_test)[:, 1])
    print(f"Default rate: {y.mean():.1%}")
    print(f"Held-out AUC (20%): {auc:.3f}")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "features": FEATURES}, OUTPUT)
    print(f"Saved {OUTPUT} in {time.time() - started:.1f}s")


if __name__ == "__main__":
    main()