"""Two groups of 4 drones take turns: one group fully protects the most threatened field, the other one charges
(and waits at the charger when fully charged). The groups swap when a drone of the protecting group has to charge.
"""
from generated_adaptations.base_classes.farm import FarmAdaptation

SAFETY_MARGIN = 0.05
LOW_BATTERY_BUFFER = 0.02  # swap a bit before the first drone is forced to charge


class SmartFarmAdaptation(FarmAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.groups = None
        self.active = 0  # index of the protecting group

    def assign_drones(self, components, environment, group_ids, step: int):
        if self.groups is None:  # the first half of the drones (by battery) protects first, the other half charges
            drones = sorted(components, key=lambda d: d.battery, reverse=True)
            half = len(drones) // 2
            self.groups = [[d.id for d in drones[:half]], [d.id for d in drones[half:]]]

        def low(d):
            return d.battery <= d.energy_to_charger + SAFETY_MARGIN + LOW_BATTERY_BUFFER

        protecting = [d for d in components if d.id in self.groups[self.active]]
        if any(low(d) for d in protecting):
            self.active = 1 - self.active
            protecting = [d for d in components if d.id in self.groups[self.active]]

        # the most threatened field is protected by the drones of the group that are already there or closest
        most_threatened = max(environment.fields, key=lambda f: f.threat_level)
        protecting = [d for d in protecting if not d.battery <= d.energy_to_charger + SAFETY_MARGIN]
        protecting.sort(key=lambda d: (d.target_field != most_threatened.id, d.location.distance(most_threatened.closestPlaceToDrone(d))))
        protecting = protecting[:most_threatened.drones_for_full_protection]
        for drone in components:
            if drone in protecting:
                environment.assign_group(drone, f"protecting {most_threatened.id}")
            else:
                environment.assign_group(drone, "charging")
