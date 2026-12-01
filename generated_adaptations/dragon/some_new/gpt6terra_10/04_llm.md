The failure came from the finishing-blow exception: it kept hungry villagers in the Cave when they needed to return. They now always return after four steps without a meal.

To try to shorten games, the assault begins with four warriors rather than five, and spare farmers can reinforce a nearly defeated Dragon. These timing changes are heuristic; their effect on win time needs simulation. Insufficient initial food can still make the feeding requirement impossible to guarantee.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        all_villagers = warriors + farmers
        dragon_hp = environment.dragon.hp
        remaining_wheat = max(0, environment.farm.wheat)

        cave_population = sum(
            v.location == "Cave" for v in all_villagers
        )
        assault = (
            len(warriors) >= 4
            or step >= 6
            or dragon_hp < 100
            or cave_population > 0
        )

        assignments = {}

        # Feed those closest to starvation first.
        hungry = sorted(
            villagers,
            key=lambda v: (v.steps_since_meal, -v.hp),
            reverse=True,
        )
        for v in hungry:
            if v.steps_since_meal >= 5 and remaining_wheat >= 1:
                assignments[id(v)] = "eat"
                remaining_wheat -= 1

        # Feed warriors before sending them on another trip.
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

            for v in villagers:
                if (
                    id(v) not in assignments
                    and v.role == "Warrior"
                    and v.steps_since_meal <= 1
                ):
                    assignments[id(v)] = "cave"

        # Reinforce late or when the Dragon is close to death, while keeping
        # at least one Village farmer for food production.
        if assault and (step >= 20 or (step >= 15 and dragon_hp <= 25)):
            available_farmers = [
                v for v in villagers
                if v.role == "Farmer"
                and id(v) not in assignments
                and v.steps_since_meal <= 1
            ]
            village_farmers = sum(v.role == "Farmer" for v in villagers)
            for v in available_farmers[:max(0, village_farmers - 1)]:
                assignments[id(v)] = "cave"

        # Spawn at most one villager per step, retaining a meal reserve.
        available = [v for v in villagers if id(v) not in assignments]
        if len(available) >= 2 and step < 24:
            spawn_group = None
            cost = 0

            if not farmers:
                spawn_group, cost = "spawn farmer", 10
            elif len(warriors) < 6:
                spawn_group, cost = "spawn warrior", 12

            reserve = max(
                3,
                sum(v.steps_since_meal >= 3 for v in all_villagers),
            )
            if spawn_group and remaining_wheat >= cost + reserve:
                # Prefer warriors as parents, keeping farmers producing.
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
        for v in components:
            # Travel takes a step, so leave at four to eat in time.
            group = "village" if v.steps_since_meal >= 4 else "attack"
            environment.assign_group(v, group)
```