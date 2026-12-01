**Analysis:** Wins at step 29 are too slow — sustained damage of ~3/step barely beats the dragon's 100 HP within 30 steps, and dragon counterattacks whittle the force down. New plan: a **build-up phase** (everyone farms, spawn warrior pairs aggressively whenever wheat allows) followed by a **mass assault** with many warriors, plus farmers joining in the endgame. This concentrates damage into a short burst, minimizes exposure to the dragon's counterattacks, and doesn't depend on thin staggered rotations.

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

        self._attacked_yet(dragon)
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

        # 2) Determine phase. Build-up until we have an army, then assault.
        assault = (cave_attackers > 0 or n_warriors >= 4
                   or self._attacked_yet(dragon) or step >= 10)

        # 3) Spawning: keep breeding whenever the food buffer allows.
        #    Buffer covers 2 meals per villager + travel margin.
        buffer = pop + 6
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

        # 4) Send fed, healthy warriors to the cave during the assault phase.
        if assault:
            fed = [c for c in rest if c.role == "Warrior"
                   and c.steps_since_meal <= 1 and c.hp > 1]
            # send at most 2 per step -> natural staggering of food cycles
            for c in fed[:2]:
                environment.assign_group(c, "cave")
                assigned.add(id(c))

            # 5) Endgame: if we can't finish in time, throw farmers in too.
            steps_left = 30 - step
            est = 3 * cave_attackers + 3 * min(2, len(fed))  # + arrivals
            if est * max(steps_left - 1, 1) < dragon.hp:
                fed_farmers = [c for c in rest if c.role == "Farmer"
                               and c.steps_since_meal <= 1 and c.hp > 1]
                for c in fed_farmers:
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
        desperate = est * max(steps_left - 1, 1) < dragon.hp

        for c in components:
            if c.hp <= 0:
                environment.assign_group(c, "village")
            elif c.steps_since_meal >= 3:
                # must head home now: 1 step travel, then eat by ssm 5
                environment.assign_group(c, "village")
            elif c.role == "Warrior":
                environment.assign_group(c, "attack")
            elif desperate and c.steps_since_meal <= 2:
                # farmers fight in the endgame push (they can eat after)
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")
```

**Key changes:**
1. **Build-up phase:** no one attacks until we have ≥ 4 warriors (or step 10 / dragon already provoked). All wheat goes into rapid warrior breeding (a pair per step when affordable), so the assault is carried out by a large force instead of a thin trickle that loses an attrition race against regeneration.
2. **Assault phase:** up to 2 fed warriors per step depart for the cave; each attacks for 3 steps (ssm 0–2), then heads home and eats by ssm 5 — safe margin against starvation.
3. **Endgame math every step:** if estimated damage (3 × current + inbound attackers × remaining steps) can't finish the dragon, fed farmers are committed as 1-damage reinforcements both from the village and within the cave.