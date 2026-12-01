The main failure was that warrior recruitment depended on already having cave warriors, so a game with no initial warriors could never get started. This version recruits warriors when they are missing, recruits farmers early when population and food allow, and keeps farmers in the Village rather than sending them into combat. It also rotates cave villagers back to the Village before starvation and explicitly assigns every villager on every call.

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
        assigned = set()
        meals = 0

        # Eat before villagers approach the starvation threshold.
        hungry = sorted(
            (i for i, v in enumerate(villagers) if self._age(v) >= 4),
            key=lambda i: (-self._age(villagers[i]), self._hp(villagers[i])),
        )
        for i in hungry:
            if meals >= wheat:
                break
            self._assign(environment, villagers[i], "eat")
            assigned.add(i)
            remaining.discard(i)
            meals += 1

        def reserve_is_met(cost):
            # Keep food back for the current population as well as meals
            # already assigned this turn.
            return wheat - meals - cost >= population

        def assign_spawn(group, cost, preferred_role=None):
            nonlocal population, wheat
            if not reserve_is_met(cost):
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
                assigned.add(i)
                remaining.discard(i)
            wheat -= cost
            population += 1
            return True

        # Ensure a warrior force can be established even when none started in
        # the game. Recruit additional warriors while food and spare villagers
        # permit it.
        if dragon_hp > 0 and warrior_count == 0:
            if assign_spawn("spawn warrior", 12):
                warrior_count += 1

        # Build the fighting force early, rather than waiting for warriors to
        # appear in the Cave.
        if dragon_hp > 0 and warrior_count < 2:
            if assign_spawn("spawn warrior", 12):
                warrior_count += 1

        # Early population growth is valuable: farmers sustain food production,
        # while warrior recruitment takes priority when there are no warriors.
        if dragon_hp > 0 and population < 5 and farmer_count < 3:
            if assign_spawn("spawn farmer", 10, preferred_role="farmer"):
                farmer_count += 1

        # When food is plentiful, continue recruiting warriors to replace
        # combat losses and increase Dragon damage.
        if dragon_hp > 0 and warrior_count < 4:
            if assign_spawn("spawn warrior", 12):
                warrior_count += 1

        # Farmers remain in the Village to produce food. Healthy warriors can
        # travel to the Cave, unless they need to remain in the Village to eat.
        for i in sorted(remaining):
            villager = villagers[i]
            role = self._role(villager)

            if role == "farmer":
                self._assign(environment, villager, "farm")
            elif (
                role == "warrior"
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
                # Returning now leaves time to eat in the Village before
                # starvation can begin.
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```