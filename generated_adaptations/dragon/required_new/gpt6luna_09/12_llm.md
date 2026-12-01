The previous policy could assign existing warriors to spawn groups, taking them away from the attack force. This version reserves spawning for pairs of farmers, keeps a small farming workforce, and sends warriors to the Cave as soon as possible. It also sends Cave villagers home at hunger 4 and has Village villagers eat at hunger 5, so travel and eating are accounted for separately.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    CAVE_RETURN_HUNGER = 4
    VILLAGE_EAT_HUNGER = 5

    def _assign(self, environment, component, group_ids, group):
        if group in group_ids:
            environment.assign_group(component, group)

    def _population(self, environment):
        return len(environment.farmers) + len(environment.warriors)

    def _endgame(self, environment, step):
        return environment.dragon.hp <= 30 or step >= 20

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        population = self._population(environment)

        # Feed villagers before considering spawns. Reserve the available
        # wheat locally so meals and spawns cannot spend it twice.
        hungry = sorted(
            (c for c in components
             if c.steps_since_meal >= self.VILLAGE_EAT_HUNGER),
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

        remaining = [c for c in components if id(c) not in fed]

        # Stop growth early enough for newly spawned villagers to reach the
        # Cave and contribute. Keep the hunger rule in effect throughout.
        if self._endgame(environment, step):
            for c in remaining:
                self._assign(environment, c, group_ids, "cave")
            return

        farmers = [c for c in remaining if c.role == "Farmer"]
        warriors = [c for c in remaining if c.role == "Warrior"]

        # Existing warriors are never diverted to spawn duty.
        for c in warriors:
            self._assign(environment, c, group_ids, "cave")

        # Retain two farmers where possible to sustain food production.
        # If supplies are very low, retain more temporarily.
        farm_target = min(2, len(farmers))
        if wheat < 4:
            farm_target = min(3, len(farmers))

        working = farmers[:farm_target]
        for c in working:
            self._assign(environment, c, group_ids, "farm")

        spare = farmers[farm_target:]

        # Spawn only from farmer pairs, and keep a modest food reserve for
        # meals. Do not spawn so late that the new warrior cannot reach battle.
        reserve = max(2, (population + 5) // 6)
        can_spawn = (
            step < 17
            and wheat >= 12 + reserve
            and len(spare) >= 2
        )

        if can_spawn:
            spawn_pairs = min(len(spare) // 2, (wheat - reserve) // 12)
            spawn_count = 2 * spawn_pairs
        else:
            spawn_count = 0

        for c in spare[:spawn_count]:
            self._assign(environment, c, group_ids, "spawn warrior")

        for c in spare[spawn_count:]:
            self._assign(environment, c, group_ids, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # One step of travel plus time to eat requires leaving at age 4.
            if c.steps_since_meal >= self.CAVE_RETURN_HUNGER:
                self._assign(environment, c, group_ids, "village")
            else:
                self._assign(environment, c, group_ids, "attack")
```