The main problem was that the previous strategy only spawned Warriors when there were none, so the attack force never grew enough to reliably kill the Dragon. This version continues spawning Warriors toward a larger force whenever wheat allows, while leaving at least one Farmer working. It keeps Farmers in the Village, feeds villagers before they reach the starvation threshold, and keeps Cave villagers attacking unless they need to return to eat. Each component receives exactly one assignment per call.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    WARRIOR_TARGET = 12

    @staticmethod
    def _hunger(villager):
        return int(getattr(villager, "steps_since_meal", 0))

    @staticmethod
    def _role(villager):
        return str(getattr(villager, "role", ""))

    @staticmethod
    def _assign_choices(environment, villagers, choices):
        for villager in villagers:
            environment.assign_group(villager, choices[id(villager)])

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        wheat = max(0, int(getattr(environment.farm, "wheat", 0)))
        all_farmers = list(getattr(environment, "farmers", []))
        all_warriors = list(getattr(environment, "warriors", []))
        population = len(all_farmers) + len(all_warriors)
        warrior_count = len(all_warriors)

        # Decide each villager's assignment once; villagers not otherwise
        # selected remain on the farm.
        choices = {id(v): "farm" for v in villagers}

        # Eat first when wheat is available. Eating at hunger 5 resets hunger
        # before the villager reaches the six-step starvation threshold.
        hungry = sorted(
            (v for v in villagers if self._hunger(v) >= 5),
            key=self._hunger,
            reverse=True,
        )
        eaters = hungry[:wheat]
        for villager in eaters:
            choices[id(villager)] = "eat"

        wheat_after_meals = max(0, wheat - len(eaters))
        available_farmers = [
            v for v in villagers
            if self._role(v) == "Farmer"
            and choices[id(v)] == "farm"
            and self._hunger(v) < 5
        ]

        # Spawn Warriors in pairs, retaining enough wheat for a meal reserve
        # for the current population and future meals for the new arrivals.
        # Keep at least one Farmer farming whenever possible.
        farmers_to_spare = max(0, len(available_farmers) - 1)
        spawn_pairs = min(
            farmers_to_spare // 2,
            max(0, self.WARRIOR_TARGET - warrior_count),
            max(0, (wheat_after_meals - population) // 13),
        )

        assigned_to_spawn = 0
        for villager in available_farmers:
            if assigned_to_spawn >= 2 * spawn_pairs:
                break
            choices[id(villager)] = "spawn warrior"
            assigned_to_spawn += 1

        # Warriors in the Village should head to the Cave when fed. Farmers
        # remain in the Village to keep producing wheat.
        for villager in villagers:
            if (
                self._role(villager) == "Warrior"
                and choices[id(villager)] == "farm"
                and self._hunger(villager) <= 1
            ):
                choices[id(villager)] = "cave"

        self._assign_choices(environment, villagers, choices)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)
        choices = {}

        for villager in villagers:
            # Start the trip back at hunger 4, so the villager can reach the
            # Village and eat before reaching six consecutive steps without
            # a meal.
            if self._hunger(villager) >= 4:
                choices[id(villager)] = "village"
            else:
                # Keep pressure on the Dragon; even a low-HP villager can
                # contribute damage, and stopping attacks allows regeneration.
                choices[id(villager)] = "attack"

        self._assign_choices(environment, villagers, choices)
```