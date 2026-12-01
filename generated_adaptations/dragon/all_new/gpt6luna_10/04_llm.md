The duplicate assignments came from assigning everyone to `"farm"` first and then overwriting selected assignments. The revised strategy chooses one final group per component before assigning it. It also sends Cave villagers back early enough to reach the Village and eat before starvation, prioritizes feeding, and spawns Farmers and Warriors when there is enough wheat left to preserve a meal reserve.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    @staticmethod
    def _hunger(villager):
        return int(getattr(villager, "steps_since_meal", 0))

    @staticmethod
    def _hp(villager):
        return int(getattr(villager, "hp", 1))

    @staticmethod
    def _role(villager):
        return str(getattr(villager, "role", ""))

    @staticmethod
    def _count(components):
        return len(list(components))

    def _assign_once(self, environment, components, choices):
        for villager in components:
            environment.assign_group(villager, choices[villager])

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        wheat = max(0, int(getattr(environment.farm, "wheat", 0)))
        all_villagers = list(getattr(environment, "farmers", [])) + list(
            getattr(environment, "warriors", [])
        )
        total_population = len(all_villagers)
        warrior_count = len(getattr(environment, "warriors", []))
        farmer_count = len(getattr(environment, "farmers", []))
        dragon_hp = int(getattr(environment.dragon, "hp", 100))

        choices = {}

        # Feed villagers before they reach six consecutive steps without a meal.
        hungry = sorted(
            (v for v in villagers if self._hunger(v) >= 5),
            key=self._hunger,
            reverse=True,
        )
        for villager in hungry[:wheat]:
            choices[villager] = "eat"

        remaining = [v for v in villagers if v not in choices]
        available_wheat = max(0, wheat - sum(1 for v in choices.values() if v == "eat"))

        # Keep enough food for at least one meal per living villager before
        # spending wheat on a spawn.
        meal_reserve = total_population

        # Spawn a Farmer early when the population is small, increasing the
        # future food supply. Require two Farmers who are not currently eating.
        farmers_available = [
            v for v in remaining
            if self._role(v) == "Farmer" and self._hunger(v) < 5
        ]
        if (
            total_population < 5
            and farmer_count < 5
            and available_wheat >= 10 + meal_reserve
            and len(farmers_available) >= 2
        ):
            for villager in farmers_available[:2]:
                choices[villager] = "spawn farmer"
            remaining = [v for v in remaining if v not in choices]
            available_wheat -= 10

        # If there are no Warriors, prioritize creating one as soon as two
        # villagers and sufficient reserve wheat are available.
        spawn_workers = sorted(
            remaining,
            key=lambda v: (
                self._role(v) != "Farmer",
                self._hunger(v),
            ),
        )
        if (
            warrior_count == 0
            and available_wheat >= 12 + meal_reserve
            and len(spawn_workers) >= 2
        ):
            for villager in spawn_workers[:2]:
                choices[villager] = "spawn warrior"
            remaining = [v for v in remaining if v not in choices]

        # Keep active Warriors moving toward the Cave, but do not send hungry
        # villagers away from the Village.
        late_push = step >= 20 or dragon_hp <= 20
        for villager in remaining:
            hunger = self._hunger(villager)
            hp = self._hp(villager)

            if self._role(villager) == "Warrior":
                if hp > 1 and hunger <= 1:
                    choices[villager] = "cave"
                else:
                    choices[villager] = "farm"
            elif late_push and hp > 1 and hunger <= 1:
                choices[villager] = "cave"
            else:
                choices[villager] = "farm"

        # Explicitly assign each component exactly once.
        for villager in villagers:
            if villager not in choices:
                choices[villager] = "farm"
        self._assign_once(environment, villagers, choices)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)
        dragon_hp = max(0, int(getattr(environment.dragon, "hp", 100)))

        healthy_attackers = [
            v for v in villagers
            if self._hp(v) > 0 and self._hunger(v) < 6
        ]
        potential_damage = sum(
            3 if self._role(v) == "Warrior" else 1
            for v in healthy_attackers
        )
        finishing_attack = dragon_hp <= potential_damage

        choices = {}
        for villager in villagers:
            hunger = self._hunger(villager)
            hp = self._hp(villager)

            # Leave at hunger 4: the trip to the Village and a meal there
            # happen before the villager reaches six steps without eating.
            if hunger >= 4:
                choices[villager] = "village"
            elif hp <= 1 and not finishing_attack:
                choices[villager] = "village"
            else:
                # Keep attacking rather than allowing Dragon regeneration.
                choices[villager] = "attack"

        self._assign_once(environment, villagers, choices)
```