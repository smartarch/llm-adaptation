"""Like precharge_charger_first, but with a "sticky" most threatened field: the drones move to a different field only if
its threat level is higher than the threat level of the current target by more than TOLERANCE. The most threatened field
often changes back and forth by one bird, so this saves many flights between the fields, but it violates the required
constraint fully_protect_most_threatened (used to evaluate how much damage the constraint costs).
"""
from generated_adaptations.base_classes.farm import FarmAdaptation

SAFETY_MARGIN = 0.05
PRECHARGE = 0.6
TOLERANCE = 0.025  # two birds (the threat level is the share of the 80 birds in the field)


class SmartFarmAdaptation(FarmAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.target_id = None  # the field treated as the most threatened one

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
        threat = {f.id: f.threat_level for f in environment.fields}
        if self.target_id is None or threat[fields[0].id] > threat[self.target_id] + TOLERANCE:
            self.target_id = fields[0].id  # switch only if another field is clearly more threatened
        mtf = next(f for f in environment.fields if f.id == self.target_id)
        fields = [mtf] + [f for f in fields if f is not mtf]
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
