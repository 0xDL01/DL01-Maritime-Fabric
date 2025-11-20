from datetime import datetime
from typing import Any, Dict

from ..agent_base import Agent


class VesselAgent(Agent):
    """
    Local brain for a single vessel.

    Subscribes to:
      - "weather.typhoon.update"
      - "flood.alert"
      - "earthquake.event" (future)
      - "threats.drone.alert" (future)
      - "threats.weapon.alert" (future)
      - f"vessel.{vessel_id}.state"

    Publishes:
      - f"vessel.{vessel_id}.advice"
    """

    def __init__(self, vessel_id: str, initial_state: Dict[str, Any]) -> None:
        super().__init__(
            name=f"VesselAgent[{vessel_id}]",
            subscribed_topics=[
                "weather.typhoon.update",
                "flood.alert",
                "earthquake.event",
                "threats.drone.alert",
                "threats.weapon.alert",
                f"vessel.{vessel_id}.state",
            ],
        )
        self.vessel_id = vessel_id
        self._hazards: Dict[str, Any] = {}
        self._state: Dict[str, Any] = {
            "id": vessel_id,
            **initial_state,
        }

    def handle_message(self, topic: str, payload: Any) -> None:
        if topic == f"vessel.{self.vessel_id}.state":
            self._state.update(payload)
        else:
            self._hazards[topic] = payload

        advice = self._compute_advice()
        if advice:
            self.publish(f"vessel.{self.vessel_id}.advice", advice)

    def _compute_advice(self) -> Dict[str, Any]:
        vs = self._state
        if not vs:
            return {}

        heading = vs.get("heading_deg", 0)
        speed = vs.get("speed_kts", 10)
        pos = vs.get("position", {})

        risk_level = "low"
        risk_tags = []

        ty = self._hazards.get("weather.typhoon.update")
        fl = self._hazards.get("flood.alert")

        if ty:
            intensity = ty.get("intensity")
            if intensity == "high":
                risk_level = "high"
                risk_tags.append("typhoon_high")
            elif intensity == "medium" and risk_level != "high":
                risk_level = "medium"
                risk_tags.append("typhoon_medium")

        if fl:
            fr = fl.get("risk_level")
            if fr == "high":
                risk_level = "high"
                risk_tags.append("flood_high")
            elif fr == "medium" and risk_level != "high":
                risk_level = "medium"
                risk_tags.append("flood_medium")

        rec_heading = heading
        rec_speed = speed
        note = "Conditions stable."

        if risk_level == "medium":
            rec_heading = (heading + 45) % 360
            rec_speed = max(speed, 12)
            note = "Moderate hazard: adjust course and maintain speed."

        if risk_level == "high":
            rec_heading = (heading + 90) % 360
            rec_speed = max(speed, 16)
            note = "High hazard: strong evasive manoeuvre recommended."

        return {
            "type": "navigation_advice",
            "vessel_id": self.vessel_id,
            "current_heading_deg": heading,
            "current_speed_kts": speed,
            "recommended_heading_deg": rec_heading,
            "recommended_speed_kts": rec_speed,
            "risk_level": risk_level,
            "risk_tags": risk_tags,
            "vessel_position": pos,
            "note": note,
            "generated_at": datetime.utcnow().isoformat() + "Z",
        }
