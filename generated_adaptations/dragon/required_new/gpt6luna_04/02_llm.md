The strategy keeps healthy warriors attacking, while farmers sustain the food supply. Villagers leave the Cave early enough to travel back and eat before starvation; eating takes priority over spawning or traveling. When wheat is safely above a reserve, two villagers can spawn a warrior—or a farmer if the farming workforce is too small. Near the end of the fight, remaining healthy villagers are sent to help finish the Dragon. Every component is explicitly assigned on each call.

```py
import math
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    MEAL_THRESHOLD = 4
    SAFE_HP = 1

    @staticmethod
    def _role_count(environment, role):
        villagers = list(getattr(environment, "warriors", []) or [])
        villagers += list(getattr(environment, "farmers", []) or [])
        return sum(1 for villager in villagers if villager.role == role)

    def assign_in_village(self, components, environment, group_ids, step: int):
        valid_groups = set(group_ids)
        dragon_hp = environment.dragon.hp
        wheat = environment.farm.wheat
        components = list(components)

        # Reserve enough wheat for near-term meals before spending on spawns.
        population = len(getattr(environment, "warriors", []) or [])
        population += len(getattr(environment, "farmers", []) or [])
        food_reserve = max(3, math.ceil(population / 2))

        assignments = {}
        available = []
        for villager in components:
            if villager.steps_since_meal >= self.MEAL_THRESHOLD:
                assignments[id(villager)] = "eat"
            else:
                available.append(villager)

        # Spawn only when there is a food surplus and the fight is not nearly over.
        spawn_group = None
        if dragon_hp > 20 and wheat >= food_reserve:
            farmer_count = self._role_count(environment, "Farmer")
            farmer_target = max(2, math.ceil(population * 0.30))
            spawn_group = "spawn farmer" if farmer_count < farmer_target else "spawn warrior"

            # Prefer villagers who would otherwise farm; avoid assigning hungry villagers.
            candidates = sorted(
                available,
                key=lambda v: (
                    v.role != "Farmer",
                    v.steps_since_meal,
                ),
            )
            spawn_cost = 10 if spawn_group == "spawn farmer" else 12
            if wheat >= food_reserve + spawn_cost and len(candidates) >= 2:
                for villager in candidates[:2]:
                    assignments[id(villager)] = spawn_group

        # If nobody in the Cave can attack this step, send a farmer to prevent
        # the Dragon from getting an uninterrupted regeneration step.
        cave_attackers = 0
        for villager in (getattr(environment, "warriors", []) or []) + (
            getattr(environment, "farmers", []) or []
        ):
            if (
                villager.location == "Cave"
                and villager.hp > self.SAFE_HP
                and villager.steps_since_meal < self.MEAL_THRESHOLD
            ):
                cave_attackers += 1

        remaining = [
            v for v in available if id(v) not in assignments
        ]
        send_all_farmers = dragon_hp <= 20
        emergency_farmer = None
        if cave_attackers == 0 and remaining and not send_all_farmers:
            farmers = [v for v in remaining if v.role == "Farmer"]
            if farmers:
                emergency_farmer = max(
                    farmers,
                    key=lambda v: (v.hp, -v.steps_since_meal),
                )

        for villager in remaining:
            if villager.role == "Warrior":
                group = "cave"
            elif send_all_farmers or villager is emergency_farmer:
                group = "cave"
            else:
                group = "farm"
            assignments[id(villager)] = group

        for villager in components:
            group = assignments[id(villager)]
            if group in valid_groups:
                environment.assign_group(villager, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        valid_groups = set(group_ids)
        components = list(components)

        for villager in components:
            # Return with time to travel and eat before reaching the starvation limit.
            if (
                villager.steps_since_meal >= self.MEAL_THRESHOLD
                or villager.hp <= self.SAFE_HP
            ):
                group = "village"
            else:
                group = "attack"

            if group in valid_groups:
                environment.assign_group(villager, group)
```