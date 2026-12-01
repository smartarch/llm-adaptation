## Diagnosis

The previous version never got going. Its build phase was too passive, and the strike started too late and with too few warriors, so the Dragon was barely scratched. Two rules from the game are worth using directly:

- **Regeneration only happens in steps where nobody attacks.** Once the Dragon has been hit, keeping at least one attacker per step means it never regenerates. Early attacks are therefore not wasted, as long as they continue.
- **Spawning does not consume the two villagers.** They only need to be in the "spawn" group with enough wheat. Two farmers can fund a warrior, then return to work the next step.

The fix is to build wheat and warriors while the Dragon is untouched, then attack with every warrior and most farmers every step, rotating only for meals.

## Revised strategy

1. **Feed.** A villager in the Village eats at `steps_since_meal >= 2`. Anyone at 5 eats regardless of wheat, so starvation is avoided.
2. **Reserve.** Wheat is kept for villagers who will need food soon, so a spawn never leaves the farm empty when a meal is due.
3. **Build phase.** Until the strike begins, idle farmers spawn warriors in pairs whenever wheat allows. Other idle villagers farm.
4. **Strike.** The strike begins when enough warriors exist, or at a fixed step. From then on, warriors and most farmers attack every step. One farmer stays on the farm when wheat is low. Spawning continues from farmers while there are enough steps left for a warrior to pay back its cost.
5. **Rotation.** A Cave villager attacks while `steps_since_meal < 4` and returns to the Village at 4 to eat. A round trip costs one Village step, so the attack duty cycle stays high.

I have not been able to run the tests or the simulation on this version, so the thresholds should be checked against the results.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Build-then-strike strategy.
    - Village: feed at 2 steps without food (forced at 5); keep a wheat reserve
      for villagers who will need food soon; in build mode spawn warriors from
      idle farmer pairs and farm with everyone else; in strike mode send
      warriors and most farmers to attack.
    - Cave: attack while steps_since_meal < 4; return to the village at 4.
    """

    EAT_AT = 2                 # eat in the village at this many steps without food
    FORCE_EAT_AT = 5           # must eat at this point (starvation at 6)
    RECALL_AT = 4              # leave the cave at this many steps without food
    WARRIOR_COST = 12
    STRIKE_STEP = 12           # start the strike at this step at the latest
    STRIKE_WARRIORS = 6        # or once this many warriors exist
    SPAWN_CUTOFF_STEP = 22     # later warriors cannot pay back in time
    RESERVE_AT = 3             # villagers at this count will need food soon

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _strike_mode(self, environment, step):
        if environment.dragon.hp < 100:
            return True
        if step >= self.STRIKE_STEP:
            return True
        return len(environment.warriors) >= self.STRIKE_WARRIORS

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_alive = environment.dragon.hp > 0
        budget = environment.farm.wheat
        strike = self._strike_mode(environment, step)

        eat, spawn, cave, farm = [], [], [], []

        # 1. Eat: most urgent first. Forced at FORCE_EAT_AT regardless of wheat.
        hungry = sorted(
            [c for c in components if c.steps_since_meal >= self.EAT_AT],
            key=lambda c: -c.steps_since_meal,
        )
        for c in hungry:
            if budget >= 1 or c.steps_since_meal >= self.FORCE_EAT_AT:
                eat.append(c)
                budget = max(0, budget - 1)
        eat_ids = set(id(c) for c in eat)

        idle = [c for c in components if id(c) not in eat_ids]

        # 2. Reserve wheat for villagers who will need a meal soon.
        reserve = 0
        for c in list(environment.warriors) + list(environment.farmers):
            if id(c) in eat_ids:
                continue
            if c.steps_since_meal >= self.RESERVE_AT:
                reserve += 1

        # 3. Spawn warriors from idle pairs while the Dragon lives and wheat allows.
        #    Farmers are used as spawn material so warriors keep attacking.
        idle.sort(key=lambda c: 0 if c.role == "Farmer" else 1)
        can_spawn_now = dragon_alive and step < self.SPAWN_CUTOFF_STEP
        if can_spawn_now:
            while len(idle) >= 2 and budget - self.WARRIOR_COST >= reserve:
                spawn.append(idle.pop(0))
                spawn.append(idle.pop(0))
                budget -= self.WARRIOR_COST

        # 4. Assign the rest.
        farmers = [c for c in idle if c.role == "Farmer"]
        warriors = [c for c in idle if c.role != "Farmer"]

        if not strike or not dragon_alive:
            # Build phase: everybody works the farm to fund warriors.
            farm.extend(idle)
        else:
            # Strike phase: warriors and most farmers attack every step.
            # Keep one farmer on the farm when wheat is short.
            keep_farmers = 1 if budget < reserve + 2 and farmers else 0
            farm.extend(farmers[:keep_farmers])
            cave.extend(farmers[keep_farmers:])
            cave.extend(warriors)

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
            if c.steps_since_meal >= self.RECALL_AT:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```