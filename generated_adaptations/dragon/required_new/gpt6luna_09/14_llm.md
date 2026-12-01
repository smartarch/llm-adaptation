The strategy should build a larger warrior force early, but not at the expense of food: keep enough farmers working to cover expected meals and the cost of one warrior spawn pair, then assign spare farmers in pairs to spawn warriors. Existing warriors go straight to the Cave. To account for the travel step, Village villagers eat starting at hunger 3, while Cave villagers head home at hunger 4. Near the deadline, stop spawning and send fed villagers to fight.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    VILLAGE_EAT_AT = 3
    CAVE_RETURN_AT = 4
    FINAL_PUSH_STEP = 25

    def _assign(self, environment, component, group_ids, group):
        if group in group_ids:
            environment.assign_group(component, group)

    def _population(self, environment):
        return len(environment.farmers) + len(environment.warriors)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        population = self._population(environment)
        dragon_hp = environment.dragon.hp

        # Eat before spending wheat on spawning. Village villagers can eat
        # immediately, so feed them before they risk a trip to the Cave.
        hungry = sorted(
            (c for c in components if c.steps_since_meal >= self.VILLAGE_EAT_AT),
            key=lambda c: (c.steps_since_meal, -c.hp),
            reverse=True,
        )
        fed = set()
        for c in hungry:
            if wheat <= 0:
                break
            self._assign(environment, c, group_ids, "eat")
            fed.add(id(c))
            wheat -= 1

        available = [c for c in components if id(c) not in fed]

        # During the final push, prioritize getting fed villagers to the fight.
        # Keep villagers assigned to eat in the Village.
        if step >= self.FINAL_PUSH_STEP or dragon_hp <= 18:
            for c in available:
                self._assign(environment, c, group_ids, "cave")
            return

        farmers = [c for c in available if c.role == "Farmer"]
        warriors = [c for c in available if c.role == "Warrior"]

        # Existing warriors should not be diverted from attacking to spawn.
        for c in warriors:
            self._assign(environment, c, group_ids, "cave")

        # Aim to produce enough wheat for meals plus one pair's warrior spawn
        # cost. Increase the farming workforce as population grows.
        meal_rate = population / 6.0
        farm_target = max(1, int((meal_rate + 12 + 4) / 5))
        if wheat < 12:
            farm_target += 1
        farm_target = min(farm_target, len(farmers))

        working_farmers = farmers[:farm_target]
        for c in working_farmers:
            self._assign(environment, c, group_ids, "farm")

        spare_farmers = farmers[farm_target:]

        # Spawn warriors in pairs when there is enough wheat, reserving a
        # small amount for meals. Use only farmers for spawning.
        meal_reserve = max(2, (population + 5) // 6)
        pairs_affordable = max(0, (wheat - meal_reserve) // 12)
        pair_count = min(len(spare_farmers) // 2, pairs_affordable)

        # Stop investing in spawns when there is little time left for new
        # warriors to travel to the Cave and contribute.
        if step >= 20 or dragon_hp <= 35:
            pair_count = 0

        spawn_count = 2 * pair_count
        for c in spare_farmers[:spawn_count]:
            self._assign(environment, c, group_ids, "spawn warrior")

        for c in spare_farmers[spawn_count:]:
            self._assign(environment, c, group_ids, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Retreat early enough to travel home and eat before starvation.
            if c.steps_since_meal >= self.CAVE_RETURN_AT:
                self._assign(environment, c, group_ids, "village")
            else:
                self._assign(environment, c, group_ids, "attack")
```