The remaining failure is likely a low-damage run after the initial fighting force is lost or weakened. I’ve increased the warrior target so the strategy can build more damage capacity, while retaining the starvation-safe return/eat cycle and farmer recruitment. Warrior recruitment still requires enough wheat to preserve a meal reserve.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    @staticmethod
    def _items(value):
        try:
            return list(value)
        except (TypeError, AttributeError):
            return []

    @staticmethod
    def _role(component):
        return str(getattr(component, "role", "")).lower()

    @staticmethod
    def _age(component):
        return int(getattr(component, "steps_since_meal", 0))

    @staticmethod
    def _hp(component):
        return int(getattr(component, "hp", 1))

    @staticmethod
    def _assign(environment, component, group):
        environment.assign_group(component, group)

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        if not villagers:
            return

        wheat = max(0, int(getattr(environment.farm, "wheat", 0)))
        dragon_hp = max(0, int(getattr(environment.dragon, "hp", 0)))

        warriors = self._items(getattr(environment, "warriors", []))
        farmers = self._items(getattr(environment, "farmers", []))
        population = len(warriors) + len(farmers)
        if population <= 0:
            population = len(villagers)

        warrior_count = sum(1 for w in warriors if self._hp(w) > 0)
        farmer_count = sum(1 for f in farmers if self._hp(f) > 0)

        remaining = set(range(len(villagers)))
        meals = 0

        # Feed villagers before they get close to the starvation limit.
        hungry = sorted(
            (i for i, v in enumerate(villagers) if self._age(v) >= 4),
            key=lambda i: (-self._age(villagers[i]), self._hp(villagers[i])),
        )
        for i in hungry:
            if meals >= wheat:
                break
            self._assign(environment, villagers[i], "eat")
            remaining.discard(i)
            meals += 1

        def spawn(group, cost, preferred_role=None):
            nonlocal population, wheat
            # Retain enough wheat for at least one meal per villager, including
            # the newly spawned villager.
            if wheat - meals - cost < population + 1:
                return False

            candidates = [i for i in remaining if self._hp(villagers[i]) > 0]
            if preferred_role is not None:
                preferred = [
                    i for i in candidates
                    if self._role(villagers[i]) == preferred_role
                ]
                candidates = preferred + [i for i in candidates if i not in preferred]

            if len(candidates) < 2:
                return False

            for i in candidates[:2]:
                self._assign(environment, villagers[i], group)
                remaining.discard(i)

            wheat -= cost
            population += 1
            return True

        if dragon_hp > 0:
            # Establish a fighting force promptly, including in games that
            # begin without any Warriors.
            if warrior_count == 0 and spawn("spawn warrior", 12):
                warrior_count += 1

            # Grow the population with farmers early, while there are still
            # fewer than five villagers and food reserves allow it.
            if population < 5 and farmer_count < 3:
                if spawn("spawn farmer", 10, preferred_role="farmer"):
                    farmer_count += 1

            # Recruit a deeper reserve than the previous strategy. This
            # improves sustained damage despite Dragon retaliation and losses.
            while warrior_count < 8 and spawn("spawn warrior", 12):
                warrior_count += 1

        # Farmers stay in the Village to maintain food production. Healthy
        # Warriors travel to the Cave and attack on arrival.
        for i in sorted(remaining):
            villager = villagers[i]
            if (
                self._role(villager) == "warrior"
                and dragon_hp > 0
                and self._age(villager) < 4
                and self._hp(villager) > 0
            ):
                self._assign(environment, villager, "cave")
            else:
                self._assign(environment, villager, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_hp = max(0, int(getattr(environment.dragon, "hp", 0)))

        for villager in components:
            if dragon_hp <= 0:
                self._assign(environment, villager, "cave")
            elif self._age(villager) >= 4:
                # Return with time to reach the Village and eat safely.
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```