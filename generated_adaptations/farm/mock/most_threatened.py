"""Assign drones to fully protect the most threatened field. Keep other drones where they were.

Greedy charging: a drone goes to charge when its battery drops to the energy needed to reach the charger plus a safety
margin, and it stays at the charger until it is fully charged.
"""
from generated_adaptations.base_classes.farm import FarmAdaptation

SAFETY_MARGIN = 0.05


class SmartFarmAdaptation(FarmAdaptation):
    def assign_drones(self, components, environment, group_ids, step: int):
        charging = [d for d in components
                    if d.battery <= d.energy_to_charger + SAFETY_MARGIN or (d.state in ("charging", "moving_to_charger") and d.battery < 1)]
        for drone in charging:
            environment.assign_group(drone, "charging")
        available = [d for d in components if d not in charging]

        most_threatened = max(environment.fields, key=lambda f: f.threat_level)
        nearest_drones = sorted(available, key=lambda d: d.location.distance(most_threatened.closestPlaceToDrone(d)))
        for drone in nearest_drones[:most_threatened.drones_for_full_protection]:
            environment.assign_group(drone, f"protecting {most_threatened.id}")
            nearest_drones.remove(drone)

        for drone in nearest_drones:
            if drone.target_field is not None and f"protecting {drone.target_field}" in group_ids:
                environment.assign_group(drone, f"protecting {drone.target_field}")
            elif drone.state == "charging":  # fully charged, wait at the charger
                environment.assign_group(drone, "charging")
            else:
                environment.assign_group(drone, "idle")
