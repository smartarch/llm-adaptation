

Looking at the test failures, the dragon isn't being killed in 30 steps. The root cause: my warriors were cycling in sync (all leaving cave simultaneously), creating 3-step gaps where the dragon regenerates +5 HP/step. 

**Root Cause Analysis:**
- All warriors eat at the same step → resync → gap of 3 steps with no attacks
- Dragon regenerates 15 HP during each gap, making progress extremely slow

**Fix:**
1. **Aggressive warrior spawning** from the very first step using pairs of farmers/warriors
2. **Send warriors at sc=0 AND sc=1 to cave** — creates natural stagger (arrive at sc=1 vs sc=2)
3. **Don't over-protect wheat** — spend aggressively early to build warrior count fast
4. **Keep spawning throughout** while total warriors < 6 and wheat allows
5. **Farmers at sc≤2 farm, sc=3 eat** to avoid being stuck in cave at sc=4

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.w