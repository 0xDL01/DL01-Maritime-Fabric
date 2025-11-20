from datetime import datetime, timedelta
from typing import Dict, Any, List

import math
import requests
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)


def fetch_weather(lat: float, lon: float) -> Dict[str, Any]:
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "windspeed_10m,winddirection_10m,precipitation",
        "forecast_days": 1,
        "timezone": "UTC",
    }
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    return resp.json()


def compute_typhoon_like(weather_data: Dict[str, Any]) -> Dict[str, Any]:
    hourly = weather_data.get("hourly", {})
    speeds = hourly.get("windspeed_10m", [])
    dirs = hourly.get("winddirection_10m", [])
    times = hourly.get("time", [])

    if not speeds or not times:
        return {"available": False}

    max_speed = max(speeds)
    idx = speeds.index(max_speed)
    max_dir = dirs[idx] if idx < len(dirs) else None
    t_max = times[idx]

    if max_speed < 10:
        intensity = "low"
    elif max_speed < 20:
        intensity = "medium"
    else:
        intensity = "high"

    return {
        "available": True,
        "max_wind_speed_ms": max_speed,
        "max_wind_direction_deg": max_dir,
        "time_of_max": t_max,
        "intensity": intensity,
    }


def compute_flood_risk(weather_data: Dict[str, Any]) -> Dict[str, Any]:
    hourly = weather_data.get("hourly", {})
    rain = hourly.get("precipitation", [])
    times = hourly.get("time", [])

    if not rain or not times:
        return {"available": False}

    total_rain = float(sum(rain))

    if total_rain < 10:
        risk = "low"
    elif total_rain < 40:
        risk = "medium"
    else:
        risk = "high"

    return {
        "available": True,
        "total_rain_mm_next_24h": total_rain,
        "risk_level": risk,
    }


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def fetch_earthquakes(lat: float, lon: float, past_hours: int = 6) -> List[Dict[str, Any]]:
    now = datetime.utcnow()
    start = now - timedelta(hours=past_hours)

    url = "https://earthquake.usgs.gov/fdsnws/event/1/query"
    params = {
        "format": "geojson",
        "starttime": start.strftime("%Y-%m-%dT%H:%M:%S"),
        "endtime": now.strftime("%Y-%m-%dT%H:%M:%S"),
        "minmagnitude": 3.5,
    }

    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json()

    feats = data.get("features", [])
    result: List[Dict[str, Any]] = []

    for f in feats:
        props = f.get("properties", {})
        geom = f.get("geometry", {})
        coords = geom.get("coordinates", [None, None, None])

        if len(coords) < 2 or coords[0] is None or coords[1] is None:
            continue

        eq_lon, eq_lat = float(coords[0]), float(coords[1])
        dist_km = haversine_km(lat, lon, eq_lat, eq_lon)
        if dist_km > 1000:
            continue

        ts_ms = props.get("time")
        if ts_ms is None:
            continue

        t_iso = datetime.utcfromtimestamp(ts_ms / 1000).isoformat() + "Z"

        result.append(
            {
                "latitude": eq_lat,
                "longitude": eq_lon,
                "magnitude": props.get("mag"),
                "place": props.get("place"),
                "time": t_iso,
                "distance_km": round(dist_km, 1),
            }
        )

    result.sort(key=lambda x: x.get("magnitude") or 0, reverse=True)
    return result[:10]


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/status")
def api_status():
    try:
        lat = float(request.args.get("lat"))
        lon = float(request.args.get("lon"))
    except (TypeError, ValueError):
        return jsonify({"error": "lat and lon query params required"}), 400

    try:
        weather_raw = fetch_weather(lat, lon)
        typhoon_info = compute_typhoon_like(weather_raw)
        flood_info = compute_flood_risk(weather_raw)
        earthquakes = fetch_earthquakes(lat, lon)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    return jsonify(
        {
            "user_location": {"lat": lat, "lon": lon},
            "typhoon": typhoon_info,
            "flood": flood_info,
            "earthquakes": earthquakes,
            "generated_at": datetime.utcnow().isoformat() + "Z",
        }
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5090, debug=True)
