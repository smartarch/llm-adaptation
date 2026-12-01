The key constraint violation came from letting the “can finish” exception keep villagers in the Cave after four steps without a meal. The revised strategy makes returning at that age unconditional. It also limits Warrior spawning to cases where the existing army and Dragon’s remaining health justify the delay, while keeping a farmer working when possible and sending other available villagers to attack.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # A villager at age 4 in the Cave must start moving back now, so they can
    # eat in the Village before reaching the starvation limit.
    CAVE_RETURN_AGE = 4
    VILLAGE_EAT_AGE = 4

    @staticmethod
    def _age(villager):
        return getattr(villager, "steps_since_meal", 0)

    @staticmethod
    def _hp(villager):
        return getattr(villager, "hp", 0)

    @staticmethod
    def _role(villager):
        return getattr(villager, "role", "")

    @staticmethod
    def _damage(villager):
        return 3 if getattr(villager, "role", "") == "Warrior" else 1

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        wheat = getattr(environment.farm, "wheat", 0)
        dragon_hp = getattr(environment.dragon, "hp", 100)

        # Feed villagers before they are at risk of starvation.
        eaters = [
            v for v in villagers
            if self._age(v) >= self.VILLAGE_EAT_AGE
        ]
        for v in eaters:
            environment.assign_group(v, "eat")

        available = [v for v in villagers if v not in eaters]

        # Preserve farm production. Use a second farmer only when the food
        # supply is running low and one is available.
        farmers = [v for v in available if self._role(v) == "Farmer"]
        farm_target = 2 if wheat < 8 else 1
        farm_workers = farmers[:farm_target]

        # Spawn only while there is time for a new Warrior to contribute.
        # Keep this to one pair per step, and avoid tying up the whole village.
        warriors = list(getattr(environment, "warriors", []))
        warrior_count = len(warriors)
        desired_warriors = min(5, max(1, (dragon_hp + 19) // 20))
        spawn_pair = []

        if (
            dragon_hp > 15
            and warrior_count < desired_warriors
            and wheat - len(eaters) >= 12
        ):
            candidates = [v for v in available if v not in farm_workers]
            # Prefer assigning Farmers to spawning, preserving Warriors for combat.
            candidates.sort(
                key=lambda v: (
                    self._role(v) != "Farmer",
                    -self._age(v),
                )
            )
            if len(candidates) >= 2:
                spawn_pair = candidates[:2]

        for v in farm_workers:
            environment.assign_group(v, "farm")

        for v in spawn_pair:
            environment.assign_group(v, "spawn warrior")

        assigned = eaters + farm_workers + spawn_pair
        for v in available:
            if v not in assigned:
                environment.assign_group(v, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_hp = getattr(environment.dragon, "hp", 100)

        for villager in components:
            age = self._age(villager)
            hp = self._hp(villager)

            # This return is unconditional: at age 4, moving now is necessary
            # to make it back to the Village in time to eat.
            if age >= self.CAVE_RETURN_AGE:
                group = "village"
            # Avoid losing a villager with no useful contribution left.
            elif hp <= 1 and dragon_hp > self._damage(villager):
                group = "village"
            else:
                group = "attack"

            environment.assign_group(villager, group)
```