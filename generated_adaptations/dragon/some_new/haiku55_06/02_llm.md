## Strategy: Build a Warrior Army, Then Strike

**Core idea:** Warriors deal 3 damage per attack versus 1 for farmers, so the fastest kill comes from a large warrior force attacking together. The Dragon regenerates 5 HP per step only when nobody attacks, so once the assault starts, the attack should continue without interruption.

**Village phase (`assign_in_village`):**
1. **Feeding first:** Any villager with `steps_since_meal >= 3` goes to "eat". The threshold is below the 6-step starvation limit, leaving a margin for travel and the step spent eating.
2. **Spawning:** While the step is early (before step 20) and the wheat budget (wheat minus meals this step) covers a warrior (12 wheat), two non-eating villagers, preferring farmers, go to "spawn warrior". Farmers are the better workers to convert, since they contribute less damage.
3. **Assault launch:** Once there are at least 4 warriors in total, or step 15 has passed, healthy warriors (HP ≥ 3) go to "cave". Warriors who are starving or badly hurt stay home.
4. **Everyone else farms** ("farm"), which keeps wheat flowing for meals and spawns.

**Cave phase (`assign_in_cave`):**
1. Villagers with `steps_since_meal >= 4` or critically low HP (warrior ≤ 2, farmer ≤ 1) return to the "village" to eat or recover. Starving villagers deal no damage anyway.
2. All other villagers attack ("attack"). Attacking every step keeps the Dragon from regenerating.

**Trade-offs and notes:**
- The Dragon's 40% area damage and 20% chance of eating a villager are handled reactively by pulling out low-HP units, not by planning around them.
- The thresholds (3 steps for feeding, 4 for retreat, 4 warriors for launch, step 15 as a fallback) are heuristic values chosen to fit the 30-step limit and the 6-step starvation rule.
- Only the group assignments are issued; no state is stored between calls except what is read from the environment.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Strategy:
      - Village: feed villagers before they approach starvation, spawn warriors
        early while wheat allows, launch warriors to the cave once a strong
        enough force exists (or late enough in the game), farm otherwise.
      - Cave: keep attacking with all villagers that are healthy and fed;
        send starving or badly wounded villagers back to the village.
    """

    FEED_THRESHOLD = 3       # eat when steps_since_meal >= 3 (starvation at 6)
    RETREAT_THRESHOLD = 4    # leave cave when steps_since_meal >= 4
    SPAWN_STEP_LIMIT = 20    # stop spawning after this step
    LAUNCH_WARRIORS = 4      # send warriors to the cave with this many total
    LAUNCH_STEP = 15         # ...or at this step regardless
    WARRIOR_MIN_HP = 3
    WARRIOR_RETREAT_HP = 2
    FARMER_RETREAT_HP = 1

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        all_warriors = list(environment.warriors)
        all_farmers = list(environment.farmers)
        total_warriors = len(all_warriors)

        eat, spawn, cave, farm = [], [], [], []
        remaining = []

        # 1) Feed villagers approaching the starvation limit.
        for c in components:
            if c.steps_since_meal >= self.FEED_THRESHOLD:
                eat.append(c)
            else:
                remaining.append(c)

        # Wheat budget after this step's meals.
        budget = wheat - len(eat)

        # 2) Spawn a warrior if affordable (needs 2 villagers in spawn group).
        if step < self.SPAWN_STEP_LIMIT and budget >= 12 and len(remaining) >= 2:
            # Prefer farmers as the spawning pair; they are weaker attackers.
            farmers_rem = [c for c in remaining if c.role == "Farmer"]
            warriors_rem = [c for c in remaining if c.role == "Warrior"]
            pair = (farmers_rem + warriors_rem)[:2]
            if len(pair) == 2:
                spawn.extend(pair)
                for c in pair:
                    remaining.remove(c)
                budget -= 12

        # 3) Launch the assault when force is large enough or time is running out.
        launch = (total_warriors >= self.LAUNCH_WARRIORS) or (step >= self.LAUNCH_STEP)
        for c in remaining:
            if (c.role == "Warrior" and launch
                    and c.hp >= self.WARRIOR_MIN_HP
                    and c.steps_since_meal < self.FEED_THRESHOLD):
                cave.append(c)
            else:
                farm.append(c)

        # 4) Apply assignments.
        for c in eat:
            environment.assign_group(c, "eat")
        for c in spawn:
            environment.assign_group(c, "spawn warrior")
        for c in cave:
            environment.assign_group(c, "cave")
        for c in farm:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            needs_food = c.steps_since_meal >= self.RETREAT_THRESHOLD
            if c.role == "Warrior":
                too_weak = c.hp <= self.WARRIOR_RETREAT_HP
            else:
                too_weak = c.hp <= self.FARMER_RETREAT_HP

            if needs_food or too_weak:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```