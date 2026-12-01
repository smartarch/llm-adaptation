The strategy prioritizes feeding villagers before they reach six steps without a meal, and sends cave villagers back early enough to eat in the Village. It keeps at least one farmer working when possible, uses surplus villagers to spawn Warriors when wheat and time allow, and sends available Warriors to attack. Cave villagers with very low HP retreat unless their damage could finish the Dragon immediately.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    MEAL_RETURN_THRESHOLD = 4
    MEAL_IN_VILLAGE_THRESHOLD = 4

    @staticmethod
    def _role(component):
        return getattr(component, "role", "")

    @staticmethod
    def _meal_age(component):
        return getattr(component, "steps_since_meal", 0)

    @staticmethod
    def _hp(component):
        return getattr(component, "hp", 0)

    @staticmethod
    def _damage(component):
        return 3 if getattr(component, "role", "") == "Warrior" else 1

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        wheat = getattr(environment.farm, "wheat", 0)
        dragon_hp = getattr(environment.dragon, "hp", 100)

        # Feed first, while there is still a margin before starvation.
        eaters = [
            villager for villager in villagers
            if self._meal_age(villager) >= self.MEAL_IN_VILLAGE_THRESHOLD
        ]
        for villager in eaters:
            environment.assign_group(villager, "eat")

        available = [v for v in villagers if v not in eaters]

        # Keep a small farming workforce, increasing it when wheat is low.
        farm_target = 2 if wheat < 12 + len(eaters) else 1
        farmers = [v for v in available if self._role(v) == "Farmer"]
        reserved_farmers = farmers[:farm_target]

        # Spawn a Warrior early when there is enough wheat and two villagers
        # beyond the minimum farming workforce.
        spawn_pair = []
        if dragon_hp > 30 and wheat - len(eaters) >= 12:
            non_farm_candidates = [v for v in available if v not in reserved_farmers]
            # Prefer using Farmers for spawning so Warriors can get to the Cave.
            non_farm_candidates.sort(
                key=lambda v: (self._role(v) != "Farmer", self._meal_age(v))
            )
            if len(non_farm_candidates) >= 2:
                spawn_pair = non_farm_candidates[:2]

        for villager in spawn_pair:
            environment.assign_group(villager, "spawn warrior")

        for villager in reserved_farmers:
            environment.assign_group(villager, "farm")

        assigned = set(eaters) | set(spawn_pair) | set(reserved_farmers)
        for villager in available:
            if villager not in assigned:
                environment.assign_group(villager, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)
        dragon_hp = getattr(environment.dragon, "hp", 100)

        # If this group can kill the Dragon now, prioritize the finishing attack.
        lethal_damage = sum(
            self._damage(v)
            for v in villagers
            if self._hp(v) > 0 and self._meal_age(v) < 6
        )
        can_finish_now = dragon_hp <= lethal_damage

        for villager in villagers:
            age = self._meal_age(villager)
            hp = self._hp(villager)

            if age >= 6:
                # Starving villagers cannot contribute damage; send them to eat.
                group = "village"
            elif not can_finish_now and (
                age >= self.MEAL_RETURN_THRESHOLD or hp <= 1
            ):
                # Return with time to reach the Village and eat safely.
                group = "village"
            else:
                group = "attack"

            environment.assign_group(villager, group)
```