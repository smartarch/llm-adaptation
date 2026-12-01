**Analysis:** The failures come from the "all out at step ≥ 25" endgame overriding the eating constraint — hungry villagers (ssm ≥ 4) must head home, always. Also, to be safe I'll send warriors home already at ssm ≥ 3 (travel takes a step, so they can eat at ssm 5). To keep the win rate up, I'll reinforce the cave more aggressively instead: any fed warrior (ssm ≤ 1) is sent to the cave so shifts overlap naturally.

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
        farm = environment.farm
        attacked = self._attacked_yet(dragon)
        wheat = farm.wheat

        warriors_all = list(environment.warriors)
        farmers_all = list(environment.farmers)
        n_warriors = len(warriors_all)
        n_farmers = len(farmers_all)
        cave_attackers = sum(1 for w in warriors_all
                             if w.location == "Cave" and w.hp > 0)

        villagers = list(components)
        assigned = set()

        # 1) Hungry villagers eat first
        for c in villagers:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                assigned.add(id(c))

        rest = [c for c in villagers if id(c) not in assigned]

        # 2) Spawn warriors early while wheat allows (keep a food buffer)
        pop = n_warriors + n_farmers
        if (dragon.hp > 0 and step <= 16 and n_warriors < 6
                and wheat >= 12 + 2 * pop + 6):
            farmers = [c for c in rest if c.role == "Farmer"]
            warriors = [c for c in rest if c.role == "Warrior"]
            pool = farmers if len(farmers) >= 2 else warriors + farmers
            for c in pool[:2]:
                environment.assign_group(c, "spawn warrior")
                assigned.add(id(c))

        rest = [c for c in villagers if id(c) not in assigned]

        # 2b) Keep the food engine alive
        if (dragon.hp > 0 and step <= 12 and n_farmers < 3
                and wheat >= 10 + 2 * pop + 6):
            farmers = [c for c in rest if c.role == "Farmer"]
            warriors = [c for c in rest if c.role == "Warrior"]
            pool = farmers if len(farmers) >= 2 else warriors + farmers
            for c in pool[:2]:
                environment.assign_group(c, "spawn farmer")
                assigned.add(id(c))

        rest = [c for c in villagers if id(c) not in assigned]

        # 3) Send fed, healthy warriors to the cave (they rotate back to eat)
        if dragon.hp > 0 and (attacked or cave_attackers > 0 or step >= 3):
            warriors = [c for c in rest
                        if c.role == "Warrior" and c.steps_since_meal <= 1
                        and c.hp > 1]
            warriors.sort(key=lambda c: c.steps_since_meal)
            for w in warriors:
                environment.assign_group(w, "cave")
                assigned.add(id(w))

        # 4) Everyone else farms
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

        for c in components:
            if c.role == "Warrior" and c.hp > 0 and c.steps_since_meal <= 2:
                environment.assign_group(c, "attack")
            else:
                # hungry / weak villagers / farmers: go home (travel takes
                # one step, so they can eat by ssm 5 at the latest)
                environment.assign_group(c, "village")
```

**Key changes:**
1. Removed the endgame override that kept starving warriors in the cave — the eating constraint now always takes priority.
2. Cave warriors head home at ssm ≥ 3, guaranteeing they eat by ssm 5 (one step travel + eat), with a full step of margin before the 6-step starvation limit.
3. Compensated for the earlier rotations by sending every fed (ssm ≤ 1) healthy warrior from the village to the cave, keeping attack pressure continuous while warriors cycle between cave and village.