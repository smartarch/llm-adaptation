The failing tests came from allowing a potential finishing attack to override the return-to-Village deadline. Villagers now always return when they reach four steps without a meal.

To speed up the attack, the strategy allows a larger warrior force and can spawn multiple warriors in one step when villagers and wheat are available. These performance changes have not been re-evaluated in the simulation.

```py
import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        all_villagers = list(environment.farmers) + list(environment.warriors)
        warriors = list(environment.warriors)
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        assignments = ["farm"] * len(villagers)

        # Feed warriors early enough for a useful trip to the Cave.
        eating = set()
        for i, villager in enumerate(villagers):
            meal_limit = 3 if villager.role == "Warrior" else 5
            if villager.steps_since_meal >= meal_limit:
                assignments[i] = "eat"
                eating.add(i)

        remaining_wheat = max(0, wheat - len(eating))
        food_reserve = max(0, len(all_villagers) - len(eating))

        available = [i for i in range(len(villagers)) if i not in eating]
        available.sort(
            key=lambda i: (
                villagers[i].role != "Farmer",
                villagers[i].steps_since_meal,
            )
        )

        # Permit a larger force than before, and use multiple spawn pairs
        # when there are enough villagers and wheat.
        target_warriors = min(12, max(1, math.ceil(dragon_hp / 9)))
        warriors_needed = max(0, target_warriors - len(warriors))
        affordable_spawns = max(0, (remaining_wheat - food_reserve) // 12)
        spawn_count = min(warriors_needed, len(available) // 2, affordable_spawns)

        for i in available[: 2 * spawn_count]:
            assignments[i] = "spawn warrior"

        # Keep enough villagers home to continue spawning when needed.
        village_farmers = sum(v.role == "Farmer" for v in villagers)
        home_warriors_needed = 0
        if warriors_needed > spawn_count and dragon_hp > 18:
            home_warriors_needed = max(0, 2 - village_farmers)

        warriors_already_home = sum(
            villagers[i].role == "Warrior" and assignments[i] != "farm"
            for i in range(len(villagers))
        )

        for i, villager in enumerate(villagers):
            if villager.role != "Warrior" or assignments[i] != "farm":
                continue
            if warriors_already_home < home_warriors_needed:
                warriors_already_home += 1
            else:
                assignments[i] = "cave"

        for villager, group in zip(villagers, assignments):
            environment.assign_group(villager, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Travel consumes one step, leaving the next step for eating.
            # This deadline also applies when an attack might kill the Dragon.
            if villager.steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"

            environment.assign_group(villager, group)
```