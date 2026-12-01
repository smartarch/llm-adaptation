The repeated failures suggest the earlier policies were withholding too much damage from the Cave. This version recruits a modest warrior force from surplus wheat, keeps at least one farmer producing food, sends healthy warriors to attack, and uses a farmer as a backup attacker when no Cave villager can attack that step. It also returns Cave villagers at meal age 3, so they can travel back and eat safely.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    CAVE_RETURN_AGE = 3
    VILLAGE_EAT_AGE = 4
    WARRIOR_TARGET = 5

    @staticmethod
    def _all_villagers(environment):
        return (
            list(getattr(environment, "warriors", []) or [])
            + list(getattr(environment, "farmers", []) or [])
        )

    def assign_in_village(self, components, environment, group_ids, step: int):
        components = list(components)
        valid_groups = set(group_ids)
        villagers = self._all_villagers(environment)
        wheat = max(0, environment.farm.wheat)
        dragon_hp = environment.dragon.hp
        assignments = {}

        # Meals come first. Eat by age 4, and never assign more meals than
        # the current stock of wheat can pay for.
        due = sorted(
            (v for v in components if v.steps_since_meal >= self.VILLAGE_EAT_AGE),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        for villager in due[:wheat]:
            assignments[id(villager)] = "eat"

        meals = sum(1 for v in due if id(v) in assignments)
        wheat_left = wheat - meals
        available = [v for v in components if id(v) not in assignments]

        farmer_count = sum(1 for v in villagers if v.role == "Farmer")
        warrior_count = sum(1 for v in villagers if v.role == "Warrior")
        meals_soon = sum(1 for v in villagers if v.steps_since_meal >= 3)

        # Build a small warrior force, preserving food for near-term meals
        # and leaving at least one farmer outside the spawn group.
        farmer_candidates = [v for v in available if v.role == "Farmer"]
        spawn_pair = []
        if (
            dragon_hp > 0
            and warrior_count < self.WARRIOR_TARGET
            and wheat_left >= 12 + meals_soon
            and len(farmer_candidates) >= 3
            and farmer_count >= 3
        ):
            spawn_pair = farmer_candidates[:2]
            for villager in spawn_pair:
                assignments[id(villager)] = "spawn warrior"

        available = [v for v in available if id(v) not in assignments]

        # Count Cave villagers who are still fed enough to attack this step.
        active_cave_attackers = sum(
            1
            for v in villagers
            if v.location == "Cave"
            and v.hp > 1
            and v.steps_since_meal < self.CAVE_RETURN_AGE
        )

        # Keep at least one farmer farming. Send warriors and surplus farmers
        # to attack; if no attacker can remain, send a farmer as a replacement.
        remaining_farmers = sum(1 for v in available if v.role == "Farmer")
        farmer_backup_sent = False

        for villager in available:
            if villager.role == "Warrior":
                group = "cave"
            elif dragon_hp <= 55 and remaining_farmers > 1:
                group = "cave"
                remaining_farmers -= 1
            elif (
                active_cave_attackers == 0
                and not farmer_backup_sent
                and remaining_farmers > 1
            ):
                group = "cave"
                remaining_farmers -= 1
                farmer_backup_sent = True
            else:
                group = "farm"

            assignments[id(villager)] = group

        # Explicitly assign every villager, including any not covered above.
        for villager in components:
            group = assignments.get(id(villager), "farm")
            if group in valid_groups:
                environment.assign_group(villager, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        valid_groups = set(group_ids)

        for villager in components:
            if (
                villager.steps_since_meal >= self.CAVE_RETURN_AGE
                or villager.hp <= 1
            ):
                group = "village"
            else:
                group = "attack"

            if group in valid_groups:
                environment.assign_group(villager, group)
```