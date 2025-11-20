from typing import Any
from ..agent_base import Agent


class WeaponThreatStubAgent(Agent):
    """
    PUBLIC STUB.

    Real weapon-threat detection (signal anomalies, sensors, etc.)
    lives in a separate, air-gapped repository.

    This stub only forwards demo test messages.
    """

    def __init__(self) -> None:
        super().__init__("WeaponThreatStubAgent", ["threats.weapon.test"])

    def handle_message(self, topic: str, payload: Any) -> None:
        alert = {
            "type": "weapon_alert_demo",
            "details": payload,
        }
        self.publish("threats.weapon.alert", alert)
