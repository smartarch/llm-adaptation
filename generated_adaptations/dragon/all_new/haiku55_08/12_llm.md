## Diagnosis

The current strategy wins every simulated game, but it takes about 26 steps on average against a 30-step limit. The launch-timing experiments showed that starting attacks earlier with a small army causes losses, because the Dragon regenerates 5 HP per step once it has been hit. A broader change to the launch thresholds is therefore risky.

A safer lever is the endgame. Once the Dragon is low, extra damage matters more than the optional "two attacks per trip" hint, which only shapes how warriors are rotated. Starvation stays protected because the Cave return rule (`steps_since_meal >= 3`) is unchanged.

## Revised strategy

- **Finishing rule:** When the Dragon's HP is at or below 30, fed warriors with `steps_since_meal == 1` also leave for the Cave, in addition to those with `steps_since_meal == 0`. This adds attackers during the final push.
- **Everything else unchanged:** launch thresholds (strength 15 or step 16), feeding, spawning with a one-meal reserve, and the cave rule.

I have not run the simulation on this version, so the effect on the average win step is an estimate. If the required tests fail or the win rate drops, the finishing threshold (30) is the first value to revisit.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-first, then all-in strategy with an endgame push:
    - Feed hungry villagers first (most starved first).
    - Spawn warriors whenever wheat allows (keeping one meal per villager in reserve),
      using farmers as spawners preferentially; spawn farmers when the population is small.
    - Launch the attack once army strength (3*warriors + farmers) >= 15, or by step 16.
    - After launch, warriors that have just eaten (steps_since_meal == 0) leave for the Cave.
      When the Dragon is low (hp <= FINISH_DRAGON_HP), warriors with steps_since_meal == 1
      also leave, adding damage for the final push.
    - In the cave, attack while steps_since_meal < 3, then return to the Village to eat.
    """

    EAT_THRESHOLD_VILLAGE = 2
    RETURN_THRESHOLD_CAVE = 3
    SPAWN_WHEAT_WARRIOR = 12
    SPAWN_WHEAT_FARMER = 10
    LAUNCH_STRENGTH = 15
    LAUNCH_STEP = 16
    MAX_FARMERS_SMALL_POP = 5
    FINISH_DRAGON_HP = 30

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

        # 3) Everyone else: fed warriors attack after launch, everyone else farms
        finishing = environment.dragon.hp <= self.FINISH_DRAGON_HP
        max_meal_age = 1 if finishing else 0
        for c in components:
            if c in assigned or c in spawn_members:
                continue
            if (self.launched and c.role == "Warrior"
                    and c.steps_since_meal <= max_meal_age):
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