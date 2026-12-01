The previous policy stopped spawning when it estimated the Dragon was nearly dead, which could leave too little damage to finish the fight. This version keeps spawning warriors whenever two villagers and surplus wheat are available, while maintaining food production and returning cave villagers early enough to eat. It assigns every villager on every call.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    @staticmethod
    def _is_warrior(v):
        return str(v.role).lower().startswith("warrior")

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        everyone = list(environment.warriors) + list(environment.farmers)
        wheat = max(0, int(environment.farm.wheat))

        assignments = {}
        used = set()

        def put(v, group):
            assignments[id(v)] = group
            used.add(id(v))

        # Eat before spending any wheat on spawns. A villager at four missed
        # steps is fed now, leaving margin for timing and travel.
        hungry = sorted(
            (v for v in villagers if v.steps_since_meal >= 4),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        meals = min(wheat, len(hungry))
        for v in hungry[:meals]:
            put(v, "eat")
        wheat_left = wheat - meals

        # Estimate near-term meals for a modest food reserve. Do not use this
        # reserve to defer urgently needed meals.
        near_meals = sum(
            1 for v in everyone
            if v.steps_since_meal >= 3 and v not in hungry[:meals]
        )
        reserve = min(max(2, near_meals), max(2, len(everyone)))

        # Keep food coming when stocks are low. Prefer farmers, and keep the
        # farming commitment small so the rest can fight or spawn.
        farmers_here = [
            v for v in villagers
            if id(v) not in used
            and not self._is_warrior(v)
            and v.steps_since_meal < 4
        ]
        food_target = 12 + reserve
        if wheat_left < food_target and farmers_here:
            put(farmers_here[0], "farm")
        elif wheat_left < 5:
            available_workers = [
                v for v in villagers
                if id(v) not in used and v.steps_since_meal < 4
            ]
            if available_workers:
                put(available_workers[0], "farm")

        # Spend only wheat above the food reserve. Do not stop spawning just
        # because the Dragon has low HP: enough damage must still land to kill it.
        spawn_candidates = [
            v for v in villagers
            if id(v) not in used and v.steps_since_meal < 4
        ]
        spendable = max(0, wheat_left - reserve)
        pairs = min(spendable // 12, len(spawn_candidates) // 2)

        # If there are no warriors yet, use an affordable pair promptly.
        warrior_count = sum(1 for v in everyone if self._is_warrior(v))
        if warrior_count == 0 and len(spawn_candidates) >= 2 and wheat_left >= 12:
            pairs = max(pairs, 1)
            pairs = min(pairs, len(spawn_candidates) // 2)

        for v in spawn_candidates[: 2 * pairs]:
            put(v, "spawn warrior")

        # Send the rest to attack, except villagers who are close to needing
        # food; they remain in the Village to work and can eat next turn.
        for v in villagers:
            if id(v) in used:
                continue
            if v.steps_since_meal >= 3:
                put(v, "farm")
            else:
                put(v, "cave")

        for v in villagers:
            environment.assign_group(v, assignments[id(v)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for v in components:
            # Returning at three missed steps allows for the travel step and
            # a meal in the Village before starvation.
            if v.steps_since_meal >= 3:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")
```