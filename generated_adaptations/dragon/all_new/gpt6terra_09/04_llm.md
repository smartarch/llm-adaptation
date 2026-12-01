I removed the finishing-blow exception: villagers now always leave the Cave after four steps without food. I also lowered the initial attack threshold from five warriors to four to try to shorten games, though the effect on win rate and speed needs simulation testing. The food reserve and feeding priorities remain in place.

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
            or warrior_count >= 4
            or (step >= 9 and warrior_count >= 3)
            or (step >= 15 and warrior_count >= 1)
        ):
            self.attacking = True

        assignments = [None] * len(villagers)
        available_wheat = wheat

        # Feed villagers who would otherwise reach six consecutive steps
        # without a meal.
        urgent = sorted(
            range(len(villagers)),
            key=lambda i: (-villagers[i].steps_since_meal, villagers[i].hp),
        )
        for i in urgent:
            v = villagers[i]
            if v.steps_since_meal >= 5 and available_wheat >= 1:
                assignments[i] = "eat"
                available_wheat -= 1

        # Feed prospective attackers before departure so they have time
        # to fight and return before their next meal is due.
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

        # Reserve food for upcoming meals, including returning villagers.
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

        # Build a small farming base, then spawn warriors while there is
        # enough wheat left for the food reserve.
        if step < 21:
            spawn_farmer = len(farmers) < 2
            cost = 10 if spawn_farmer else 12
            spawn_group = "spawn farmer" if spawn_farmer else "spawn warrior"

            candidates = [
                i for i, v in enumerate(villagers)
                if assignments[i] is None and v.steps_since_meal < 5
            ]
            if self.attacking:
                candidates.sort(
                    key=lambda i: (
                        villagers[i].role != "Farmer",
                        -villagers[i].steps_since_meal,
                    )
                )
            else:
                candidates.sort(
                    key=lambda i: (
                        villagers[i].role != "Warrior",
                        -villagers[i].steps_since_meal,
                    )
                )

            if (
                len(candidates) >= 2
                and available_wheat >= cost + reserve
                and (spawn_farmer or warrior_count < 8)
            ):
                pair = candidates[:2]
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
        for villager in components:
            # Moving takes one step; leave at four so the villager can
            # eat on the following step, even if the Dragon is nearly dead.
            if villager.steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"
            environment.assign_group(villager, group)
```