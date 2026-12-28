"""Which crops suit a field, and whether the data is good enough to say.

The model is trained from Data/crop_recommendation.csv when it is created (about a second),
so there is no saved model file to go stale when scikit-learn is upgraded.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.neighbors import NearestNeighbors

DATA = Path(__file__).parent / "Data" / "crop_recommendation.csv"

# name -> (label, unit, lowest and highest value that is physically possible)
FACTORS = {
    "N": ("Nitrogen", "", 0, 1000),
    "P": ("Phosphorus", "", 0, 1000),
    "K": ("Potassium", "", 0, 1000),
    "temperature": ("Temperature", "°C", -20, 60),
    "humidity": ("Humidity", "%", 0, 100),
    "ph": ("Soil pH", "", 0, 14),
    "rainfall": ("Rainfall", "mm", 0, 5000),
}

CROP_NAMES = {
    "blackgram": "black gram",
    "kidneybeans": "kidney beans",
    "mothbeans": "moth beans",
    "mungbean": "mung bean",
    "pigeonpeas": "pigeon peas",
}

CLEAR = 0.7  # share of the vote a crop needs to be called a clear match
NEIGHBOURS = 5


@dataclass(frozen=True)
class Verdict:
    # clear: one crop stands out, on a field like those in the data
    # close: the field is like those in the data, but no crop stands out
    # unfamiliar: no field in the data is like this one, so the ranking is a guess
    status: str
    crops: list[dict]  # best three, each with its score and how the field compares


class Recommender:
    def __init__(self, data: pd.DataFrame | None = None):
        data = pd.read_csv(DATA) if data is None else data
        fields = data[list(FACTORS)].to_numpy(float)
        self.model = RandomForestClassifier(300, min_samples_leaf=2, random_state=0)
        self.model.fit(fields, data["label"])

        # A forest always votes for something, even for a field unlike any it has seen.
        # So also measure how far a field is from its nearest neighbours in the data, and
        # call it unfamiliar when that is further than for 99% of the known fields.
        self.spread = fields.std(axis=0)
        self.neighbours = NearestNeighbors().fit(fields / self.spread)
        gaps = self.neighbours.kneighbors(fields / self.spread, NEIGHBOURS + 1)[0]
        self.familiar = np.percentile(gaps[:, 1:].mean(axis=1), 99)  # [:, 0] is itself

        groups = data.groupby("label")[list(FACTORS)]
        self.low, self.high = groups.min(), groups.max()
        self.scale = {f: (float(data[f].min()), float(data[f].max())) for f in FACTORS}

    def assess(self, fields: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Crop scores (one row per field) and whether each field is a familiar one."""
        gaps = self.neighbours.kneighbors(fields / self.spread, NEIGHBOURS)[0].mean(axis=1)
        return self.model.predict_proba(fields), gaps <= self.familiar

    def recommend(self, values: dict[str, float]) -> Verdict:
        field = np.array([[values[f] for f in FACTORS]], dtype=float)
        scores, familiar = self.assess(field)
        best = np.argsort(-scores[0], kind="stable")[:3]
        crops = [self._describe(self.model.classes_[i], scores[0][i], values) for i in best]
        if not familiar[0]:
            status = "unfamiliar"
        else:
            status = "clear" if scores[0][best[0]] >= CLEAR else "close"
        return Verdict(status, crops)

    def _describe(self, crop: str, score: float, values: dict[str, float]) -> dict:
        factors = []
        for factor, (label, unit, *_) in FACTORS.items():
            low, high = float(self.low.loc[crop, factor]), float(self.high.loc[crop, factor])
            value = values[factor]
            fit = "low" if value < low else "high" if value > high else "ok"
            factors.append(
                {
                    "factor": factor,
                    "label": label,
                    "unit": unit,
                    "value": value,
                    "low": round(low, 1),
                    "high": round(high, 1),
                    "fit": fit,
                }
            )
        return {
            "crop": CROP_NAMES.get(crop, crop),
            "score": round(float(score), 3),
            "factors": factors,
        }
