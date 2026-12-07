"""Fully protect the most threatened field and protect the other fields by threat level, with pre-charging: a drone that
does not protect the most threatened field goes to charge already when its battery drops below PRECHARGE, so that charged
drones are ready to replace the drones on the most threatened field.

Charging: a drone goes to charge at the latest when its battery drops to the energy needed to reach the charger plus a
safety margin, and it stays at the charger until it is fully charged (unless it is needed for the most threatened field).
"""
from generated_adaptations.base_classes.farm import FarmAdaptation

SAFETY_MARGIN = 0.05
PRECHARGE = 0.6


class SmartFarmAdaptation(FarmAdaptation):
    def assign_drones(self, components, environment, group_ids, step: int):
        def must_charge(d):
            return d.battery <= d.energy_to_charger + SAFETY_MARGIN

        def charging(d):  # not fully charged at the charger (or on the way)
            return d.state in ("charging", "moving_to_charger") and d.battery < 1

        drones = [d for d in components if not must_charge(d)]
        fields = sorted(environment.fields, key=lambda f: f.threat_level, reverse=True)

        def order(field):
            def key(d):
                return (0 if d.target_field == field.id else 1, d.location.distance(field.closestPlaceToDrone(d)))
            return key

        # the most threatened field: the drones that are not charging first, then the charging drones with most battery
        most_threatened = fields[0]
        candidates = sorted([d for d in drones if not charging(d)], key=order(most_threatened)) \
            + sorted([d for d in drones if charging(d)], key=lambda d: -d.battery)
        for drone in candidates[:most_threatened.drones_for_full_protection]:
            environment.assign_group(drone, f"protecting {most_threatened.id}")
            drones.remove(drone)

        # the other fields: only drones that are not charging and have enough battery
        free = [d for d in drones if not charging(d) and d.battery >= PRECHARGE]
        for field in fields[1:]:
            nearest = sorted(free, key=order(field))[:field.drones_for_full_protection]
            if len(nearest) < field.drones_for_full_protection:
                continue  # do not protect a field only partially
            for drone in nearest:
                environment.assign_group(drone, f"protecting {field.id}")
                free.remove(drone)
                drones.remove(drone)

        for drone in components:
            if drone in drones or must_charge(drone):
                environment.assign_group(drone, "charging")
