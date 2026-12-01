The recurring starvation came from letting Cave villagers stay away too long: they need time both to travel back and to eat in the Village. This version starts their return at age 3 and feeds Village villagers from age 4, prioritizing the most overdue meals. It keeps farmers working, recruits warriors from surplus wheat while retaining a farmer, and sends healthy warriors to attack rather than delaying the fight.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    CAVE_RETURN_AGE = 3
    VILLAGE_EAT_AGE = 4
    WARRIOR_TARGET = 6

    @staticmethod
    def _all_villagers(environment):
        return list(getattr(environment, "warriors", []) or []) + list(
            getattr(environment, "farmers", []) or []
        )

    def assign_in_village(self, components, environment, group_ids, step: int):
        components = list(components)
        valid_groups = set(group_ids)
        villagers = self._all_villagers(environment)
        wheat = max(0, environment.farm.wheat)
        dragon_hp = environment.dragon.hp
        assignments = {}

        # Eat as soon as possible, before villagers can reach the starvation
        # limit. Only assign as many meals as the available wheat can cover.
        due = sorted(
            (v for v in components if v.steps_since_meal >= self.VILLAGE_EAT_AGE),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        for villager in due[:wheat]:
            assignments[id(villager)] = "eat"

        meals = sum(1 for v in due if id(v) in assignments)
        wheat_left = wheat - meals
        available = [v for v in components if id(v) not in assignments]

        warrior_count = sum(1 for v in villagers if v.role == "Warrior")
        farmer_count = sum(1 for v in villagers if v.role == "Farmer")
        meals_due_soon = sum(
            1 for v in villagers if v.steps_since_meal >= 3
        )

        # Spawn warriors using surplus wheat, leaving at least one farmer
        # unassigned to spawning so food production continues.
        farmers_here = [v for v in available if v.role == "Farmer"]
        if (
            dragon_hp > 0
            and warrior_count < self.WARRIOR_TARGET
            and farmer_count >= 2
            and len(farmers_here) >= 2
            and wheat_left >= 12 + meals_due_soon
        ):
            for villager in farmers_here[:2]:
                assignments[id(villager)] = "spawn warrior"

        available = [v for v in available if id(v) not in assignments]

        for villager in available:
            if villager.role == "Warrior":
                group = "cave"
            elif dragon_hp <= 20:
                # Commit farmers to the final attack only when close to victory.
                group = "cave"
            else:
                group = "farm"
            assignments[id(villager)] = group

        # Every component is explicitly assigned on every call.
        for villager in components:
            group = assignments.get(id(villager), "farm")
            if group in valid_groups:
                environment.assign_group(villager, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        valid_groups = set(group_ids)

        for villager in components:
            # Returning at age 3 leaves time for the travel step and a meal
            # in the Village before the six-step starvation threshold.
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