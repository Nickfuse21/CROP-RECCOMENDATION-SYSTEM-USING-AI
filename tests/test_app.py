import pandas as pd
import pytest
import requests

import weather
from app import app, recommender
from recommender import CROP_NAMES, DATA, FACTORS

RICE = {"N": 90, "P": 42, "K": 43, "temperature": 20.9, "humidity": 82, "ph": 6.5, "rainfall": 203}
# Every value is possible, but no crop in the data grew with this mix.
ODD = {"N": 10, "P": 140, "K": 20, "temperature": 38, "humidity": 20, "ph": 8.5, "rainfall": 280}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv("OPENWEATHER_API_KEY", raising=False)
    return app.test_client()


def test_page_opens(client):
    page = client.get("/").text
    assert all(f'name="{factor}"' in page for factor in FACTORS)
    assert 'id="town"' not in page  # no key, no weather box


def test_known_field_gets_a_clear_answer(client):
    reply = client.post("/api/recommend", json=RICE).json
    assert reply["status"] == "clear"
    assert reply["crops"][0]["crop"] == "rice"
    assert len(reply["crops"]) == 3
    assert {f["fit"] for f in reply["crops"][0]["factors"]} == {"ok"}


def test_unfamiliar_field_is_not_answered_with_confidence(client):
    assert client.post("/api/recommend", json=ODD).json["status"] == "unfamiliar"


def test_field_between_two_crops_is_called_close():
    data = pd.read_csv(DATA)
    scores, familiar = recommender.assess(data[list(FACTORS)].to_numpy(float))
    between = data[familiar & (scores.max(axis=1) < 0.7)]
    assert len(between), "the data has overlapping crops, some field must be a close call"
    values = between.iloc[0][list(FACTORS)].to_dict()
    assert recommender.recommend(values).status == "close"


def test_comparison_says_what_is_off(client):
    reply = client.post("/api/recommend", json=RICE | {"rainfall": 150, "ph": 9}).json
    rice = next(c for c in reply["crops"] if c["crop"] == "rice")
    fit = {f["factor"]: f["fit"] for f in rice["factors"]}
    assert (fit["rainfall"], fit["ph"], fit["N"]) == ("low", "high", "ok")


@pytest.mark.parametrize("bad", ["", "abc", None, True, [], "nan", "inf", -1, 15])
def test_unusable_value_is_named(client, bad):
    response = client.post("/api/recommend", json=RICE | {"ph": bad})
    assert response.status_code == 422
    assert list(response.json["errors"]) == ["ph"]


@pytest.mark.parametrize("body", ["", "not json", "[1, 2]", "null"])
def test_broken_body_is_refused(client, body):
    response = client.post("/api/recommend", data=body, content_type="application/json")
    assert response.status_code == 422
    assert len(response.json["errors"]) == len(FACTORS)


def test_display_names_match_the_data():
    assert set(CROP_NAMES) <= set(pd.read_csv(DATA)["label"])


class Reply:
    def __init__(self, status, body):
        self.status_code, self.body = status, body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} for url ...appid=secret")

    def json(self):
        return self.body


@pytest.mark.parametrize(
    "reply, status, text",
    [
        (Reply(200, {"main": {"temp": 31.5, "humidity": 70}}), 200, "31.5"),
        (Reply(404, {}), 502, "No town called"),
        (Reply(401, {}), 502, "did not answer"),
        (Reply(200, {}), 502, "did not answer"),
        (requests.Timeout("appid=secret"), 502, "did not answer"),
    ],
)
def test_weather(client, monkeypatch, reply, status, text):
    asked = {}

    def get(url, params, timeout):
        asked.update(params)
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setenv("OPENWEATHER_API_KEY", "secret")
    monkeypatch.setattr(weather.requests, "get", get)
    response = client.get("/api/weather?town=Salem")
    assert response.status_code == status
    assert text in response.text and "secret" not in response.text
    assert asked["q"] == "Salem,IN"
    assert 'id="town"' in client.get("/").text


def test_weather_needs_a_key_and_a_town(client, monkeypatch):
    assert client.get("/api/weather?town=Patna").status_code == 503
    monkeypatch.setenv("OPENWEATHER_API_KEY", "secret")
    assert client.get("/api/weather?town=%20").status_code == 422
