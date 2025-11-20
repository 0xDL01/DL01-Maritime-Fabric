from datetime import datetime, timedelta
from typing import Any, Dict, List

import requests

from ..agent_base import Agent
from ..config import get_service_config


class EarthquakeAgent(Agent):
    """
    EarthquakeAgent

    Listens:
      topic: "earthquake.request"
      payload: {"past_hours": int, "min_magnitude": float}

    Publishes:
      topic: "earthquake.event"
    """

    def __init__(self) -> None:
        super().__init__("EarthquakeAgent", ["earthquake.request"])

    def handle_message(self, topic: str, payload: Any) -> None:
        if topic != "earthquake.request":
            return

        past_hours = int(payload.get("past_hours", 6))
        min_mag = float(payload.get("min_magnitude", 5.0))

        events = self._fetch_recent_quakes(past_hours, min_mag)
        for ev in events:
            self.publish("earthquake.event", ev)

    def _fetch_recent_quakes(self, past_hours: int, min_mag: float) -> List[Dict[str, Any]]:
        cfg = get_service_config("earthquake")

        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=past_hours)

        params = {
            "format": "geojson",
            "starttime": start_time.strftime("%Y-%m-%dT%H:%M:%S"),
            "endtime": end_time.strftime("%Y-%m-%dT%H:%M:%S"),
            "minmagnitude": min_mag,
        }

        resp = requests.get(cfg.base_url, params=params, timeout=10)
        resp.raise_for_status()
        data = resp.json()

        features = data.get("features", [])
        out: List[Dict[str, Any]] = []

        for f in features:
            props = f.get("properties", {})
            geom = f.get("geometry", {})
            coords = geom.get("coordinates", [None, None, None])

            ts_ms = props.get("time")
            if ts_ms is None:
                continue

            ev_time = datetime.utcfromtimestamp(ts_ms / 1000).isoformat() + "Z"

            out.append(
                {
                    "type": "earthquake_event",
                    "magnitude": props.get("mag"),
                    "place": props.get("place"),
                    "time": ev_time,
                    "depth_km": coords[2] if len(coords) > 2 else None,
                    "location": {"lon": coords[0], "lat": coords[1]},
                    "source": "usgs/free",
                }
            )

        return out
