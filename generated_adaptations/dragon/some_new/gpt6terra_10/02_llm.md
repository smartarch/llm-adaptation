The strategy builds a small warrior force while farmers produce food, then sends fed warriors to attack. Cave villagers return early enough to eat before their sixth consecutive step without food. It reserves wheat for meals before spawning and reinforces the attack when possible.

This is a heuristic rather than a guaranteed win: starvation can already be unavoidable if the initial state has insufficient food or villagers are too far from the Village.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        dragon_hp = environment.dragon.hp
        wheat = max(0, environment.farm.wheat)

        cave_population = sum(
            v.location == "Cave" for v in warriors + farmers
        )
        assault = (
            len(warriors) >= 5
            or step >= 8
            or dragon_hp < 100
            or cave_population > 0
        )

        # Plan every assignment locally: component attributes do not change
        # when assign_group is called.
        assignments = {}
        remaining_wheat = wheat

        # Feed villagers who would otherwise reach six consecutive steps.
        # When food is insufficient, prioritize those who have waited longest.
        hungry = sorted(
            villagers,
            key=lambda v: (v.steps_since_meal, -v.hp),
            reverse=True,
        )
        for v in hungry:
            if v.steps_since_meal >= 5 and remaining_wheat >= 1:
                assignments[id(v)] = "eat"
                remaining_wheat -= 1

        # Feed prospective attackers early enough to allow a useful cave trip.
        if assault:
            for v in hungry:
                if (
                    id(v) not in assignments
                    and v.role == "Warrior"
                    and v.steps_since_meal >= 2
                    and remaining_wheat >= 1
                ):
                    assignments[id(v)] = "eat"
                    remaining_wheat -= 1

        # Send warriors only when they can attack and still return to eat.
        if assault:
            for v in villagers:
                if (
                    id(v) not in assignments
                    and v.role == "Warrior"
                    and v.steps_since_meal <= 1
                ):
                    assignments[id(v)] = "cave"

        # Late in the game, use extra farmers as reinforcements, but leave
        # one in the Village to produce food and reduce the risk of a wipe.
        if assault and step >= 20:
            available_farmers = [
                v for v in villagers
                if v.role == "Farmer"
                and id(v) not in assignments
                and v.steps_since_meal <= 1
            ]
            village_farmers = sum(v.role == "Farmer" for v in villagers)
            for v in available_farmers[:max(0, village_farmers - 1)]:
                assignments[id(v)] = "cave"

        # Spawn at most one villager per step. Keep a small food reserve;
        # meals already planned above have been deducted from the budget.
        available = [v for v in villagers if id(v) not in assignments]
        if len(available) >= 2 and step < 24:
            spawn_group = None
            cost = 0

            if not farmers:
                spawn_group, cost = "spawn farmer", 10
            elif len(warriors) < 6:
                spawn_group, cost = "spawn warrior", 12

            if spawn_group and remaining_wheat >= cost + 3:
                # Prefer low-output workers as parents.
                available.sort(
                    key=lambda v: (
                        v.role == "Farmer",
                        v.steps_since_meal,
                    )
                )
                for v in available[:2]:
                    assignments[id(v)] = spawn_group

        for v in villagers:
            environment.assign_group(v, assignments.get(id(v), "farm"))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)

        # Normally leave at age four: travel makes the age five, allowing
        # the villager to eat on the following Village step.
        # If the current cave force can kill the Dragon immediately, use
        # everyone who is still able to attack instead.
        possible_damage = sum(
            (3 if v.role == "Warrior" else 1)
            for v in villagers
            if v.steps_since_meal < 5
        )
        can_finish = possible_damage >= environment.dragon.hp

        for v in villagers:
            if v.steps_since_meal >= 4 and not (
                can_finish and v.steps_since_meal < 5
            ):
                group = "village"
            else:
                group = "attack"
            environment.assign_group(v, group)
```