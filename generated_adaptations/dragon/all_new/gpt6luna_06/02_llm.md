The strategy prioritizes meals before spawning or sending villagers to the Cave, and sends Cave villagers back while they still have time to reach the Village and eat. Healthy villagers in the Cave attack; healthy Warriors in the Village are sent to reinforce them. When there is enough wheat and spare population, pairs spawn Warriors, while a Farmer is spawned instead if the population has no Farmers. Every component is explicitly assigned on every call.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _group(self, environment, component, group_ids, name):
        # Group names are the valid IDs supplied by the game.
        group_id = next(group for group in group_ids if group == name)
        environment.assign_group(component, group_id)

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

        # Feed the hungriest villagers first. At age 4, feeding leaves time
        # for anyone returning from the Cave to eat before reaching starvation.
        hungry = sorted(
            (v for v in villagers if self._age(v) >= 4),
            key=lambda v: (-self._age(v), getattr(v, "hp", 0)),
        )
        eaters = hungry[:wheat]
        for villager in eaters:
            self._group(environment, villager, group_ids, "eat")

        remaining = [v for v in villagers if v not in eaters]
        wheat_after_meals = wheat - len(eaters)

        farmers = list(getattr(environment, "farmers", []))
        warriors = list(getattr(environment, "warriors", []))
        farmer_count = len(farmers)

        # Spawning is worthwhile while there is time for the new Warrior to
        # contribute. Keep a small food reserve rather than spending the last
        # wheat on a spawn.
        can_spawn = dragon_hp > 0 and step < 27
        spawn_role = "spawn farmer" if farmer_count == 0 else "spawn warrior"
        spawn_cost = 10 if spawn_role == "spawn farmer" else 12
        spawn_candidates = list(remaining)

        if can_spawn and wheat_after_meals >= spawn_cost + 2:
            pairs = len(spawn_candidates) // 2
            for i in range(pairs * 2):
                self._group(
                    environment, spawn_candidates[i], group_ids, spawn_role
                )
            remaining = spawn_candidates[pairs * 2:]

        # When wheat is scarce, retain a villager in the Village to keep the
        # food supply going. Prefer a Farmer for this job.
        anchor = None
        if remaining and wheat_after_meals < 12 and dragon_hp > 0:
            available_farmers = [
                v for v in remaining if self._role(v) == "Farmer"
            ]
            anchor = available_farmers[0] if available_farmers else remaining[0]

        for villager in remaining:
            if villager is anchor:
                self._group(environment, villager, group_ids, "farm")
            elif dragon_hp > 0 and self._role(villager) == "Warrior":
                # Warriors are the most effective reinforcements.
                self._group(environment, villager, group_ids, "cave")
            elif dragon_hp > 0 and self._role(villager) == "Farmer" and anchor is None:
                # If food stocks are healthy, spare Farmers can add damage.
                self._group(environment, villager, group_ids, "cave")
            else:
                self._group(environment, villager, group_ids, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_hp = max(0, getattr(environment.dragon, "hp", 0))

        for villager in components:
            age = self._age(villager)
            hp = getattr(villager, "hp", 0)

            if dragon_hp <= 0:
                self._group(environment, villager, group_ids, "cave")
            elif age >= 4 or hp <= 2:
                # Leave early enough to travel back and eat, and retreat
                # critically wounded villagers before another Dragon attack.
                self._group(environment, villager, group_ids, "village")
            else:
                self._group(environment, villager, group_ids, "attack")
```