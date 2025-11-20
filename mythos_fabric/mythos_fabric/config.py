from dataclasses import dataclass
from typing import Optional, Dict

API_MODE = "free"  # change to "paid" later when you add keys


@dataclass
class ServiceConfig:
    base_url: str
    api_key: Optional[str] = None
    notes: str = ""


FREE_SERVICES: Dict[str, ServiceConfig] = {
    "weather": ServiceConfig(
        base_url="https://api.open-meteo.com/v1/forecast",
        notes="Open-Meteo free, no key – used for wind/rain.",
    ),
    "earthquake": ServiceConfig(
        base_url="https://earthquake.usgs.gov/fdsnws/event/1/query",
        notes="USGS GeoJSON earthquake feed.",
    ),
}

PAID_SERVICES: Dict[str, ServiceConfig] = {
    "weather": ServiceConfig(
        base_url="https://api.weatherapi.com/v1/forecast.json",
        api_key="YOUR_WEATHER_API_KEY_HERE",
        notes="Premium weather API (example).",
    ),
    "earthquake": ServiceConfig(
        base_url="https://premium-earthquake-api.example.com/data",
        api_key="YOUR_EARTHQUAKE_API_KEY_HERE",
        notes="Premium seismic feed (example).",
    ),
}


def get_service_config(service_name: str) -> ServiceConfig:
    if API_MODE == "paid":
        cfg = PAID_SERVICES.get(service_name)
        if cfg is None:
            raise KeyError(f"No PAID config for '{service_name}'")
        return cfg

    cfg = FREE_SERVICES.get(service_name)
    if cfg is None:
        raise KeyError(f"No FREE config for '{service_name}'")
    return cfg
