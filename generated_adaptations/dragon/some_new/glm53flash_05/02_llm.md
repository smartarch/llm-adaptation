## Strategy

**Overview:**
- **Cave:** Warriors attack unless they are about to starve (steps_since_meal ≥ 5 → send home to eat, since starving villagers deal no damage and die). Farmers in the cave attack only when useful; they return home if starving.
- **Village:**
  - Anyone with steps_since_meal ≥ 4 (safety buffer) eats first, but only if wheat is available; otherwise they must farm.
  - Farmers farm to build up wheat reserves.
  - When wheat is plentiful (≥ 30), spare villagers (farmers without imminent need to farm) go to the cave to help finish the Dragon.
  - When wheat is very high (≥ 34), pairs are assigned to spawn new villagers (warriors preferred, then farmers) to accelerate the hunt.
  - When the Dragon is nearly dead (hp ≤ 15), everyone healthy in the village rushes to the cave.
- Buffers are chosen so no villager ever reaches 6 consecutive steps without eating (eating at 4 leaves margin, and hungry cave villagers get pulled back at 5).

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_cave(self, components, environment, group_ids, step: int):
        ids = {g: i for i, g in enumerate(group_ids)}
        for v in components:
            # starving villagers can't damage the dragon -> send home to eat
            if v.steps_since_meal >= 5:
                environment.assign_group(v, ids["village"])
            else:
                environment.assign_group(v, ids["attack"])

    def assign_in_village(self, components, environment, group_ids, step: int):
        ids = {g: i for i, g in enumerate(group_ids)}
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        # everyone heading to the cave gets sent there
        cave_bound = []
        # decide eating / working for each villager
        assignments = []
        for v in components:
            hungry = v.steps_since_meal >= 4
            starving_risk = v.steps_since_meal >= 5
            if hungry and wheat > 0:
                assignments.append((v, "eat"))
                wheat -= 1
            elif starving_risk:
                # no wheat: must farm to produce food
                assignments.append((v, "farm"))
            elif dragon_hp <= 15 and v.steps_since_meal <= 3:
                # finish the dragon off
                assignments.append((v, "cave"))
            elif v.role == "Warrior":
                assignments.append((v, "cave"))
            elif wheat >= 30:
                # plenty of wheat: farmers help attack
                assignments.append((v, "cave"))
            else:
                assignments.append((v, "farm"))

        # spawn new villagers with remaining wheat (needs 2 villagers each)
        remaining_wheat = environment.farm.wheat - sum(1 for _, g in assignments if g == "eat")
        # prefer spawning warriors, then farmers
        spawn_candidates = [v for v, g in assignments if g == "farm"]
        spawn_wish = []
        if remaining_wheat >= 12:
            spawn_wish.append("spawn warrior")
        if remaining_wheat >= 22:
            spawn_wish.append("spawn farmer")

        idx = 0
        for wish in spawn_wish:
            need = 2
            used = []
            while idx < len(spawn_candidates) and len(used) < need:
                used.append(spawn_candidates[idx])
                idx += 1
            if len(used) == need:
                for v in used:
                    assignments = [(vv, g) for vv, g in assignments if vv is not v]
                    assignments.append((v, wish))

        for v, g in assignments:
            environment.assign_group(v, ids[g])
```