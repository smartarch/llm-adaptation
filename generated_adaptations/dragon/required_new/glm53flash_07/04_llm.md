**Analysis:** The dragon regenerates 5 HP/step unless it's attacked every step, so the key is (a) keeping at least one attacker in the cave at all times, (b) rotating warriors home to eat before they starve (they must leave by `steps_since_meal == 4` so they can eat after the 1-step travel), and (c) spawning enough warriors early (while farming) so cumulative damage reaches 100 within 30 steps. Staggering warrior departures by ~3 steps keeps the attack continuous.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.initial_dragon_hp = None
        self.delay_until = {}   # component id -> step before which it stays in village

    # ---------- helpers ----------

    def _attacked_yet(self, dragon):
        if self.initial_dragon_hp is None:
            self.initial_dragon_hp = dragon.hp
        return dragon.hp < self.initial_dragon_hp

    def _pick_spawn_pair(self, candidates, prefer_farmers):
        farmers = [c for c in candidates if c.role == "Farmer"]
        warriors = [c for c in candidates if c.role == "Warrior"]
        pool = farmers if (prefer_farmers and len(farmers) >= 2) else (warriors + farmers)
        if len(pool) < 2:
            pool = farmers + warriors
        return pool[:2] if len(pool) >= 2 else []

    # ---------- main ----------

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

        # 1) Eating first (must eat every <=5 steps; eat at ssm>=4 for safety)
        for c in villagers:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                assigned.add(id(c))

        rest = [c for c in villagers if id(c) not in assigned]
        farmers = [c for c in rest if c.role == "Farmer"]
        warriors = [c for c in rest if c.role == "Warrior"]

        # 2) Spawning warriors (early only; keep food buffer)
        pop = n_warriors + n_farmers
        if (dragon.hp > 0 and step <= 16 and n_warriors < 6
                and wheat >= 12 + 2 * pop + 6):
            pair = self._pick_spawn_pair(rest, prefer_farmers=True)
            for c in pair:
                environment.assign_group(c, "spawn warrior")
                assigned.add(id(c))

        rest = [c for c in villagers if id(c) not in assigned]
        farmers = [c for c in rest if c.role == "Farmer"]
        warriors = [c for c in rest if c.role == "Warrior"]

        # 2b) Keep the food engine alive: spawn farmers if we run low
        if (dragon.hp > 0 and step <= 12 and n_farmers < 3
                and wheat >= 10 + 2 * pop + 6):
            pair = self._pick_spawn_pair(rest, prefer_farmers=True)
            for c in pair:
                environment.assign_group(c, "spawn farmer")
                assigned.add(id(c))

        rest = [c for c in villagers if id(c) not in assigned]
        farmers = [c for c in rest if c.role == "Farmer"]
        warriors = [c for c in rest if c.role == "Warrior"]

        # 3) Send healthy, fed warriors to the cave (staggered)
        if dragon.hp > 0 and (attacked or cave_attackers > 0 or step >= 3):
            fresh = [w for w in warriors if w.steps_since_meal <= 2 and w.hp > 1]
            fresh.sort(key=lambda c: id(c))
            sent = 0
            for i, w in enumerate(fresh):
                if self.delay_until.get(id(w), 0) > step:
                    continue  # keep back for staggering (treated as farmer below)
                if cave_attackers + sent >= 1 and sent >= 2:
                    # stagger the rest by 3 steps so attacks overlap in shifts
                    self.delay_until[id(w)] = step + 3
                    continue
                environment.assign_group(w, "cave")
                assigned.add(id(w))
                sent += 1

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

        all_out = step >= 25  # endgame: throw everything at the dragon
        for c in components:
            hungry = c.steps_since_meal >= 4
            if c.role == "Warrior" and c.hp > 0:
                if all_out or not hungry:
                    environment.assign_group(c, "attack")
                else:
                    environment.assign_group(c, "village")
            else:
                # farmers only attack in the desperate endgame
                if all_out and c.hp > 0:
                    environment.assign_group(c, "attack")
                else:
                    environment.assign_group(c, "village")
```