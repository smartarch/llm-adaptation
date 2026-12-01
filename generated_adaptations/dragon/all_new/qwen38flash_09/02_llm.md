

## Strategy Description

My adaptation strategy focuses on:

1. **Warrior-priority spawning**: In early game, aggressively spawn warriors (higher DPS) using excess villagers, while maintaining a minimum wheat production from farmers.

2. **Sustained attack with starvation rotation**: Warriors in the cave attack the dragon continuously. Those with `steps_since_meal >= 4` are sent to the village to eat (they'll arrive with sm=5 and eat, avoiding starvation). Those with very low HP (≤1) also retreat.

3. **Wheat economy**: Farmers farm to produce wheat needed for eating and spawning. Only 1-2 farmers are kept farming; excess farmers go to cave for marginal damage. Farming priority increases when wheat reserves are low.

4. **Continuous coverage**: By only rotating villagers who truly need to eat, we maximize the number of attackers in the cave at any step, ensuring the dragon never gets free regeneration.

5. **HP preservation**: Low-HP villagers retreat to village before they die (dragon hits all in cave 40% of the time, and eats one 20% of the time).

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        eat_list = []
        spawn_warrior_list = []
        farm_list = []
        cave_list = []
        assigned_ids = set()

        # Priority 1: Villagers who must eat (sm >= 4 means next step could be sm=5, then 6=starve)
        for c in components:
            if c.steps_since_meal >= 4:
                eat_list.append(c)
                assigned_ids.add(id(c))

        remaining = [c for c in components if id(c) not in assigned_ids]

        # Priority 2: Spawn warriors (early/mid game, if wheat allows)
        total_wheat = environment.farm.wheat
        num_farmers_in_village = sum(1 for c in remaining if c.role == "Farmer")

        if total_wheat >= 12 and step < 18 and num_farmers_in_village >= 3:
            # Use 2 villagers to spawn a warrior; prefer farmers as spawn material
            spawn_cands = sorted(
                remaining,
                key=lambda c: (0 if c.role == "Farmer" else 1, -c.steps_since_meal),
            )
            # Make sure at least 1 farmer stays to farm after spawning
            potential_spawn = spawn_cands[:2]
            remaining_farmers = [
                c for c in remaining
                if c.role == "Farmer" and c not in potential_spawn
            ]
            if len(remaining_farmers) >= 1 or total_wheat >= 25:
                spawn_warrior_list = potential_spawn
                for c in spawn_warrior_list:
                    assigned_ids.add(id(c))
                remaining = [c for c in remaining if id(c) not in assigned_ids]

        # Priority 3: Farm - keep minimum farmers for wheat sustainability
        # Determine how many farmers to keep farming
        warriors_remaining = [c for c in remaining if c.role == "Warrior"]
        farmers_remaining = [c for c in remaining if c.role == "Farmer"]

        # Need wheat for: eating (~1/step per villager cycle), spawning (12 per warrior)
        farm_need = 1
        if total_wheat < 12:
            farm_need = min(2, len(farmers_remaining))
        elif total_wheat < 25:
            farm_need = min(2, len(farmers_remaining))

        farmers_to_farm = farmers_remaining[:farm_need]
        farmers_excess = farmers_remaining[farm_need:]

        # Priority 4: Send warriors to cave (they are the main DPS)
        for c in warriors_remaining:
            cave_list.append(c)
            assigned_ids.add(id(c))

        # Priority 5: Send excess farmers to cave only if wheat is plentiful
        if total_wheat > 18:
            for c in farmers_excess:
                cave_list.append(c)
                assigned_ids.add(id(c))
        else:
            # Keep them farming
            farmers_to_farm.extend(farmers_excess)

        for c in farmers_to_farm:
            if id(c) not in assigned_ids:
                farm_list.append(c)
                assigned_ids.add(id(c))

        # Final safety: assign any unassigned components to farm
        for c in components:
            if id(c) not in assigned_ids:
                farm_list.append(c)
                assigned_ids.add(id(c))

        # Execute assignments
        for c in eat_list:
            environment.assign_group(c, "eat")
        for c in spawn_warrior_list:
            environment.assign_group(c, "spawn warrior")
        for c in farm_list:
            environment.assign_group(c, "farm")
        for c in cave_list:
            environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step):
        go_village = []
        attack = []
        stay_cave = []

        for c in components:
            # Priority 1: Must go eat (travel takes 1 step; arrive with sm <= 5, eat next step)
            if c.steps_since_meal >= 4:
                go_village.append(c)
            # Priority 2: Too fragile - dragon hits 40% of the time for 1 dmg, 20% eats one
            elif c.hp <= 2:
                go_village.append(c)
            # Priority 3: Attack the dragon (maximize DPS, prevent regen)
            else:
                attack.append(c)

        for c in go_village:
            environment.assign_group(c, "village")
        for c in attack:
            environment.assign_group(c, "attack")
        for c in stay_cave:
            environment.assign_group(c, "cave")

        # Safety: ensure all components are assigned (they should be covered above)
        assigned = set(id(c) for c in go_village + attack + stay_cave)
        for c in components:
            if id(c) not in assigned:
                environment.assign_group(c, "attack")
```