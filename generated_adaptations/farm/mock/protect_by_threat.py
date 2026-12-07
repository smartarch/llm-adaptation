"""Order fields by threat level and assign the closest drones to protect them.

Greedy charging: a drone goes to charge when its battery drops to the energy needed to reach the charger plus a safety
margin, and it stays at the charger until it is fully charged.
"""
from generated_adaptations.base_classes.farm import FarmAdaptation

SAFETY_MARGIN = 0.05


class SmartFarmAdaptation(FarmAdaptation):
    def assign_drones(self, components, environment, group_ids, step: int):
        drones = list(components)
        for drone in components:
            if drone.battery <= drone.energy_to_charger + SAFETY_MARGIN or (drone.state in ("charging", "moving_to_charger") and drone.battery < 1):
                environment.assign_group(drone, "charging")
                drones.remove(drone)

        fields = sorted(environment.fields, key=lambda f: f.threat_level, reverse=True)
        for field in fields:
            def order(d):
                if d.target_field == field.id:
                    return 0  # Already protecting this field
                return d.location.distance(field.closestPlaceToDrone(d))

            nearest_drones = sorted(drones, key=order)
            for drone in nearest_drones[:field.drones_for_full_protection]:
                environment.assign_group(drone, f"protecting {field.id}")
                drones.remove(drone)

        for drone in drones:  # more drones than the fields need (only if some fields have no threat)
            environment.assign_group(drone, "idle")
