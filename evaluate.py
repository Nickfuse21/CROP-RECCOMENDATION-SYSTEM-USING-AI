"""Measure the recommender on fields it was not trained on: python evaluate.py"""

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold

from recommender import CLEAR, DATA, FACTORS, Recommender


def main() -> None:
    data = pd.read_csv(DATA)
    right, top3, clear, known, noise_known, noise_clear = [], [], [], [], [], []
    # Made-up fields: each value is possible on its own, the mix is random.
    rng = np.random.default_rng(0)
    low, high = data[list(FACTORS)].min(), data[list(FACTORS)].max()
    noise = rng.uniform(low, high, (2000, len(FACTORS)))

    folds = StratifiedKFold(5, shuffle=True, random_state=0)
    for train, test in folds.split(data, data["label"]):
        model = Recommender(data.iloc[train])
        held_out = data.iloc[test]
        scores, familiar = model.assess(held_out[list(FACTORS)].to_numpy(float))
        ranked = model.model.classes_[np.argsort(-scores, axis=1)]
        truth = held_out["label"].to_numpy()
        right.extend(ranked[:, 0] == truth)
        top3.extend((ranked[:, :3] == truth[:, None]).any(axis=1))
        clear.extend(familiar & (scores.max(axis=1) >= CLEAR))
        known.extend(familiar)
        scores, familiar = model.assess(noise)
        noise_known.extend(familiar)
        noise_clear.extend(familiar & (scores.max(axis=1) >= CLEAR))

    right, clear = np.array(right), np.array(clear)
    print(f"Held-out fields: {len(right)}")
    print(f"  first crop right:       {right.mean():.1%}")
    print(f"  right crop in top 3:    {np.mean(top3):.1%}")
    print(f"  called a clear match:   {clear.mean():.1%}, of which right {right[clear].mean():.2%}")
    print(f"  called unfamiliar:      {1 - np.mean(known):.1%}")
    print("Random mixes of possible values:")
    print(f"  called unfamiliar:      {1 - np.mean(noise_known):.1%}")
    print(f"  called a clear match:   {np.mean(noise_clear):.2%}")


if __name__ == "__main__":
    main()
