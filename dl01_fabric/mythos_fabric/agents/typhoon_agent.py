from datetime import datetime
from typing import Any, Dict

import requests

from ..agent_base import Agent
from ..config import get_service_config


class TyphoonAgent(Agent):
    """
    Typhoon-like agent using free Open-Meteo forecast.

    Listens:
      topic: "weather.typhoon.request"
      payload: {"lat": float, "lon": float}

    Publishes:
      topic: "weather.typhoon.update"
    """

    def __init__(self) -> None:
        super().__init__("TyphoonAgent", ["weather.typhoon.request"])

    def handle_message(self, topic: str, payload: Any) -> None:
        if topic != "weather.typhoon.request":
            return

        lat = payload.get("lat")
        lon = payload.get("lon")
        if lat is None or lon is None:
            return

        event = self._fetch_typhoon_like_event(lat, lon)
        if event:
            self.publish("weather.typhoon.update", event)

    def _fetch_typhoon_like_event(self, lat: float, lon: float) -> Dict[str, Any]:
        cfg = get_service_config("weather")
        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": "windspeed_10m,winddirection_10m,precipitation",
            "forecast_days": 1,
            "timezone": "UTC",
        }
        resp = requests.get(cfg.base_url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        hourly = data.get("hourly", {})
        speeds = hourly.get("windspeed_10m", [])
        dirs = hourly.get("winddirection_10m", [])
        precip = hourly.get("precipitation", [])
        times = hourly.get("time", [])

        if not speeds or not times:
            return {}

        max_speed = max(speeds)
        idx = speeds.index(max_speed)
        max_dir = dirs[idx] if idx < len(dirs) else None
        max_precip = max(precip) if precip else 0.0
        t_max = times[idx]

        if max_speed < 10:
            intensity = "low"
        elif max_speed < 20:
            intensity = "medium"
        else:
            intensity = "high"

        return {
            "type": "typhoon_update",
            "region_center": {"lat": lat, "lon": lon},
            "max_wind_speed_ms": max_speed,
            "max_wind_direction_deg": max_dir,
            "max_hourly_precip_mm": max_precip,
            "intensity": intensity,
            "source": "open-meteo/free",
            "time_of_max": t_max,
            "generated_at": datetime.utcnow().isoformat() + "Z",
        }
