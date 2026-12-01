**Strategy:** Keep villagers fed before they reach six missed meals. Use village production to recruit warriors early, then send fed warriors to attack and rotate them back for meals. Near the deadline, send farmers as reinforcements. Cave villagers normally return after three missed meals, leaving time to travel and eat; they can attack one extra step if that would immediately kill the Dragon.

This is a heuristic: the starvation requirement cannot be guaranteed from an already-unsustainable state, such as insufficient wheat for villagers who must eat immediately.

```py
from math import ceil

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        actions = ["farm"] * len(villagers)
        available = set(range(len(villagers)))
        wheat = environment.farm.wheat

        # Feed villagers before their sixth consecutive missed meal.
        for i in sorted(
            available,
            key=lambda j: villagers[j].steps_since_meal,
            reverse=True,
        ):
            if villagers[i].steps_since_meal >= 4 and wheat >= 1:
                actions[i] = "eat"
                available.remove(i)
                wheat -= 1

        all_villagers = list(environment.farmers) + list(environment.warriors)
        warrior_count = len(environment.warriors)
        target_warriors = max(5, min(10, ceil(environment.dragon.hp / 10)))

        # Keep some wheat for subsequent meals. Limit recruitment to two
        # warriors per step so farming and deployment can continue.
        meal_reserve = max(2, ceil(len(all_villagers) / 2))
        if step < 21:
            for _ in range(2):
                if warrior_count >= target_warriors or wheat < 12 + meal_reserve:
                    break

                # Farmers are generally better used for spawning than
                # warriors, who can instead be sent to attack.
                candidates = sorted(
                    available,
                    key=lambda j: (
                        villagers[j].role != "Farmer",
                        villagers[j].steps_since_meal,
                    ),
                )
                if len(candidates) < 2:
                    break

                for i in candidates[:2]:
                    actions[i] = "spawn warrior"
                    available.remove(i)
                wheat -= 12
                warrior_count += 1

        # Deploy warriors with enough food time for the outward journey,
        # attacks, and the return journey. Feed older warriors first.
        for i in sorted(available, key=lambda j: villagers[j].steps_since_meal):
            if villagers[i].role != "Warrior":
                continue
            if villagers[i].steps_since_meal <= 1:
                actions[i] = "cave"
            elif wheat >= 1:
                actions[i] = "eat"
                wheat -= 1

        # In the endgame, send extra farmers as reinforcements while
        # retaining one village farmer to produce food.
        if step >= 24:
            farmers = [
                i for i in available
                if villagers[i].role == "Farmer" and actions[i] == "farm"
            ]
            farmers.sort(key=lambda i: villagers[i].steps_since_meal)
            for i in farmers[:-1]:
                if villagers[i].steps_since_meal <= 1:
                    actions[i] = "cave"
                elif wheat >= 1:
                    actions[i] = "eat"
                    wheat -= 1

        for villager, action in zip(villagers, actions):
            environment.assign_group(villager, action)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)

        # Villagers at three missed meals may attack once more if the
        # combined damage would kill the Dragon immediately.
        possible_damage = sum(
            3 if villager.role == "Warrior" else 1
            for villager in villagers
            if villager.steps_since_meal <= 3
        )
        immediate_kill = possible_damage >= environment.dragon.hp

        for villager in villagers:
            hunger = villager.steps_since_meal
            if hunger <= 2 or (hunger == 3 and immediate_kill):
                action = "attack"
            else:
                action = "village"
            environment.assign_group(villager, action)
```