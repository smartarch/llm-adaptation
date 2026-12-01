## Diagnosis

The last change had no measurable effect. The average win step stayed at 26.3, so the finishing rule for warriors with `steps_since_meal == 1` probably rarely changes who attacks. Most of the remaining time is spent building the army and waiting for launch, and the earlier launch experiments showed that starting with a small army loses games.

Warriors deal 3 damage per attack and farmers deal 1, so the Dragon's kill time is set mostly by total damage per step. In the final push, when the Dragon is already low, extra damage is worth more than wheat, and the game is close to its end. Farmers that have just eaten can add a little damage without risking starvation.

## Revised strategy

- **Endgame farmer push:** When the Dragon's HP is at or below 40 (a wider window than before), fed farmers with `steps_since_meal == 0` also go to the Cave. Farmers do 1 damage per attack, so this adds a steady amount of damage during the final steps.
- **Everything else unchanged:** launch thresholds, feeding, the one-meal spawning reserve, warrior departures, and the cave rule (attack while `steps_since_meal < 3`, then return to eat). Starvation safety is therefore unchanged.

I have not run the simulation on this version. The gain is likely small, and the extra farmers may be lost to the Dragon's attacks, so the win rate and average steps need to be checked. If the win rate drops, the endgame window (`FINISH_DRAGON_HP`) and the farmer rule are the values to revert.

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
    - Endgame push: when the Dragon is low (hp <= FINISH_DRAGON_HP), fed farmers
      (steps_since_meal == 0) also go to the Cave to add damage.
    - In the cave, attack while steps_since_meal < 3, then return to the Village to eat.
    """

    EAT_THRESHOLD_VILLAGE = 2
    RETURN_THRESHOLD_CAVE = 3
    SPAWN_WHEAT_WARRIOR = 12
    SPAWN_WHEAT_FARMER = 10
    LAUNCH_STRENGTH = 15
    LAUNCH_STEP = 16
    MAX_FARMERS_SMALL_POP = 5
    FINISH_DRAGON_HP = 40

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

        # 3) Everyone else: fed warriors attack after launch; in the endgame,
        #    fed farmers also attack; everyone else farms
        finishing = environment.dragon.hp <= self.FINISH_DRAGON_HP
        for c in components:
            if c in assigned or c in spawn_members:
                continue
            if self.launched and c.role == "Warrior" and c.steps_since_meal == 0:
                environment.assign_group(c, "cave")
            elif (self.launched and finishing and c.role == "Farmer"
                    and c.steps_since_meal == 0):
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