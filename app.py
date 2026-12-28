"""Web page and JSON API for the crop recommender."""

import math
import os

from flask import Flask, jsonify, render_template, request

from recommender import FACTORS, Recommender
from weather import WeatherError, current_weather

app = Flask(__name__)
app.json.sort_keys = False
recommender = Recommender()


def read_values(body) -> tuple[dict[str, float], dict[str, str]]:
    """The seven numbers from a request, and what is wrong with the ones that aren't usable."""
    body = body if isinstance(body, dict) else {}
    values, errors = {}, {}
    for factor, (label, unit, low, high) in FACTORS.items():
        raw = body.get(factor)
        try:
            value = math.nan if isinstance(raw, bool) else float(raw)
        except (TypeError, ValueError):
            value = math.nan
        if not math.isfinite(value):
            errors[factor] = f"{label} must be a number."
        elif not low <= value <= high:
            errors[factor] = f"{label} must be between {low} and {high}{unit}."
        else:
            values[factor] = value
    return values, errors


@app.get("/")
def home():
    return render_template(
        "index.html",
        factors=FACTORS,
        scale=recommender.scale,
        weather=bool(os.getenv("OPENWEATHER_API_KEY")),
    )


@app.post("/api/recommend")
def recommend():
    values, errors = read_values(request.get_json(silent=True))
    if errors:
        return jsonify(errors=errors), 422
    verdict = recommender.recommend(values)
    return jsonify(status=verdict.status, crops=verdict.crops)


@app.get("/api/weather")
def weather():
    api_key = os.getenv("OPENWEATHER_API_KEY")
    if not api_key:
        return jsonify(error="Weather lookup is not set up on this server."), 503
    town = request.args.get("town", "").strip()
    if not town:
        return jsonify(error="Type the name of a town."), 422
    try:
        return jsonify(current_weather(town, api_key))
    except WeatherError as error:
        return jsonify(error=str(error)), 502


if __name__ == "__main__":
    app.run()
