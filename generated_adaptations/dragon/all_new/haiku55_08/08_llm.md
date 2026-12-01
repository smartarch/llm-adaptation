## Diagnosis

The win rate is 100%, but the average win takes about 26 steps against a 30-step limit. Two things slow the kill:

1. **Late launch.** The army waits until strength reaches 15 (or step 16) before attacking. Every step spent farming is a step without damage, and the Dragon regenerates only after the first attack, so an early start costs nothing extra in regeneration.
2. **Slow army growth.** Spawning competes with launch timing. Once the army is in the Cave, spawning from the village is what adds damage, so the army should be built and launched earlier.

## Revised strategy

- **Earlier launch.** The launch threshold drops from strength 15 to 9, and the deadline moves from step 16 to step 10. A smaller first wave starts damage sooner, and spawning continues while it fights.
- **Unchanged safety rules.** Hungry villagers are still fed first, spawning keeps the one-meal-per-villager reserve, and the cave return threshold stays at 3 steps. Starvation and the attack-count hints are therefore unaffected.
- **Unchanged cave rule.** Villagers attack while `steps_since_meal < 3` and then return to eat.

I have not run the simulation to confirm the new win-step average, so these threshold values are a best estimate. If the win rate drops or the optional tests fail, the launch values are the first thing to revisit.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Early-launch, sustained-attack strategy:
    - Feed hungry villagers first (most starved first).
    - Spawn warriors whenever wheat allows (keeping one meal per villager in reserve),
      using farmers as spawners preferentially; spawn farmers when the population is small.
    - Launch the attack early: once army strength (3*warriors + farmers) >= 9,
      or by step 10 at the latest. Spawning continues during the fight.
    - After launch, only warriors that have just eaten (steps_since_meal == 0) leave for
      the Cave, so each trip has room for at least two attacks before they must return.
    - In the cave, attack while steps_since_meal < 3, then return to the Village to eat.
    """

    EAT_THRESHOLD_VILLAGE = 2
    RETURN_THRESHOLD_CAVE = 3
    SPAWN_WHEAT_WARRIOR = 12
    SPAWN_WHEAT_FARMER = 10
    LAUNCH_STRENGTH = 9
    LAUNCH_STEP = 10
    MAX_FARMERS_SMALL_POP = 5

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.launched = False

    def _maybe_launch(self, components, environment, step):
        if self.launched:
            return
        warriors = len(environment.warriors)
        farmers = len(environment.farmers)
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

        # 2) Spawn while wheat exceeds the one-meal-per-villager reserve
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

        # 3) Everyone else: fresh warriors attack after launch, everyone else farms
        for c in components:
            if c in assigned or c in spawn_members:
                continue
            if self.launched and c.role == "Warrior" and c.steps_since_meal == 0:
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