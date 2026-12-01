The prior policy could leave the Cave without an attacker during synchronized meal rotations, letting the Dragon regenerate, and it did not reliably build a strong warrior force. This version recruits warriors up to a target while reserving wheat for meals, keeps farmers working until needed, and sends a replacement to the Cave whenever the current attackers are due to leave. Cave villagers return early enough to travel back and eat before starvation.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    RETURN_AGE = 4
    EAT_AGE = 4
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

        # Eat before taking any other action. Never request meals the farm
        # cannot currently afford.
        due = sorted(
            (v for v in components if v.steps_since_meal >= self.EAT_AGE),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        for villager in due[:wheat]:
            assignments[id(villager)] = "eat"

        meals_taken = sum(1 for v in due if id(v) in assignments)
        wheat_left = wheat - meals_taken
        available = [v for v in components if id(v) not in assignments]

        warriors = sum(1 for v in villagers if v.role == "Warrior")
        imminent_meals = sum(
            1 for v in villagers if v.steps_since_meal >= 3
        )

        # Recruit warriors early, but do not spend food needed for meals that
        # are due now or soon. A pair is committed only when both are available.
        if (
            dragon_hp > 0
            and warriors < self.WARRIOR_TARGET
            and wheat_left >= 12 + imminent_meals
            and len(available) >= 3
        ):
            pair = sorted(
                available,
                key=lambda v: (v.role != "Farmer", v.steps_since_meal),
            )[:2]
            for villager in pair:
                assignments[id(villager)] = "spawn warrior"

        available = [v for v in available if id(v) not in assignments]

        # Count only villagers who will still be able to attack this step.
        cave_attackers = sum(
            1
            for v in villagers
            if v.location == "Cave"
            and v.hp > 0
            and v.steps_since_meal < self.RETURN_AGE
        )

        farmers_available = sum(1 for v in available if v.role == "Farmer")
        for villager in available:
            if villager.role == "Warrior":
                group = "cave"
            elif dragon_hp <= 30:
                # Commit the farming workforce to finish the fight.
                group = "cave"
            elif cave_attackers == 0 and villager.role == "Farmer":
                # Keep the Dragon from regenerating while attackers rotate.
                group = "cave"
                cave_attackers += 1
                farmers_available -= 1
            elif wheat_left > 18 and farmers_available > 1:
                # Use surplus farmers to increase damage without abandoning
                # the food supply.
                group = "cave"
                cave_attackers += 1
                farmers_available -= 1
            else:
                group = "farm"

            assignments[id(villager)] = group

        for villager in components:
            group = assignments.get(id(villager), "farm")
            if group in valid_groups:
                environment.assign_group(villager, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        valid_groups = set(group_ids)

        for villager in components:
            if (
                villager.steps_since_meal >= self.RETURN_AGE
                or villager.hp <= 1
            ):
                group = "village"
            else:
                group = "attack"

            if group in valid_groups:
                environment.assign_group(villager, group)
```