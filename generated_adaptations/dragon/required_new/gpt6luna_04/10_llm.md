The earlier versions could divert too many villagers from farming or delay building a fighting force, leaving too little damage output to kill the Dragon before the deadline. This version keeps farmers farming in the normal case, recruits warriors from surplus wheat, and sends healthy warriors to the Cave promptly. It prioritizes meals when they are due and rotates Cave villagers back early enough to eat safely. In the closing fight, it commits the remaining farmers as well.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Return from the Cave at age 4: travel raises the meal age, so the
    # villager can eat in the Village before reaching the starvation limit.
    RETURN_AGE = 4
    EAT_AGE = 4
    WARRIOR_TARGET = 8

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

        # Feed those who need a meal first. Do not request meals the farm
        # cannot currently pay for.
        due = sorted(
            (v for v in components if v.steps_since_meal >= self.EAT_AGE),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        for villager in due[:wheat]:
            assignments[id(villager)] = "eat"

        meals = sum(1 for v in due if id(v) in assignments)
        available = [v for v in components if id(v) not in assignments]
        wheat_after_meals = wheat - meals

        warrior_count = sum(1 for v in villagers if v.role == "Warrior")
        meals_soon = sum(1 for v in villagers if v.steps_since_meal >= 3)

        # Build the warrior force early, but keep enough wheat for meals due
        # shortly. Spawn groups require two villagers.
        if (
            dragon_hp > 0
            and warrior_count < self.WARRIOR_TARGET
            and wheat_after_meals >= 12 + meals_soon
            and len(available) >= 3
        ):
            farmers = [v for v in available if v.role == "Farmer"]
            warriors = [v for v in available if v.role == "Warrior"]
            # Prefer farmers for spawning, but don't take the last farmer away
            # from the workforce if a pair of warriors is available.
            if len(farmers) >= 3:
                pair = farmers[:2]
            else:
                pair = (warriors + farmers)[:2]
            if len(pair) == 2:
                for villager in pair:
                    assignments[id(villager)] = "spawn warrior"

        available = [v for v in available if id(v) not in assignments]

        cave_attackers = sum(
            1
            for v in villagers
            if v.location == "Cave"
            and v.hp > 0
            and v.steps_since_meal < self.RETURN_AGE
        )

        for villager in available:
            if villager.role == "Warrior":
                # Warriors are the primary damage source: send them to fight.
                group = "cave"
            elif dragon_hp <= 25:
                # Commit the farming workforce to finish a weakened Dragon.
                group = "cave"
            elif cave_attackers == 0:
                # A farmer can at least prevent a no-attack regeneration step
                # while warriors are being recruited or returning to eat.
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
            if villager.steps_since_meal >= self.RETURN_AGE or villager.hp <= 1:
                group = "village"
            else:
                group = "attack"

            if group in valid_groups:
                environment.assign_group(villager, group)
```