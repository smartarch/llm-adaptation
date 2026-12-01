This revision feeds warriors before departure when they have missed two meals, giving them a longer attack window per trip. It also sends up to two farmers as reinforcements when the Dragon is nearly dead, while keeping a farmer at home and preserving a food reserve. The no-initial-warriors opening and mandatory return deadline are retained.

These changes are heuristics; their effect on average win time has not yet been measured.

```py
import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._need_initial_farmer = None
        self._farmer_spawn_assigned = False

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        all_villagers = list(environment.farmers) + list(environment.warriors)
        warriors = list(environment.warriors)
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        if self._need_initial_farmer is None:
            self._need_initial_farmer = not warriors

        assignments = ["farm"] * len(villagers)

        eating = set()
        for i, villager in enumerate(villagers):
            # Feed warriors before they depart if their trip would otherwise
            # provide only a short attack window.
            meal_limit = 2 if villager.role == "Warrior" else 5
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

        # Build food production in the no-initial-warriors opening.
        if (
            self._need_initial_farmer
            and not self._farmer_spawn_assigned
            and len(available) >= 2
            and remaining_wheat >= 10 + food_reserve
        ):
            for i in available[:2]:
                assignments[i] = "spawn farmer"
            available = available[2:]
            remaining_wheat -= 10
            self._farmer_spawn_assigned = True

        target_warriors = min(12, max(1, math.ceil(dragon_hp / 9)))
        warriors_needed = max(0, target_warriors - len(warriors))
        affordable_spawns = max(0, (remaining_wheat - food_reserve) // 12)
        spawn_count = min(warriors_needed, len(available) // 2, affordable_spawns)

        for i in available[: 2 * spawn_count]:
            assignments[i] = "spawn warrior"
        remaining_wheat -= 12 * spawn_count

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

        # Near the finish, fresh farmers can add damage if food production
        # is secure. Keep at least one farmer in the Village.
        cave_damage = sum(
            (3 if v.role == "Warrior" else 1)
            for v in all_villagers
            if v.location == "Cave" and v.steps_since_meal < 4
        )
        if (
            dragon_hp <= 12
            and cave_damage < dragon_hp
            and remaining_wheat >= 2 * len(all_villagers)
        ):
            candidates = [
                i for i, villager in enumerate(villagers)
                if villager.role == "Farmer"
                and assignments[i] == "farm"
                and villager.steps_since_meal <= 2
            ]
            candidates.sort(key=lambda i: villagers[i].steps_since_meal)
            reinforcement_count = min(2, len(candidates), max(0, village_farmers - 1))
            for i in candidates[:reinforcement_count]:
                assignments[i] = "cave"

        for villager, group in zip(villagers, assignments):
            environment.assign_group(villager, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Returning takes one step; the villager can then eat in time.
            group = "village" if villager.steps_since_meal >= 4 else "attack"
            environment.assign_group(villager, group)
```