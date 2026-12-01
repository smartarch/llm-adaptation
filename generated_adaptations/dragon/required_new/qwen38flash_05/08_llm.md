

Looking at the failures, all structural tests pass now—the only issue is the dragon surviving 30 steps. The previous logic was too conservative: it capped warriors-in-cave at 4 and required too many eating reserves before spawning, so warrior build-up was too slow and DPS gaps allowed the dragon to out-heal our damage.

**Improved approach:**
1. **Maintain ≥2 warriors attacking every step** after the first attack, so the dragon never regenerates (heal 5/step).
2. **Rotate warriors** by sending them out when `steps_since_meal >= 4`, ensuring each returns in time to eat (they'll be at ssm=5 on arrival, eat immediately).
3. **Aggressive spawning**: spawn warrior pairs whenever wheat exceeds 12 plus a small meal reserve, capped by maintaining ≥1 farmer farming.
4. **Early-game**: send the lone starting warrior(s) to cave immediately so attacks begin as soon as possible.
5. **End-game surge**: if dragon HP is low and we're running out of steps, dump extra farmers into the cave for emergency damage.
6. **Robust assignment safety-net** so nothing is left unassigned and eating never over-commits wheat.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        first_attack_done = dragon_hp < 100

        eaters = []
        others = []
        for c in components:
            if c.steps_since_meal >= 4:
                eaters.append(c)
            else:
                others.append(c)

        assigned = set()

        # Phase 1: Eating (limited by wheat). Surplus eaters must farm.
        num_eat = min(len(eaters), wheat)
        for i, c in enumerate(eaters):
            if i < num_eat:
                environment.assign_group(c, "eat")
            else:
                environment.assign_group(c, "farm")
            assigned.add(id(c))
        remaining_wheat = wheat - num_eat

        warriors = [c for c in others if c.role == "Warrior"]
        farmers = [c for c in others if c.role == "Farmer"]

        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        # Phase 2: Determine how many warriors to send to cave.
        # Goal: keep >=2 attacking at all times once combat starts, build up to ~6.
        total_warriors = len(environment.warriors) + len(warriors)
        if not first_attack_done:
            target_in_cave = min(2, len(warriors))
        elif dragon_hp <= 15:
            target_in_cave = len(warriors)  # surge
        else:
            target_in_cave = min(len(warriors), max(0, 5 - warriors_in_cave))

        # Prefer warriors with low steps_since_meal (can stay longer in cave)
        warriors.sort(key=lambda c: c.steps_since_meal)
        to_cave = warriors[:target_in_cave]
        to_cave_set = set(id(c) for c in to_cave)
        for c in to_cave:
            environment.assign_group(c, "cave")
            assigned.add(id(c))

        staying_warriors = [c for c in warriors if id(c) not in to_cave_set]

        # Phase 3: Spawning warriors aggressively while keeping farming capacity
        total_pop = len(environment.warriors) + len(environment.farmers)
        spawn_pool = staying_warriors + farmers

        while len(spawn_pool) >= 2 and remaining_wheat >= 12 + max(2, total_pop // 2):
            farmers_in_pool = sum(1 for c in spawn_pool if c.role == "Farmer")
            total_farmers_total = len(environment.farmers)
            # Keep at least 1 farmer actively farming if possible
            if total_farmers_total - (spawn_pool[:2].count(spawn_pool[0]) + spawn_pool[:2].count(spawn_pool[1])) <= 0 and farmers_in_pool <= 2:
                break
            if total_warriors >= 7:
                break
            environment.assign_group(spawn_pool[0], "spawn warrior")
            environment.assign_group(spawn_pool[1], "spawn warrior")
            assigned.add(id(spawn_pool[0]))
            assigned.add(id(spawn_pool[1]))
            remaining_wheat -= 12
            spawn_pool = spawn_pool[2:]

        # Phase 4: Remaining farmers farm; if dragon very low and many farmers,
        # send surplus to cave for emergency damage.
        emergency_threshold = 12 if not first_attack_done else 6
        if dragon_hp <= emergency_threshold and len(spawn_pool) > 3:
            extra = spawn_pool[2:]
            spawn_pool = spawn_pool[:2]
            for c in extra:
                environment.assign_group(c, "cave")
                assigned.add(id(c))

        for c in spawn_pool:
            environment.assign_group(c, "farm")
            assigned.add(id(c))

        # Safety net
        for c in components:
            if id(c) not in assigned:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif dragon_hp <= 5 and c.role == "Warrior":
                # surge: never leave, keep attacking
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "attack")
```