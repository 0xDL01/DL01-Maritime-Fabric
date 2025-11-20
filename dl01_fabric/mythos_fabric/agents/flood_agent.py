from datetime import datetime
from typing import Any, Dict

import requests

from ..agent_base import Agent
from ..config import get_service_config


class FloodAgent(Agent):
    """
    FloodAgent

    Listens:
      topic: "flood.request"
      payload: {"lat": float, "lon": float}

    Publishes:
      topic: "flood.alert"
    """

    def __init__(self) -> None:
        super().__init__("FloodAgent", ["flood.request"])

    def handle_message(self, topic: str, payload: Any) -> None:
        if topic != "flood.request":
            return

        lat = payload.get("lat")
        lon = payload.get("lon")
        if lat is None or lon is None:
            return

        alert = self._estimate_flood_risk(lat, lon)
        if alert:
            self.publish("flood.alert", alert)

    def _estimate_flood_risk(self, lat: float, lon: float) -> Dict[str, Any]:
        cfg = get_service_config("weather")
        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": "precipitation",
            "forecast_days": 1,
            "timezone": "UTC",
        }
        resp = requests.get(cfg.base_url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        hourly = data.get("hourly", {})
        rain = hourly.get("precipitation", [])
        times = hourly.get("time", [])

        if not rain or not times:
            return {}

        total_rain = float(sum(rain))

        if total_rain < 10:
            risk = "low"
        elif total_rain < 40:
            risk = "medium"
        else:
            risk = "high"

        return {
            "type": "flood_alert",
            "location": {"lat": lat, "lon": lon},
            "total_rain_mm_next_24h": total_rain,
            "risk_level": risk,
            "source": "open-meteo/free",
            "generated_at": datetime.utcnow().isoformat() + "Z",
        }
