The main fixes are to never assign `eat` without available wheat, reserve food for villagers whose meals are imminent before spawning, and send Cave villagers back early enough to travel and eat before starvation. Healthy warriors are sent to attack as soon as possible; farmers keep the food supply going until the Dragon is weak or the Cave needs an attacker.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # A villager returning from the Cave needs a step to travel, so begin
    # the return at age 3 and eat in the Village before reaching age 6.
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
        villagers = self._all_villagers(environment)
        wheat = max(0, environment.farm.wheat)
        dragon_hp = environment.dragon.hp

        assignments = {}
        # Eat only when wheat is actually available. Prioritize those closest
        # to starvation if not everyone can eat this step.
        eaters = sorted(
            (
                v for v in components
                if v.steps_since_meal >= self.VILLAGE_EAT_AGE
            ),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        for villager in eaters[:wheat]:
            assignments[id(villager)] = "eat"

        wheat_after_meals = wheat - sum(
            1 for v in eaters if id(v) in assignments
        )

        # Keep a small reserve for meals due soon, including villagers
        # approaching the Cave-to-Village return point.
        imminent_meals = sum(
            1 for v in villagers if v.steps_since_meal >= 3
        )
        food_reserve = min(imminent_meals, max(1, len(villagers) // 2))

        available = [v for v in components if id(v) not in assignments]

        # Spawn a warrior only from genuine surplus wheat, and leave villagers
        # free to farm rather than spending the entire workforce on spawning.
        spawn_pair = []
        if (
            dragon_hp > 8
            and wheat_after_meals >= 12 + food_reserve
            and len(available) >= 3
        ):
            farmers = [v for v in available if v.role == "Farmer"]
            others = [v for v in available if v.role != "Farmer"]
            candidates = farmers + others
            if len(candidates) >= 3:
                spawn_pair = candidates[:2]

        for villager in spawn_pair:
            assignments[id(villager)] = "spawn warrior"

        available = [v for v in available if id(v) not in assignments]

        cave_attackers = sum(
            1
            for v in villagers
            if v.location == "Cave"
            and v.hp > 0
            and v.steps_since_meal < self.CAVE_RETURN_AGE
        )
        farmers_left = sum(1 for v in available if v.role == "Farmer")

        # If the Cave has no attacker, send a villager there; otherwise keep
        # farmers working until there is a comfortable food buffer or the
        # Dragon is nearly dead.
        send_farmer = (
            cave_attackers == 0
            or dragon_hp <= 25
            or wheat_after_meals > food_reserve + 5
        )

        for villager in available:
            if villager.role == "Warrior":
                group = "cave"
            elif send_farmer and (farmers_left > 1 or dragon_hp <= 25):
                group = "cave"
                farmers_left -= 1
                cave_attackers += 1
                send_farmer = cave_attackers == 0
            else:
                group = "farm"
            assignments[id(villager)] = group

        # Explicitly assign every component on every call.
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