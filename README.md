# Crop Recommendation System

Enter a soil test and the weather of the growing season, and get the three crops that fit the
field best, with a factor by factor comparison. When the field is unlike anything in the data,
the app says to ask an expert instead of naming a crop with false confidence.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py                                        # http://127.0.0.1:5000
```

The model trains itself from `Data/crop_recommendation.csv` at start, in about a second.

Optional: set `OPENWEATHER_API_KEY` to fill in temperature and humidity from today's weather in
an Indian town. That is one day's weather, so for a crop sown later type the season's average.

## Answers

| status | meaning |
| --- | --- |
| `clear` | the field is like those in the data, and one crop has at least 70% of the vote |
| `close` | the field is like those in the data, but no crop stands out |
| `unfamiliar` | no field in the data is like this one, so the ranking is a guess |

A random forest votes on the crop. It always votes for something, so a second check measures how
far the field is from its nearest neighbours in the data. Further than 99% of the known fields
are from theirs counts as unfamiliar.

## Accuracy

`python evaluate.py`, five-fold cross-validation on the 2,200 fields in the data:

| | |
| --- | --- |
| first crop is the right one | 99.5% |
| called `clear` | 96.3%, of which 99.9% right |
| called `unfamiliar` | 1.1% |
| random mixes of possible values called `unfamiliar` | 99.0% |

Read these with care. The data has 100 tidy examples for each of 22 crops, with little overlap
between crops, so real fields will be harder. It knows nothing about price, water supply, soil
type, pests or variety. Nitrogen, phosphorus and potassium must be on the same scale as in the
data file, which does not name its unit. Use the result as a starting point, next to local advice.

## API

```bash
curl -X POST localhost:5000/api/recommend -H 'Content-Type: application/json' \
  -d '{"N":90,"P":42,"K":43,"temperature":20.9,"humidity":82,"ph":6.5,"rainfall":203}'
```

Returns the `status` and three `crops`, each with its `score` and, per factor, the range where
that crop grew and whether the field is `ok`, `low` or `high`. Unusable values get a 422 that
names each one.

## Development

```bash
pip install -r requirements-dev.txt
ruff check . && pytest
```

`notebook/` holds the first comparison of decision tree, naive Bayes, SVM, logistic regression
and random forest.
