The recent deployment changes haven’t moved the average, so I’d test faster recruitment: when wheat is plentiful, assign four available Farmers to spawn two Warriors in the same step. I’d also allow the anti-regeneration bridge trip earlier in the fight.

Both changes are untested. The four-Farmer opportunity may be rare, and earlier bridge trips trade sustained damage for continuity, so simulation is needed to measure the result.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        farmers = list(environment.farmers)
        warriors = list(environment.warriors)
        population = len(farmers) + len(warriors)
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        assignments = {}

        cave_villagers = [
            v for v in farmers + warriors if v.location == "Cave"
        ]
        cave_damage = sum(
            3 if v.role == "Warrior" else 1
            for v in cave_villagers
            if v.steps_since_meal <= 2
        )
        quick_trip = dragon_hp <= max(6, cave_damage + 3)

        # Replace attackers about to return with a short-trip Warrior.
        bridge_trip = (
            any(v.steps_since_meal == 3 for v in cave_villagers)
            and not any(v.steps_since_meal <= 2 for v in cave_villagers)
        )
        short_trip = quick_trip or bridge_trip

        urgent = sorted(
            (v for v in villagers if v.steps_since_meal >= 5),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        for villager in urgent:
            if wheat >= 1:
                assignments[id(villager)] = "eat"
                wheat -= 1

        for villager in villagers:
            if id(villager) in assignments or villager.role != "Warrior":
                continue
            needs_food = villager.steps_since_meal >= 2
            can_take_short_trip = (
                short_trip and villager.steps_since_meal == 2
            )
            if needs_food and not can_take_short_trip and wheat >= 1:
                assignments[id(villager)] = "eat"
                wheat -= 1

        available = [v for v in villagers if id(v) not in assignments]
        free_farmers = [v for v in available if v.role == "Farmer"]
        meal_reserve = population - len(assignments)
        spawn_group = None
        spawn_pair = []

        if len(free_farmers) >= 2 and population < 5:
            if wheat >= 12 + meal_reserve:
                spawn_group = "spawn warrior"
            elif wheat >= 10 + meal_reserve:
                spawn_group = "spawn farmer"
            if spawn_group:
                spawn_pair = sorted(
                    free_farmers, key=lambda v: -v.steps_since_meal
                )[:2]

        if (
            not spawn_group
            and len(free_farmers) >= 2
            and 5 <= len(warriors) < 7
            and dragon_hp > 12 * len(warriors)
            and wheat >= 12 + meal_reserve
        ):
            spawn_group = "spawn warrior"
            spawn_pair = sorted(
                free_farmers, key=lambda v: -v.steps_since_meal
            )[:2]

        if not spawn_group and len(available) >= 2 and dragon_hp > 0:
            reserve = sum(
                1 for v in available if v.steps_since_meal >= 4
            )
            reserve += sum(
                1 for v in cave_villagers if v.steps_since_meal >= 3
            )

            cost = 0
            if not farmers:
                spawn_group, cost = "spawn farmer", 10
            elif (
                len(farmers) == 1
                and 2 <= len(warriors) < 4
                and dragon_hp > 70
            ):
                spawn_group, cost = "spawn farmer", 10
            elif (
                len(warriors) < 5
                and (not warriors or dragon_hp > 6 * len(warriors))
            ):
                spawn_group, cost = "spawn warrior", 12

            if spawn_group and wheat - reserve >= cost:
                keeper = None
                if len(available) >= 3:
                    keeper = max(
                        available,
                        key=lambda v: (
                            v.role == "Farmer",
                            -v.steps_since_meal,
                        ),
                    )
                candidates = [v for v in available if v is not keeper]
                candidates.sort(
                    key=lambda v: (
                        v.role != "Farmer",
                        -v.steps_since_meal,
                    )
                )
                spawn_pair = candidates[:2]
            else:
                spawn_group = None

        if spawn_group:
            for villager in spawn_pair:
                assignments[id(villager)] = spawn_group
            wheat -= 12 if spawn_group == "spawn warrior" else 10

            # A group of four spawns two villagers in the same step.
            # Require a full meal reserve, including the second newborn.
            extra_farmers = [
                v for v in free_farmers if id(v) not in assignments
            ]
            if (
                spawn_group == "spawn warrior"
                and len(extra_farmers) >= 2
                and len(warriors) < 4
                and dragon_hp > 70
                and step <= 12
                and wheat >= 12 + meal_reserve + 2
            ):
                extra_farmers.sort(key=lambda v: -v.steps_since_meal)
                for villager in extra_farmers[:2]:
                    assignments[id(villager)] = "spawn warrior"
                wheat -= 12

        remaining = [v for v in villagers if id(v) not in assignments]
        keeper = None
        if remaining:
            keeper = max(
                remaining,
                key=lambda v: (v.role == "Farmer", -v.steps_since_meal),
            )

        mobilize_farmers = (
            population >= 5
            and len(warriors) >= 3
            and dragon_hp > 0
            and wheat >= 2 * population + 8
        )

        for villager in remaining:
            ready_warrior = (
                villager.role == "Warrior"
                and (
                    villager.steps_since_meal <= 1
                    or (
                        short_trip
                        and villager.steps_since_meal == 2
                    )
                )
            )
            can_leave_keeper = (
                villager is not keeper
                or (len(remaining) == 1 and farmers)
                or wheat >= 2 * population + 8
            )

            if ready_warrior and can_leave_keeper:
                assignments[id(villager)] = "cave"
            elif (
                mobilize_farmers
                and villager.role == "Farmer"
                and villager is not keeper
                and villager.hp > 1
            ):
                if villager.steps_since_meal <= 1:
                    assignments[id(villager)] = "cave"
                elif wheat > 2 * population:
                    assignments[id(villager)] = "eat"
                    wheat -= 1
                else:
                    assignments[id(villager)] = "farm"
            else:
                assignments[id(villager)] = "farm"

        for villager in villagers:
            environment.assign_group(villager, assignments[id(villager)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Return at 4 so the villager can eat on the following step.
            group = "village" if villager.steps_since_meal >= 4 else "attack"
            environment.assign_group(villager, group)
```