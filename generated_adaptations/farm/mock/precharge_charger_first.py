"""Like precharge_by_threat, but the drones for a new most threatened field are taken from the charger first: drones already
protecting the field, then charged drones (at least PRECHARGE battery) waiting at the charger, then drones from the other
fields, and only then the charging drones with the most battery. The most threatened field often changes back and forth
(by one bird), so this keeps the drones on the other fields and reduces the flights between the fields.

Charging: a drone goes to charge at the latest when its battery drops to the energy needed to reach the charger plus a
safety margin. The other fields are protected (fully) only by drones with at least PRECHARGE battery that are not
charging; the remaining drones charge (pre-charging) and wait at the charger.
"""
from generated_adaptations.base_classes.farm import FarmAdaptation

SAFETY_MARGIN = 0.05
PRECHARGE = 0.6


class SmartFarmAdaptation(FarmAdaptation):
    def assign_drones(self, components, environment, group_ids, step: int):
        def must_charge(d):
            return d.battery <= d.energy_to_charger + SAFETY_MARGIN

        def at_charger(d):
            return d.target_charger is not None

        drones = [d for d in components if not must_charge(d)]
        fields = sorted(environment.fields, key=lambda f: f.threat_level, reverse=True)

        def dist(d, field):
            return d.location.distance(field.closestPlaceToDrone(d))

        # the most threatened field: drones already there, then charged drones from the charger,
        # then drones from the other fields, then the charging drones with the most battery
        mtf = fields[0]
        def mtf_order(d):
            if d.target_field == mtf.id:
                return (0, 0)
            if at_charger(d) and d.battery >= PRECHARGE:
                return (1, dist(d, mtf))
            if d.target_field is not None:
                return (2, dist(d, mtf))
            return (3, -d.battery)
        for drone in sorted(drones, key=mtf_order)[:mtf.drones_for_full_protection]:
            environment.assign_group(drone, f"protecting {mtf.id}")
            drones.remove(drone)

        # the other fields: drones with enough battery (that are not charging), fully protected fields only
        free = [d for d in drones if d.battery >= PRECHARGE and not (at_charger(d) and d.battery < 1)]
        for field in fields[1:]:
            nearest = sorted(free, key=lambda d: (d.target_field != field.id, dist(d, field)))[:field.drones_for_full_protection]
            if len(nearest) < field.drones_for_full_protection:
                continue
            for drone in nearest:
                environment.assign_group(drone, f"protecting {field.id}")
                free.remove(drone)
                drones.remove(drone)

        for drone in components:
            if drone in drones or must_charge(drone):
                environment.assign_group(drone, "charging")
