The strategy keeps enough villagers in the Village to produce food and spawn warriors, while sending available warriors to attack in waves. Warriors return before they go six steps without food; villagers in the Village eat when due, or earlier if a warrior is about to depart. Spawning is limited by the Dragon’s remaining health and a food reserve.

Food shortages or villagers already close to starvation may make the meal requirement impossible; the strategy prioritizes feeding them in that case.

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

        # Start with a valid assignment for everyone.
        assignments = ["farm"] * len(villagers)

        # Village workers eat when due. Warriors eat earlier so that they
        # can make a useful Cave trip before having to return.
        eating = set()
        for i, villager in enumerate(villagers):
            meal_limit = 3 if villager.role == "Warrior" else 5
            if villager.steps_since_meal >= meal_limit:
                assignments[i] = "eat"
                eating.add(i)

        remaining_wheat = max(0, wheat - len(eating))
        available = [i for i in range(len(villagers)) if i not in eating]

        # A warrior can normally make several attacks during one fed trip.
        target_warriors = min(8, max(1, math.ceil(dragon_hp / 9)))
        need_warriors = len(warriors) < target_warriors

        # Reserve approximately one meal per villager before spending wheat
        # on a spawn. Villagers already assigned to eat are excluded.
        food_reserve = max(0, len(all_villagers) - len(eating))

        if (
            need_warriors
            and len(available) >= 2
            and remaining_wheat >= 12 + food_reserve
        ):
            # Prefer using farmers as the spawning pair, leaving warriors
            # free to travel to the Cave.
            spawn_pair = sorted(
                available,
                key=lambda i: (
                    villagers[i].role != "Farmer",
                    villagers[i].steps_since_meal,
                ),
            )[:2]
            for i in spawn_pair:
                assignments[i] = "spawn warrior"

        # Keep two villagers in the Village while further spawning is useful.
        # Villagers eating, farming, or spawning all count as staying home.
        village_farmers = sum(v.role == "Farmer" for v in villagers)
        home_warriors_needed = 0
        if need_warriors and dragon_hp > 18:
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
        villagers = list(components)

        # If the currently fed Cave force can finish the Dragon immediately,
        # use the whole force rather than sending anyone home first.
        potential_damage = sum(
            3 if villager.role == "Warrior" else 1
            for villager in villagers
            if villager.steps_since_meal < 5
        )
        can_finish = potential_damage >= environment.dragon.hp

        for villager in villagers:
            if villager.steps_since_meal >= 5:
                group = "village"
            elif villager.steps_since_meal >= 4 and not can_finish:
                # The trip home takes one step; eat on the following step.
                group = "village"
            else:
                group = "attack"

            environment.assign_group(villager, group)
```