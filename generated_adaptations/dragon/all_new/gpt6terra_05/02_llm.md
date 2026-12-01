The strategy builds an economy and warriors, then launches an attack once the force is large enough; it lowers that threshold as the deadline approaches. Warriors return from the Cave in time to eat, while farmers generally stay behind to produce food and replacements. Every villager is explicitly assigned on every call.

This is a heuristic, not a guarantee: if there is insufficient wheat or too little time, feeding everyone or winning may be impossible. It assumes `steps_since_meal` is observed at the start of each step.

```py
import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        everyone = warriors + farmers

        wheat = max(0, int(environment.farm.wheat))
        dragon_hp = max(0, environment.dragon.hp)

        # A well-fed warrior can normally attack for about three steps
        # before needing to return, allowing for some combat losses.
        desired_force = max(1, min(12, math.ceil(dragon_hp / 8)))
        if step >= 22:
            launch_threshold = 1
        elif step >= 18:
            launch_threshold = min(desired_force, 4)
        elif step >= 14:
            launch_threshold = min(desired_force, 7)
        elif step >= 10:
            launch_threshold = min(desired_force, 9)
        else:
            launch_threshold = desired_force

        cave_force = sum(1 for w in warriors if w.location == "Cave")
        launch = (
            len(warriors) >= launch_threshold
            or cave_force > 0
            or step >= 22
        )

        # Defaults also explicitly reassign villagers who keep farming.
        assignments = ["farm"] * len(villagers)
        available = set(range(len(villagers)))
        meals_assigned = 0

        # Feed villagers who must eat now first. If wheat is insufficient,
        # preserve the most urgent cases and let others farm.
        urgent = sorted(
            (i for i in available if villagers[i].steps_since_meal >= 5),
            key=lambda i: (-villagers[i].steps_since_meal, villagers[i].hp),
        )
        for i in urgent:
            if wheat <= 0:
                break
            assignments[i] = "eat"
            available.remove(i)
            wheat -= 1
            meals_assigned += 1

        # Before departure, feed warriors who otherwise could not make
        # a useful Cave trip and return in time.
        if launch:
            prepare = sorted(
                (
                    i for i in available
                    if villagers[i].role == "Warrior"
                    and villagers[i].steps_since_meal >= 3
                ),
                key=lambda i: -villagers[i].steps_since_meal,
            )
            for i in prepare:
                if wheat <= 0:
                    break
                assignments[i] = "eat"
                available.remove(i)
                wheat -= 1
                meals_assigned += 1

        # Move sufficiently fed warriors out. Late in the game, farmers
        # can join the attack too, rather than remain idle at the deadline.
        for i in list(available):
            villager = villagers[i]
            send_warrior = launch and villager.role == "Warrior"
            send_farmer = step >= 24 and villager.role == "Farmer"
            if (send_warrior or send_farmer) and villager.steps_since_meal <= 2:
                assignments[i] = "cave"
                available.remove(i)

        # Keep a food reserve for villagers likely to need a meal soon,
        # including those returning from the Cave.
        upcoming_meals = sum(
            1 for villager in everyone if villager.steps_since_meal >= 3
        )
        food_reserve = max(0, upcoming_meals - meals_assigned)

        def take_pair():
            # Prefer using warriors for spawning so farmers can produce
            # more wheat. Keep one farmer farming when possible.
            candidates = sorted(
                available,
                key=lambda i: (
                    villagers[i].role == "Farmer",
                    -villagers[i].hp,
                ),
            )
            if len(candidates) < 2:
                return None

            farming_candidates = [
                i for i in candidates if villagers[i].role == "Farmer"
            ]
            if farming_candidates and len(candidates) > 2:
                protected = farming_candidates[-1]
                candidates.remove(protected)

            return candidates[:2] if len(candidates) >= 2 else None

        # Add an early farmer if the economy is very small.
        if len(farmers) < 2 and step < 12 and wheat >= 10 + food_reserve:
            pair = take_pair()
            if pair is not None:
                for i in pair:
                    assignments[i] = "spawn farmer"
                    available.remove(i)
                wheat -= 10

        # Spawn reinforcements while they can still reach the fight.
        target_warriors = max(2, min(12, math.ceil(dragon_hp / 8) + 2))
        planned_warriors = len(warriors)
        while (
            step < 23
            and planned_warriors < target_warriors
            and wheat >= 12 + food_reserve
        ):
            pair = take_pair()
            if pair is None:
                break
            for i in pair:
                assignments[i] = "spawn warrior"
                available.remove(i)
            wheat -= 12
            planned_warriors += 1

        for villager, group in zip(villagers, assignments):
            environment.assign_group(villager, group)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Returning at 4 leaves the villager in the Village at 5,
            # where they can eat on the next step.
            if villager.steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"
            environment.assign_group(villager, group)
```