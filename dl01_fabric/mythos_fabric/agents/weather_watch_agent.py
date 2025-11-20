import time
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple

import requests

from ..agent_base import Agent
from ..config import get_service_config


class WeatherWatchAgent(Agent):
    """
    Continuously monitors weather over regions and publishes 'weather.alert'
    when thresholds or big movements are detected.
    """

    def __init__(
        self,
        watch_regions: List[Dict[str, Any]],
        poll_interval_sec: int = 300,
        wind_threshold_ms: float = 15.0,
        rain_threshold_mm: float = 10.0,
        delta_factor: float = 0.4,
    ) -> None:
        super().__init__(name="WeatherWatchAgent", subscribed_topics=[])

        self.watch_regions = watch_regions
        self.poll_interval_sec = poll_interval_sec
        self.wind_threshold_ms = wind_threshold_ms
        self.rain_threshold_mm = rain_threshold_mm
        self.delta_factor = delta_factor

        self._last_state: Dict[str, Dict[str, float]] = {}

    def handle_message(self, topic: str, payload: Any) -> None:
        # Passive; driven by run_forever loop.
        return

    def run_forever(self) -> None:
        while True:
            for region in self.watch_regions:
                self._check_region(region)
            time.sleep(self.poll_interval_sec)

    def _check_region(self, region: Dict[str, Any]) -> None:
        region_id = region["id"]
        lat = region["lat"]
        lon = region["lon"]

        cfg = get_service_config("weather")
        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": "windspeed_10m,precipitation",
            "forecast_days": 1,
            "timezone": "UTC",
        }

        try:
            resp = requests.get(cfg.base_url, params=params, timeout=10)
            resp.raise_for_status()
            data = resp.json()
        except Exception as e:
            print(f"[WeatherWatchAgent] Error fetching weather for {region_id}: {e}")
            return

        hourly = data.get("hourly", {})
        speeds = hourly.get("windspeed_10m", [])
        rain = hourly.get("precipitation", [])
        times = hourly.get("time", [])

        if not speeds or not rain or not times:
            return

        current_wind = float(speeds[-1])
        current_rain = float(rain[-1])
        current_time_str = times[-1]

        prev = self._last_state.get(region_id)
        self._last_state[region_id] = {"wind": current_wind, "rain": current_rain}

        should_alert, reasons = self._should_alert(prev, current_wind, current_rain)

        if should_alert:
            alert = {
                "type": "weather_alert",
                "region_id": region_id,
                "location": {"lat": lat, "lon": lon},
                "wind_speed_ms": current_wind,
                "rain_mm": current_rain,
                "reasons": reasons,
                "timestamp": current_time_str,
                "generated_at": datetime.utcnow().isoformat() + "Z",
                "source": "WeatherWatchAgent/open-meteo",
            }
            self.publish("weather.alert", alert)

    def _should_alert(
        self,
        prev: Optional[Dict[str, float]],
        wind_now: float,
        rain_now: float,
    ) -> Tuple[bool, List[str]]:
        reasons: List[str] = []

        if wind_now >= self.wind_threshold_ms:
            reasons.append("wind_above_threshold")
        if rain_now >= self.rain_threshold_mm:
            reasons.append("rain_above_threshold")

        if prev is not None:
            wind_prev = prev["wind"]
            rain_prev = prev["rain"]

            if wind_prev > 0:
                wind_change = abs(wind_now - wind_prev) / wind_prev
                if wind_change >= self.delta_factor:
                    reasons.append("wind_changed_rapidly")

            if rain_prev > 0:
                rain_change = abs(rain_now - rain_prev) / rain_prev
                if rain_change >= self.delta_factor:
                    reasons.append("rain_changed_rapidly")

        return (len(reasons) > 0), reasons
