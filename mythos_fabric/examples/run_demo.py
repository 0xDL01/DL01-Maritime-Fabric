from mythos_fabric.bus import global_bus
from mythos_fabric.agents.typhoon_agent import TyphoonAgent
from mythos_fabric.agents.flood_agent import FloodAgent
from mythos_fabric.agents.vessel_agent import VesselAgent


def print_vessel_advice(topic, payload):
    print(f"\n[{topic}]")
    for k, v in payload.items():
        print(f"  {k}: {v}")


def main():
    global_bus.subscribe("vessel.VESSEL-001.advice", print_vessel_advice)

    ty = TyphoonAgent()
    fl = FloodAgent()
    ty.start()
    fl.start()

    vessel_state = {
        "position": {"lat": 20.0, "lon": 140.0},
        "heading_deg": 0,
        "speed_kts": 10,
    }
    v1 = VesselAgent("VESSEL-001", vessel_state)
    v1.start()

    global_bus.publish("vessel.VESSEL-001.state", vessel_state)
    coords = vessel_state["position"]
    global_bus.publish("weather.typhoon.request", coords)
    global_bus.publish("flood.request", coords)


if __name__ == "__main__":
    main()
