## Changes

The likely cause of losing: warriors cycled home to eat in sync, leaving the Dragon unattacked so it regenerated 5 HP per step — net damage was zero. The fix:

- **Stagger the attack force and grow it large**: keep spawning warriors continuously from surplus wheat (farmers generate plenty), so even with eating rotations, several warriors attack every step and the Dragon never gets a free regen round.
- **Warriors stay in the Cave as long as they can still deal damage** (`steps_since_meal < 5`) instead of returning early, maximizing time on target.
- **Economy first, briefly**: early on, spawn farmers while wheat allows and the population is small, then pivot to a large warrior force.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        total_warriors = sum(1 for w in environment.warriors)
        total_villagers = len(environment.warriors) + len(environment.farmers)
        reserve = total_villagers + 1  # one meal per villager
        spawn_w = 0
        spawn_f = 0

        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "eat")
                continue

            if c.role == "Warrior":
                # continuously grow the attack force from surplus wheat
                if wheat - 12 * (spawn_w + 1) - 10 * spawn_f >= reserve:
                    environment.assign_group(c, "spawn warrior")
                    spawn_w += 1
                    continue
                # send fed warriors to attack
                if wheat >= reserve:
                    environment.assign_group(c, "cave")
                    continue
                environment.assign_group(c, "farm")
                continue

            # Farmer
            # early game: build up economy by spawning farmers
            if total_villagers < 6 and spawn_f < 2 and \
                    wheat - 12 * spawn_w - 10 * (spawn_f + 1) >= reserve:
                environment.assign_group(c, "spawn farmer")
                spawn_f += 1
                continue
            # never leave the Dragon unattackable: if no warriors exist, spawn one
            if total_warriors == 0 and wheat - 12 * (spawn_w + 1) - 10 * spawn_f >= reserve:
                environment.assign_group(c, "spawn warrior")
                spawn_w += 1
                continue
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # stay attacking while still able to deal damage;
            # go home only just in time to eat (arrive at step 5, eat at 5)
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "village")
                continue
            environment.assign_group(c, "attack")
```