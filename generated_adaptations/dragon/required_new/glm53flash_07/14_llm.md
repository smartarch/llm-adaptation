**Analysis:** Being more aggressive dropped the win rate (67%) — early thin assaults provoke the dragon's regeneration without enough force behind them, and losses compound. Reverting to the more conservative trigger that got 100%, but keeping the faster farmer surge (step 14 instead of 16) and committing more farmers (ssm ≤ 2 instead of ≤ 1) when projections are short. That should shave a couple of steps off the average without risking the win.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.initial_dragon_hp = None

    def _attacked_yet(self, dragon):
        if self.initial_dragon_hp is None:
            self.initial_dragon_hp = dragon.hp
        return dragon.hp < self.initial_dragon_hp

    def assign_in_village(self, components, environment, group_ids, step):
        dragon = environment.dragon
        if dragon.hp <= 0:
            for c in components:
                environment.assign_group(c, "farm")
            return

        attacked = self._attacked_yet(dragon)
        wheat = environment.farm.wheat
        warriors_all = list(environment.warriors)
        farmers_all = list(environment.farmers)
        n_warriors = len(warriors_all)
        n_farmers = len(farmers_all)
        pop = n_warriors + n_farmers
        cave_attackers = sum(1 for w in warriors_all
                             if w.location == "Cave" and w.hp > 0)

        villagers = list(components)
        assigned = set()

        # 1) Hungry villagers eat first (cave travelers arrive at ssm>=4/5)
        for c in villagers:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                assigned.add(id(c))

        rest = [c for c in villagers if id(c) not in assigned]
        farmers = [c for c in rest if c.role == "Farmer"]
        warriors = [c for c in rest if c.role == "Warrior"]

        # 2) Assault phase: conservative trigger (proven 100% win rate)
        assault = (n_warriors >= 4 or cave_attackers > 0
                   or attacked or step >= 9)

        # 3) Spawning with a moderate buffer: prioritize warriors,
        #    top up farmers only early.
        buffer = pop + 5
        spawned = False
        if n_warriors < 10 and wheat >= 12 + buffer:
            pool = farmers if len(farmers) >= 2 else (warriors + farmers)
            if len(pool) >= 2:
                for c in pool[:2]:
                    environment.assign_group(c, "spawn warrior")
                    assigned.add(id(c))
                spawned = True
        if not spawned and step <= 10 and n_farmers < 5 and wheat >= 10 + buffer:
            pool = farmers + warriors
            if len(pool) >= 2:
                for c in pool[:2]:
                    environment.assign_group(c, "spawn farmer")
                    assigned.add(id(c))

        rest = [c for c in villagers if id(c) not in assigned]

        # 4) Assault: send up to 2 fed warriors per step (staggered cycles).
        if assault:
            fed = [c for c in rest if c.role == "Warrior"
                   and c.steps_since_meal <= 1 and c.hp > 1]
            for c in fed[:2]:
                environment.assign_group(c, "cave")
                assigned.add(id(c))

            # 5) Farmer surge from step 14: commit farmers with food margin
            #    (ssm <= 2: they can still attack, return home and eat in time)
            steps_left = 30 - step
            if step >= 14:
                est = 3 * (cave_attackers + min(2, len(fed)))
                if est * max(steps_left - 1, 1) < dragon.hp:
                    surge = [c for c in rest if c.role == "Farmer"
                             and c.steps_since_meal <= 2 and c.hp > 1]
                    for c in surge:
                        environment.assign_group(c, "cave")
                        assigned.add(id(c))

        # 6) Everyone else farms
        for c in villagers:
            if id(c) not in assigned:
                environment.assign_group(c, "farm")
                assigned.add(id(c))

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon = environment.dragon
        self._attacked_yet(dragon)

        if dragon.hp <= 0:
            for c in components:
                environment.assign_group(c, "village")
            return

        steps_left = 30 - step
        warriors_here = [c for c in components
                         if c.role == "Warrior" and c.hp > 0]
        est = 3 * len(warriors_here)
        desperate = steps_left <= 12 and est * max(steps_left - 1, 1) < dragon.hp

        for c in components:
            if c.hp <= 0:
                environment.assign_group(c, "village")
            elif c.steps_since_meal >= 3:
                # head home now: 1 step travel, eat by ssm 5
                environment.assign_group(c, "village")
            elif c.role == "Warrior":
                environment.assign_group(c, "attack")
            elif desperate and c.steps_since_meal <= 2:
                # farmers fight in the endgame push
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")
```

**Key changes:**
1. **Reverted the assault trigger** to the conservative version (≥ 4 warriors / step 9) that achieved 100% — the aggressive 3-warrior trigger provoked the dragon too early.
2. **Kept the faster farmer surge:** farmers with ssm ≤ 2 (a slightly wider margin) are committed from step 14 when projections are short, speeding up kills.
3. **Buffer kept at `pop + 5`** — a middle ground between the safe and the hot breeding paces.