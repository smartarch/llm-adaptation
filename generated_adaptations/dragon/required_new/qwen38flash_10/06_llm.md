

Looking at the test failures, the Dragon never gets killed. The key issues are:

1. **Insufficient attack uptime**: With only 2 warriors cycling, there are gaps where Dragon regens 5 HP/step, making it impossible to overcome regen.
2. **Hunger threshold too conservative**: Warriors leaving cave too early reduces damage output.
3. **Not enough warriors spawned**: Need to aggressively spawn to get 3+ warriors for continuous coverage.
4. **Missing continuous attack pattern**: Need at least 3 warriors staggered so someone always attacks (no regen).

**Strategy**: Use a 6-step warrior cycle (eat→travel→3 attacks→travel) with aggressive spawning to get 3-5+ warriors. With 3+ warriors properly staggered, at least 1 always attacks (no regen), averaging ~4.5 net damage/step. Final push overrides hunger when total damage can kill Dragon.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        if not components:
            return

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        # Separate warriors and farmers
        warriors_v = [c for c in components if c.role == "Warrior"]
        farmers_v = [c for c in components if c.role == "Farmer"]

        # Count warriors in cave (from environment observation)
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        total_w