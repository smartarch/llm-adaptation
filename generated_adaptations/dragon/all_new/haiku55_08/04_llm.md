## Diagnosis

The failing tests show that the previous strategy did not produce a viable army:

- **Required (end-of-game) failures:** The Dragon was never killed. The strategy spawned warriors only when wheat reached 12, and it never spawned farmers. It also had no fallback for an empty warrior force, so the army stayed too small to outpace the Dragon's 5 HP per step regeneration.
- **Optional failures:** Wheat piled up (20, 28, 38) while the strategy kept farming instead of spawning. The strategy also left the army without warriors for many steps.

## Revised strategy

**Economy and spawning (village):**
1. **Feed first, most-starved first.** Villagers with `steps_since_meal >= 2` eat, sorted by hunger, as long as wheat remains. This keeps everyone far from the 6-step starvation limit.
2. **Spawn with a reserve.** Spawns use the remaining wheat only if one meal per villager is still left in reserve. This prevents the starvation that would otherwise follow over-spending.
3. **Warriors first.** Any spare pair of villagers (farmers preferred as spawners, since they are cheaper to lose from farming) becomes a new Warrior when wheat allows. If there are no warriors at all, this is the top priority.
4. **Farmers when cheap.** If no warrior spawn is possible and the population is small, pairs spawn new Farmers to grow the wheat economy.

**Attack timing:**
- Warriors wait at home and farm until the army is strong enough. The launch condition is `3*warriors + farmers >= 15`, or step 16 as a deadline. Once launched, the flag stays on.
- Dragon regeneration only starts after the first attack, so a strong, sustained assault is better than trickling in weak attackers.
- After launch, fed warriors in the Village go to the Cave, and farmers keep farming to fund meals and spawns.

**Cave behavior:** Villagers attack while `steps_since_meal < 3`, then return to the Village to eat. This gives a one-step travel margin before starvation.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-first, then all-in strategy:
    - Feed hungry villagers first (most starved first).
    - Spawn warriors whenever wheat allows (keeping one meal per villager in reserve),
      using farmers as spawners preferentially; spawn farmers when the population is small.
    - Launch the attack once army strength (3*warriors + farmers) >= 15, or by step 16.
    - In the cave, attack until starving-risk, then return to eat.
    """

    EAT_THRESHOLD_VILLAGE = 2
    RETURN_THRESHOLD_CAVE = 3
    SPAWN_WHEAT_WARRIOR = 12
    SPAWN_WHEAT_FARMER = 10
    LAUNCH_STRENGTH = 15
    LAUNCH_STEP = 16
    MAX_FARMERS_SMALL_POP = 5

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.launched = False

    def _maybe_launch(self, components, environment, step):
        if self.launched:
            return
        warriors = sum(1 for w in environment.warriors)
        farmers = sum(1 for f in environment.farmers)
        strength = 3 * warriors + farmers
        if (warriors > 0 and strength >= self.LAUNCH_STRENGTH) or step >= self.LAUNCH_STEP:
            self.launched = True

    def assign_in_village(self, components, environment, group_ids, step: int):
        self._maybe_launch(components, environment, step)

        wheat = environment.farm.wheat
        total_villagers = len(environment.warriors) + len(environment.farmers)

        # 1) Feed hungry villagers, most starved first
        hungry = sorted(
            [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD_VILLAGE],
            key=lambda c: -c.steps_since_meal,
        )
        assigned = set()
        for c in hungry:
            if wheat >= 1:
                environment.assign_group(c, "eat")
                wheat -= 1
                assigned.add(c)

        free = [c for c in components if c not in assigned]
        # Prefer farmers as spawners (keep warriors for fighting)
        free.sort(key=lambda c: 0 if c.role == "Farmer" else 1)

        spawn_members = set()

        # 2) Spawn warriors in pairs while wheat exceeds the one-meal-per-villager reserve
        def can_spend(cost, pop):
            return wheat - cost >= pop

        pop = total_villagers
        while len(free) - len(spawn_members) >= 2:
            avail = [c for c in free if c not in spawn_members]
            if can_spend(self.SPAWN_WHEAT_WARRIOR, pop):
                pair = avail[:2]
                for c in pair:
                    environment.assign_group(c, "spawn warrior")
                    spawn_members.add(c)
                wheat -= self.SPAWN_WHEAT_WARRIOR
                pop += 1
                continue
            if pop < self.MAX_FARMERS_SMALL_POP and can_spend(self.SPAWN_WHEAT_FARMER, pop):
                pair = avail[:2]
                for c in pair:
                    environment.assign_group(c, "spawn farmer")
                    spawn_members.add(c)
                wheat -= self.SPAWN_WHEAT_FARMER
                pop += 1
                continue
            break

        # 3) Everyone else: warriors attack when launched, otherwise everyone farms
        for c in components:
            if c in assigned or c in spawn_members:
                continue
            if self.launched and c.role == "Warrior" and c.steps_since_meal <= 1:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.RETURN_THRESHOLD_CAVE:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```