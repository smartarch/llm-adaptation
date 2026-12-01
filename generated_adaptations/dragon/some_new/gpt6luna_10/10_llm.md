I’m making recruitment more aggressive and tying it to wheat actually available after assigned meals. When there are no Warriors, the policy spends wheat on the first Warrior pair as soon as it can, rather than delaying for a meal reserve; after that, it retains a reserve for imminent meals and keeps a Farmer working where possible. Cave villagers turn back at age 4 so they can eat in the Village before starvation.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, component, group):
        environment.assign_group(component, group)

    @staticmethod
    def _age(component):
        return getattr(component, "steps_since_meal", 0)

    @staticmethod
    def _alive(component):
        return getattr(component, "hp", 0) > 0

    @staticmethod
    def _role(component):
        return getattr(component, "role", "")

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        wheat = max(0, int(getattr(environment.farm, "wheat", 0)))
        dragon_hp = max(0, getattr(environment.dragon, "hp", 0))

        all_living = [
            v for v in list(environment.warriors) + list(environment.farmers)
            if self._alive(v)
        ]
        living_warriors = [
            v for v in list(environment.warriors) if self._alive(v)
        ]

        # Feed those nearest to starvation first. Meal assignments consume
        # wheat immediately, so later recruitment uses the remaining balance.
        eaten = set()
        meal_candidates = sorted(
            (v for v in villagers if self._alive(v) and self._age(v) >= 5),
            key=self._age,
            reverse=True,
        )
        for villager in meal_candidates:
            if wheat < 1:
                break
            self._assign(environment, villager, "eat")
            eaten.add(id(villager))
            wheat -= 1

        available = [
            v for v in villagers
            if self._alive(v) and id(v) not in eaten
        ]

        no_warriors = len(living_warriors) == 0
        imminent_meals = sum(
            1 for v in all_living
            if self._age(v) >= 4 and id(v) not in eaten
        )

        # Build a force quickly. The first Warrior is the priority when none
        # are alive; subsequent recruits preserve wheat for meals due soon.
        target_warriors = 10
        recruitment_needed = (
            dragon_hp > 0
            and step < 28
            and len(living_warriors) < target_warriors
        )

        # Keep one Farmer back for food once the population allows it.
        farmers = [v for v in available if self._role(v) == "Farmer"]
        preserved_farmer = None
        if len(available) >= 3 and farmers:
            preserved_farmer = min(farmers, key=self._age)

        candidates = sorted(
            (v for v in available if v is not preserved_farmer),
            key=lambda v: (
                0 if self._role(v) == "Warrior" else 1,
                self._age(v),
            ),
        )

        spawn_count = 0
        if recruitment_needed and len(candidates) >= 2:
            if no_warriors:
                # Start the army as soon as the first pair is affordable.
                affordable_pairs = wheat // 12
            else:
                affordable_pairs = max(0, (wheat - imminent_meals) // 12)

            # Each pair assigned to this group costs 12 wheat. Limit this
            # turn's recruitment so food production and meals can continue.
            spawn_count = min(len(candidates) // 2, affordable_pairs, 2)

        spawning_ids = set()
        for villager in candidates[: spawn_count * 2]:
            self._assign(environment, villager, "spawn warrior")
            spawning_ids.add(id(villager))

        remaining = [
            v for v in available if id(v) not in spawning_ids
        ]
        remaining_farmers = [
            v for v in remaining if self._role(v) == "Farmer"
        ]
        farm_keeper = (
            min(remaining_farmers, key=self._age)
            if remaining_farmers
            else None
        )

        for villager in villagers:
            vid = id(villager)
            if vid in eaten or vid in spawning_ids:
                continue

            if not self._alive(villager):
                self._assign(environment, villager, "farm")
            elif villager is farm_keeper:
                self._assign(environment, villager, "farm")
            elif self._age(villager) >= 4:
                # Keep villagers in the Village when they are due to eat
                # soon; send them out again after they have eaten.
                self._assign(environment, villager, "farm")
            else:
                self._assign(environment, villager, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            if not self._alive(villager):
                self._assign(environment, villager, "cave")
            elif self._age(villager) >= 4:
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```