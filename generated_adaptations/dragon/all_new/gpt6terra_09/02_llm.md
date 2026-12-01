The strategy builds an economy and a warrior force, then sends warriors in waves. Warriors return from the Cave in time to eat before their sixth consecutive step without a meal; cave villagers make an exception when their combined damage can finish the Dragon immediately. Farmers stay back to produce wheat and spawn reinforcements, joining a late-game push if necessary.

This is a heuristic: food shortages, initial conditions, or Dragon attacks can make a win—or timely feeding—impossible.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.attacking = False

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        wheat = environment.farm.wheat

        warrior_count = len(warriors)
        if (
            environment.dragon.hp < 100
            or any(w.location == "Cave" for w in warriors)
            or warrior_count >= 5
            or (step >= 9 and warrior_count >= 3)
            or (step >= 15 and warrior_count >= 1)
        ):
            self.attacking = True

        # Work with indices: components need not be hashable.
        assignments = [None] * len(villagers)
        available_wheat = wheat

        # Feed villagers who would otherwise starve this step.
        urgent = sorted(
            range(len(villagers)),
            key=lambda i: (-villagers[i].steps_since_meal, villagers[i].hp),
        )
        for i in urgent:
            v = villagers[i]
            if v.steps_since_meal >= 5 and available_wheat >= 1:
                assignments[i] = "eat"
                available_wheat -= 1

        # Feed prospective attackers before departure when their remaining
        # fed time would give them only a short attack window.
        for i in urgent:
            v = villagers[i]
            going_to_fight = (
                (self.attacking and v.role == "Warrior")
                or step >= 25
            )
            if (
                assignments[i] is None
                and going_to_fight
                and v.steps_since_meal >= 2
                and available_wheat >= 1
            ):
                assignments[i] = "eat"
                available_wheat -= 1

        # Keep a food reserve for villagers who may need to eat next step,
        # including those returning from the Cave.
        reserve = 2
        reserve += sum(
            1
            for i, v in enumerate(villagers)
            if assignments[i] != "eat" and v.steps_since_meal >= 4
        )
        reserve += sum(
            1
            for v in warriors + farmers
            if v.location == "Cave" and v.steps_since_meal >= 3
        )

        # Spawn a second farmer if the economy is very small; otherwise
        # produce warriors. Stop investing late in the game.
        if step < 21:
            spawn_farmer = len(farmers) < 2
            cost = 10 if spawn_farmer else 12
            spawn_group = "spawn farmer" if spawn_farmer else "spawn warrior"

            candidates = [
                i for i, v in enumerate(villagers)
                if assignments[i] is None and v.steps_since_meal < 5
            ]
            if self.attacking:
                # Preserve warriors for combat once the attack has begun.
                candidates.sort(
                    key=lambda i: (
                        villagers[i].role != "Farmer",
                        -villagers[i].steps_since_meal,
                    )
                )
            else:
                # Before the attack, keep productive farmers farming.
                candidates.sort(
                    key=lambda i: (
                        villagers[i].role != "Warrior",
                        -villagers[i].steps_since_meal,
                    )
                )

            # One pair per step leaves other villagers free to farm or fight.
            if (
                len(candidates) >= 2
                and available_wheat >= cost + reserve
                and (spawn_farmer or warrior_count < 8)
            ):
                pair = candidates[:2]
                # Avoid holding back two attackers merely to spawn another.
                if not (
                    self.attacking
                    and all(villagers[i].role == "Warrior" for i in pair)
                ):
                    for i in pair:
                        assignments[i] = spawn_group
                    available_wheat -= cost

        for i, v in enumerate(villagers):
            if assignments[i] is None:
                if (
                    self.attacking
                    and v.role == "Warrior"
                    and v.steps_since_meal <= 2
                ):
                    assignments[i] = "cave"
                elif step >= 25 and v.steps_since_meal <= 2:
                    assignments[i] = "cave"
                else:
                    assignments[i] = "farm"

            environment.assign_group(v, assignments[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)

        # At age 4, attacking once more is safe only if it ends the fight:
        # otherwise the villager cannot return and eat before starving.
        finishing_damage = sum(
            3 if v.role == "Warrior" else 1
            for v in villagers
            if v.steps_since_meal <= 4
        )
        can_finish = finishing_damage >= environment.dragon.hp

        for v in villagers:
            if v.steps_since_meal >= 5:
                group = "village"
            elif v.steps_since_meal >= 4 and not can_finish:
                group = "village"
            else:
                group = "attack"
            environment.assign_group(v, group)
```