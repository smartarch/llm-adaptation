

# Adaptation Strategy: Dragon Hunt

## Strategy Description

The strategy operates in phases:

1. **Build Phase (Steps 0-3):** Farmers produce wheat, warriors go to cave. If wheat is sufficient, spawn additional warriors.
2. **Attack Phase (Steps 4+):** Warriors attack the dragon continuously. Farmers produce wheat for food and spawning. Extra farmers go to the cave to deal 1 damage each.

**Eating Management:** Villagers with `steps_since_meal >= 4` are prioritized to eat. In the cave, warriors at `steps_since_meal >= 3` go to the village for an eating trip (travel → eat → travel back, 3 steps), maintaining ~4/7 uptime.

**Attack Scheduling:** We target 5-6 warriors in the cave for continuous attacks (avoiding dragon regen since at least one villager attacks every step). With 4-5 simultaneous attackers dealing 12-15 damage/step, the dragon (100 HP) dies in ~8-9 attack rounds.

**Key decisions:**
- Warriors are sent to cave immediately (3 damage vs 1 from farmers)
- 2 farmers minimum farm to sustain wheat (5 wheat/step each covers food for ~30 villagers)
- Extra villagers go to cave to add damage or stay farming for surplus
- Spawning only occurs early (steps 0-4) when wheat permits

## Code

```py
class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat

        # Priority 1: Prevent starvation
        eaters = []
        others = []
        for c in components:
            if c.steps_since_meal >= 4:
                eaters.append(c)
            else:
                others.append(c)

        for c in eaters:
            environment.assign_group(c, "eat")

        if not others:
            return

        # State assessment
        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        warriors_here = [c for c in others if c.role == "Warrior"]
        farmers_here = [c for c in others if c.role == "Farmer"]

        # Determine minimum farmers needed for food (1 farmer feeds ~5 villagers at 5 wheat/step)
        # But we also want surplus for spawning. Keep at least 2 farming.
        min_farmers = 2

        farm_list = []
        cave_list = []
        spawn_w_list = []

        # Warriors: always go to cave to attack (3 damage).
        # Exception: very early and desperate for wheat, farm briefly.
        for c in warriors_here:
            if step <= 1 and wheat < 3:
                farm_list.append(c)
            else:
                cave_list.append(c)

        # Farmers: keep min_farmers farming, extras go to cave (1 dmg) or spawn warriors
        farmers_for_farm = []
        farmers_extras = []

        for i, c in enumerate(farmers_here):
            if i < min_farmers:
                farmers_for_farm.append(c)
            else:
                farmers_extras.append(c)

        # Use extra farmers for spawning warriors early if wheat allows
        # Spawning requires pairs (2 villagers -> 1 new warrior, costs 12 wheat)
        if step < 5 and wheat >= 14 and len(farmers_extras) >= 2 and total_warriors < 6:
            # Form a spawn pair
            spawn_w_list.append(farmers_extras.pop(0))
            spawn_w_list.append(farmers_extras.pop(0))

        # Remaining extra farmers: go to cave to deal 1 damage, or farm for surplus
        for c in farmers_extras:
            if wheat < 8:
                farmers_for_farm.append(c)
            elif warriors_in_cave < 4:
                cave_list.append(c)
            else:
                farmers_for_farm.append(c)

        # Assign all components explicitly
        for c in farm_list + farmers_for_farm:
            environment.assign_group(c, "farm")
        for c in cave_list:
            environment.assign_group(c, "cave")
        for c in spawn_w_list:
            environment.assign_group(c, "spawn warrior")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # In cave: attack, stay (cave), or go to village to eat
        attack_list = []
        stay_list = []
        village_list = []

        for c in components:
            if c.steps_since_meal >= 3:
                # Must go to village to eat soon (travel + eat + travel = 3 steps)
                # This keeps sc below 6 when they return
                village_list.append(c)
            else:
                attack_list.append(c)

        # If nobody would be attacking, we might want to let one warrior
        # with sc=3 stay and attack (still safe for one more step)
        # But this is a minor optimization; with 5+ warriors, we always have attackers.
        # If all would go to village, keep the one with lowest sc to attack.
        if not attack_list and village_list:
            # Keep the one with lowest steps_since_meal to attack
            village_list.sort(key=lambda c: c.steps_since_meal)
            if village_list[0].steps_since_meal < 5:
                attack_list.append(village_list.pop(0))

        for c in attack_list:
            environment.assign_group(c, "attack")
        for c in stay_list:
            environment.assign_group(c, "cave")
        for c in village_list:
            environment.assign_group(c, "village")
```