I’d change the priority from building a large army before fighting to getting healthy warriors attacking early, while keeping enough farmers working to fund meals and occasional warrior spawns. Meal assignments take precedence, and Cave villagers head back early enough to travel and eat safely. When the Dragon is nearly defeated, healthy farmers join the attack.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Leave the Cave at age 4; after the travel step, eat in the Village
    # at age 5, before starvation begins at age 6.
    CAVE_RETURN_AGE = 4
    VILLAGE_EAT_AGE = 5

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

        # Spend food on meals first, prioritizing those closest to starvation.
        due = sorted(
            (v for v in components if v.steps_since_meal >= self.VILLAGE_EAT_AGE),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        for villager in due[:wheat]:
            assignments[id(villager)] = "eat"

        meals = sum(1 for v in due if id(v) in assignments)
        wheat_left = wheat - meals
        available = [v for v in components if id(v) not in assignments]

        # Leave a reserve for meals approaching next turn; only spawn one
        # warrior at a time, and retain at least one farmer to produce food.
        upcoming_meals = sum(
            1 for v in villagers if v.steps_since_meal >= 4
        )
        farmer_count = sum(1 for v in villagers if v.role == "Farmer")
        warrior_count = sum(1 for v in villagers if v.role == "Warrior")
        village_farmers = [v for v in available if v.role == "Farmer"]

        can_spawn = (
            wheat_left >= 12 + upcoming_meals
            and len(available) >= 2
            and dragon_hp > 0
        )
        if can_spawn:
            pair = []
            if len(village_farmers) >= 3:
                pair = village_farmers[:2]
            elif len(village_farmers) >= 2 and farmer_count > 2:
                pair = village_farmers[:2]
            elif len(available) >= 2 and farmer_count <= 1:
                # Use non-farmers as helpers only when doing so does not take
                # the last farmer away from food production.
                pair = [v for v in available if v.role == "Warrior"][:2]

            if len(pair) == 2:
                for villager in pair:
                    assignments[id(villager)] = "spawn warrior"

        available = [v for v in available if id(v) not in assignments]

        cave_attackers = sum(
            1
            for v in villagers
            if v.location == "Cave"
            and v.hp > 1
            and v.steps_since_meal < self.CAVE_RETURN_AGE
        )

        # Send every available warrior to fight. Farmers stay on the farm
        # unless the Dragon is nearly dead or no current attacker can remain.
        for villager in available:
            if villager.role == "Warrior":
                group = "cave"
            elif dragon_hp <= 25:
                group = "cave"
            elif cave_attackers == 0:
                group = "cave"
                cave_attackers += 1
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
                villager.steps_since_meal >= self.CAVE_RETURN_AGE
                or villager.hp <= 1
            ):
                group = "village"
            else:
                group = "attack"

            if group in valid_groups:
                environment.assign_group(villager, group)
```