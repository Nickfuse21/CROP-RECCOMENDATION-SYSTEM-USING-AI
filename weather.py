"""Current temperature and humidity of an Indian town, from OpenWeather."""

import requests

URL = "https://api.openweathermap.org/data/2.5/weather"


class WeatherError(RuntimeError):
    """The weather could not be fetched. The message is safe to show."""


def current_weather(town: str, api_key: str) -> dict[str, float]:
    # ",IN" matters: a bare "Salem" is the one in Oregon.
    query = {"q": f"{town},IN", "units": "metric", "appid": api_key}
    try:
        response = requests.get(URL, params=query, timeout=8)
        if response.status_code == 404:
            raise WeatherError(f"No town called {town} was found in India.")
        response.raise_for_status()
        main = response.json()["main"]
        return {"temperature": float(main["temp"]), "humidity": float(main["humidity"])}
    except (requests.RequestException, KeyError, TypeError, ValueError):
        # Not chained or logged with details: the request address contains the key.
        raise WeatherError("The weather service did not answer. Type the values in.") from None
