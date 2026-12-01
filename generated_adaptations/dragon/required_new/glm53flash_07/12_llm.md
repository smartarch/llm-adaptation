**Analysis:** Wins at ~24 steps are limited by the late assault start and conservative spawn pacing. Improvements: start the assault as soon as ~3 warriors exist (chip damage early is nearly free — 3 dmg/step vs 5 HP regen only matters during gaps), send up to 3 fed warriors per step, tighten the wheat buffer so breeding isn't starved of action, and commit farmers earlier (from step ~18) when projections look short. Also stop spawning farmers after the early phase — more warriors, fewer mouths.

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

        # 2) Assault phase: start as soon as we have a small force.
        assault = (n_warriors >= 3 or cave_attackers > 0
                   or attacked or step >= 8)

        # 3) Spawning with a lean buffer (buffer = pop + 4):
        #    prioritize warriors, top up farmers only early.
        buffer = pop + 4
        spawned = False
        if n_warriors < 10 and wheat >= 12 + buffer:
            pool = farmers if len(farmers) >= 2 else (warriors + farmers)
            if len(pool) >= 2:
                for c in pool[:2]:
                    environment.assign_group(c, "spawn warrior")
                    assigned.add(id(c))
                spawned = True
        if not spawned and step <= 8 and n_farmers < 4 and wheat >= 10 + buffer:
            pool = farmers + warriors
            if len(pool) >= 2:
                for c in pool[:2]:
                    environment.assign_group(c, "spawn farmer")
                    assigned.add(id(c))

        rest = [c for c in villagers if id(c) not in assigned]

        # 4) Assault: send up to 3 fed warriors per step.
        if assault:
            fed = [c for c in rest if c.role == "Warrior"
                   and c.steps_since_meal <= 1 and c.hp > 1]
            for c in fed[:3]:
                environment.assign_group(c, "cave")
                assigned.add(id(c))

            # 5) Endgame from step 16: commit farmers if projections are short.
            steps_left = 30 - step
            if step >= 16:
                est = 3 * (cave_attackers + min(3, len(fed)))
                if est * max(steps_left - 1, 1) < dragon.hp:
                    for c in rest:
                        if c.role == "Farmer" and c.steps_since_meal <= 1 and c.hp > 1:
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
1. **Earlier assault:** begins with 3 warriors instead of 4 (or step 8 instead of 10), so chip damage starts accumulating sooner.
2. **Faster reinforcement:** up to 3 fed warriors per step depart (was 2), and the wheat buffer shrank from `2*pop + 6` to `pop + 4`, letting breeding run hotter while still covering meals.
3. **Farmer surge earlier:** the "throw farmers at the dragon" trigger now fires from step 16 whenever projections are short (instead of relying on a late endgame), converting surplus food production into direct damage.
4. Cave-side desperation threshold loosened to `steps_left <= 12` so farmers already in the cave join the fight sooner.