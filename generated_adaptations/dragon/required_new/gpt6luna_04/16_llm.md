The previous policies either kept too many villagers farming or stopped committing farmers to the fight until the Dragon was nearly dead. This version sends every available healthy villager to attack except the minimum needed to keep food production going, and uses surplus wheat to spawn warriors. It prioritizes due meals and rotates Cave villagers back early enough to eat in the Village.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    RETURN_AGE = 4
    EAT_AGE = 4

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

        # Feed villagers before assigning them to any other action. Never
        # request more meals than the current wheat stock can pay for.
        due = sorted(
            (v for v in components if v.steps_since_meal >= self.EAT_AGE),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        for villager in due[:wheat]:
            assignments[id(villager)] = "eat"

        meals = sum(1 for v in due if id(v) in assignments)
        wheat_left = wheat - meals
        available = [v for v in components if id(v) not in assignments]

        population = len(villagers)
        farmer_count = sum(1 for v in villagers if v.role == "Farmer")
        warrior_count = sum(1 for v in villagers if v.role == "Warrior")

        # One farmer can feed roughly 25 villagers at the stated production
        # and meal rates. Keep an extra farmer working when wheat is low.
        farmers_needed = max(1, (population + 24) // 25)
        if wheat_left < 8:
            farmers_needed += 1

        # Keep food for meals likely to become due soon before spending wheat
        # on recruitment.
        meals_soon = sum(1 for v in villagers if v.steps_since_meal >= 3)
        reserve = max(2, min(population, meals_soon))

        # Recruit warriors from villagers beyond the farming requirement.
        # Prefer villagers already of warrior role, so farmers can remain on
        # the farm when the workforce is small.
        if dragon_hp > 0 and wheat_left >= 12 + reserve:
            farmers_here = [v for v in available if v.role == "Farmer"]
            warriors_here = [v for v in available if v.role == "Warrior"]
            farmer_slots = max(0, len(farmers_here) - farmers_needed)
            candidates = warriors_here + farmers_here[:farmer_slots]

            # Spawn one warrior per available pair and affordable 12-wheat
            # cost, retaining the meal reserve.
            spawn_count = min(
                len(candidates) // 2,
                (wheat_left - reserve) // 12,
            )
            for villager in candidates[: 2 * spawn_count]:
                assignments[id(villager)] = "spawn warrior"

        available = [v for v in available if id(v) not in assignments]

        # Determine the number of farmers still able to work after meals and
        # spawns; remaining healthy villagers can join the Cave attack.
        farm_workers = sum(
            1
            for v in villagers
            if v.location == "Village"
            and v.role == "Farmer"
            and id(v) not in assignments
        )

        for villager in available:
            if villager.role == "Farmer" and farm_workers < farmers_needed:
                group = "farm"
                farm_workers += 1
            else:
                # Warriors and surplus farmers should contribute damage now,
                # rather than waiting for the Dragon to become weak.
                group = "cave"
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