The key is to avoid making recruitment and farming compete with the attack force: keep just one farmer working when possible, use surplus villagers to spawn warriors or attack, and send every healthy warrior to fight. Villagers return from the Cave at meal age 3, leaving time to travel and eat before starvation; Village villagers eat at age 4. Recruitment is limited to one pair per step and preserves wheat for meals due soon.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # A villager returning from the Cave at age 3 reaches the Village at age 4
    # and can eat before hitting the six-step starvation threshold.
    CAVE_RETURN_AGE = 3
    VILLAGE_EAT_AGE = 4

    @staticmethod
    def _all_villagers(environment):
        return (
            list(getattr(environment, "warriors", []) or [])
            + list(getattr(environment, "farmers", []) or [])
        )

    def assign_in_village(self, components, environment, group_ids, step: int):
        components = list(components)
        valid_groups = set(group_ids)
        all_villagers = self._all_villagers(environment)
        wheat = max(0, environment.farm.wheat)
        dragon_hp = environment.dragon.hp
        assignments = {}

        # Spend wheat on meals first, prioritizing the most overdue villagers.
        due = sorted(
            (v for v in components if v.steps_since_meal >= self.VILLAGE_EAT_AGE),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        for villager in due[:wheat]:
            assignments[id(villager)] = "eat"

        meals_assigned = sum(1 for v in due if id(v) in assignments)
        wheat_after_meals = wheat - meals_assigned
        available = [v for v in components if id(v) not in assignments]

        population = len(all_villagers)
        farmer_count = sum(1 for v in all_villagers if v.role == "Farmer")
        warrior_count = sum(1 for v in all_villagers if v.role == "Warrior")

        # Save food for villagers who will soon need a meal. One farmer is
        # retained for production; if the population is very small, prioritize
        # keeping that farmer over recruitment.
        meals_soon = sum(1 for v in all_villagers if v.steps_since_meal >= 3)
        meal_reserve = max(2, meals_soon)
        farmers_in_village = [v for v in available if v.role == "Farmer"]

        # Spawn at most one warrior per step. Spawn assignments need two
        # villagers; they are chosen from farmers only if at least one other
        # farmer remains available to work.
        if (
            dragon_hp > 0
            and wheat_after_meals >= 12 + meal_reserve
            and len(available) >= 2
        ):
            spawn_pair = []
            if len(farmers_in_village) >= 3:
                spawn_pair = farmers_in_village[:2]
            elif farmer_count > 1 and len(farmers_in_village) >= 2:
                spawn_pair = farmers_in_village[:2]

            if len(spawn_pair) == 2:
                for villager in spawn_pair:
                    assignments[id(villager)] = "spawn warrior"

        available = [v for v in available if id(v) not in assignments]

        # Keep one farmer working, unless there are no farmers left in the
        # Village. Warriors and surplus farmers head to the Cave immediately.
        farm_worker_needed = 1
        for villager in available:
            remaining_farmers = sum(
                1
                for v in available
                if v.role == "Farmer" and id(v) not in assignments
            )

            if villager.role == "Farmer" and remaining_farmers <= farm_worker_needed:
                group = "farm"
            else:
                group = "cave"

            assignments[id(villager)] = group

        # Explicitly assign every component, including anyone not otherwise
        # handled by the decisions above.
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