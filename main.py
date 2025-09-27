# main.py – Sentient GRID compatible weather agent
import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI()


class WeatherRequest(BaseModel):
    """Payload the GRID will send."""
    lat: float          # e.g. 37.7749
    lon: float          # e.g. -122.4194
    hours: int = 48     # max hours to return (Open‑Meteo caps at 48)


def _fetch_from_open_meteo(lat: float, lon: float, hours: int):
    """
    Calls the free Open‑Meteo endpoint (no key required) and returns a list
    of dicts with time, temperature, precipitation and wind.
    """
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "temperature_2m,precipitation,windspeed_10m",
        "past_days": 1,            # include yesterday for continuity
        "forecast_days": 2,        # provides up to 48 h forward
        "timezone": "auto",
    }

    try:
        resp = requests.get(url, params=params, timeout=10)
        resp.raise_for_status()
    except Exception as e:
        raise HTTPException(status_code=502,
                            detail=f"Open‑Meteo request failed: {e}")

    data = resp.json()
    times = data["hourly"]["time"]
    temps = data["hourly"]["temperature_2m"]
    precs = data["hourly"]["precipitation"]
    winds = data["hourly"]["windspeed_10m"]

    limit = min(hours, len(times))
    forecast = [
        {
            "time": times[i],
            "temp_c": temps[i],
            "precip_mm": precs[i],
            "wind_mps": winds[i],
        }
        for i in range(limit)
    ]
    return forecast


@app.post("/process")
def process(req: WeatherRequest):
    """
    GRID‑compatible entry point.
    Returns: {"output": [...], "meta": {"source": "Open-Meteo"}}
    """
    forecast = _fetch_from_open_meteo(req.lat, req.lon, req.hours)
    return {"output": forecast, "meta": {"source": "Open-Meteo"}}