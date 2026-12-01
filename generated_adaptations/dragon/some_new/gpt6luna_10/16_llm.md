The strategy should avoid both bottlenecks in the earlier versions: delaying the first Warrior and recruiting so slowly that the attacking force never grows enough. This version feeds villagers before starvation, sends Cave villagers back early enough to eat, and recruits as many complete Warrior pairs as the *current* wheat can afford after meals and a reserve for near-term meals. It keeps Farmers working when needed for food, while sending other healthy villagers to attack.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, component, group):
        environment.assign_group(component, group)

    @staticmethod
    def _alive(component):
        return getattr(component, "hp", 0) > 0

    @staticmethod
    def _age(component):
        return getattr(component, "steps_since_meal", 0)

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
        warriors_alive = [
            v for v in list(environment.warriors)
            if self._alive(v)
        ]
        no_warriors = not warriors_alive

        # Feed at age 4 or above. A Cave villager sent back at age 4 arrives
        # in the Village in time to eat on the next assignment.
        eaten = set()
        for villager in sorted(
            (
                v for v in villagers
                if self._alive(v) and self._age(v) >= 4
            ),
            key=self._age,
            reverse=True,
        ):
            if wheat <= 0:
                break
            self._assign(environment, villager, "eat")
            eaten.add(id(villager))
            wheat -= 1

        available = [
            v for v in villagers
            if self._alive(v) and id(v) not in eaten
        ]

        # Reserve wheat for meals due soon, including Cave villagers who
        # will be returning to the Village.
        meal_reserve = sum(
            1 for v in all_living
            if self._age(v) >= 3 and id(v) not in eaten
        )

        # Keep enough local Farmers producing food. When there are no
        # Warriors, first secure a spawn pair before sending anyone away.
        village_farmers = [v for v in available if self._role(v) == "Farmer"]
        total_population = len(all_living)
        desired_farmers = max(1, (total_population + 4) // 5)

        if no_warriors:
            desired_farmers = max(desired_farmers, max(0, len(available) - 1))

        farm_set = set()
        for farmer in sorted(village_farmers, key=self._age)[:desired_farmers]:
            farm_set.add(id(farmer))

        spawn_candidates = [
            v for v in available if id(v) not in farm_set
        ]
        spawn_candidates.sort(
            key=lambda v: (
                0 if self._role(v) == "Warrior" else 1,
                self._age(v),
            )
        )

        # Spawn all complete pairs that the real remaining wheat can pay for,
        # while preserving imminent meal costs. The first Warrior pair gets
        # priority over the reserve if there are currently no Warriors.
        if no_warriors:
            affordable_pairs = wheat // 12
        else:
            affordable_pairs = max(0, (wheat - meal_reserve) // 12)

        if dragon_hp <= 0 or step >= 29:
            affordable_pairs = 0

        pair_count = min(len(spawn_candidates) // 2, affordable_pairs)
        spawning = spawn_candidates[: 2 * pair_count]
        spawning_ids = {id(v) for v in spawning}
        for villager in spawning:
            self._assign(environment, villager, "spawn warrior")

        for villager in villagers:
            vid = id(villager)
            if vid in eaten or vid in spawning_ids:
                continue
            if not self._alive(villager):
                self._assign(environment, villager, "farm")
            elif vid in farm_set:
                self._assign(environment, villager, "farm")
            elif self._age(villager) >= 4:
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