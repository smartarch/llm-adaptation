**Strategy description:**

- **Eating:** Every villager is tracked; since attributes don't update within a step, I keep my own memory of what each villager did last step and their `steps_since_meal` value. A villager is sent to "eat" (in the village) when `steps_since_meal >= 4` (buffer before the starvation threshold of 6). If a villager in the cave is at risk of starving, they travel back to the village instead of attacking, since starving villagers deal no damage anyway.
- **Killing the dragon:** Warriors are the attackers. Once the dragon has been attacked (regeneration active), all able warriors stay in the cave attacking. Farmers are not sent to the cave (weak attackers, die easily).
- **Economy:** Farmers stay in the village and farm. When wheat is plentiful and the warrior population is low, two warriors are put in the "spawn warrior" group to breed more attackers (occasionally a farmer pair for "spawn farmer" to sustain food production).
- **Safety:** If all warriors are dead or the dragon hasn't been attacked yet, we keep building up wheat/warriors before committing; starving villagers never attack.

```py
import generated_adaptations.base_classes.dragon as base


class SmartAdaptation(base.DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # memory: component id -> (last steps_since_meal observed, last group)
        self.memory = {}
        self.dragon_attacked = False
        self.prev_dragon_hp = 100

    def _update_memory(self, components, group_name):
        for c in components:
            self.memory[id(c)] = (c.steps_since_meal, group_name)

    def _assign(self, components, environment, groups):
        dragon = environment.dragon
        if dragon.hp < self.prev_dragon_hp:
            self.dragon_attacked = True
        self.prev_dragon_hp = dragon.hp

        wheat = environment.farm.wheat
        warriors = list(environment.warriors)
        n_warriors = len(warriors)
        n_farmers = len(environment.farmers)
        dragon_alive = dragon.hp > 0

        farmers = [c for c in components if c.role == "Farmer"]
        warrs = [c for c in components if c.role == "Warrior"]

        assigned = set()

        # 1) Hungry villagers must eat (in village) or head home (in cave)
        for c in components:
            if c.steps_since_meal >= 4:
                if "eat" in groups:
                    environment.assign_group(c, "eat")
                    assigned.add(id(c))
                elif "village" in groups:
                    environment.assign_group(c, "village")
                    assigned.add(id(c))

        if not dragon_alive:
            # everyone else farms / goes home
            for c in components:
                if id(c) not in assigned:
                    if "farm" in groups:
                        environment.assign_group(c, "farm")
                    elif "village" in groups:
                        environment.assign_group(c, "village")
                    assigned.add(id(c))
            return

        if "attack" in groups:
            # CAVE assignment: warriors that can fight keep attacking
            for c in warrs:
                if id(c) not in assigned:
                    if c.hp > 1:
                        environment.assign_group(c, "attack")
                    else:
                        environment.assign_group(c, "village")
                    assigned.add(id(c))
            # farmers in cave: return to village
            for c in farmers:
                if id(c) not in assigned:
                    environment.assign_group(c, "village")
                    assigned.add(id(c))
            return

        # VILLAGE assignment
        # 2) Spawning: keep a breeding pair if we can afford it
        want_warriors = n_warriors < 6
        want_farmers = n_farmers < 6

        # spawn warriors from warriors (if we have >= 2 spare and wheat)
        spawn_w = []
        if want_warriors and wheat >= 12 + 10 and len(warrs) - sum(
            1 for c in warrs if id(c) in assigned) >= 2 and n_warriors + n_farmers >= 4:
            spawn_w = [c for c in warrs if id(c) not in assigned][:2]
            for c in spawn_w:
                environment.assign_group(c, "spawn warrior")
                assigned.add(id(c))

        # spawn farmers from farmers
        spawn_f = []
        if want_farmers and wheat >= 10 + 10 and n_farmers >= 2 and len(spawn_w) == 0:
            spawn_f = [c for c in farmers if id(c) not in assigned][:2]
            for c in spawn_f:
                environment.assign_group(c, "spawn farmer")
                assigned.add(id(c))

        # 3) If we have attackers in the cave already, some warriors may go cave
        attackers = sum(1 for w in warriors if w.location == "Cave")
        if attackers == 0 and self.dragon_attacked:
            # send up to 2 warriors to cave
            sent = 0
            for c in warrs:
                if id(c) not in assigned and sent < 2 and c.hp > 1:
                    environment.assign_group(c, "cave")
                    assigned.add(id(c))
                    sent += 1
        elif attackers > 0 and len(warrs) > 2:
            # reinforce with at most one warrior at a time
            for c in warrs:
                if id(c) not in assigned and c.hp > 1:
                    environment.assign_group(c, "cave")
                    assigned.add(id(c))
                    break

        # 4) Everyone else farms
        for c in components:
            if id(c) not in assigned:
                environment.assign_group(c, "farm")
                assigned.add(id(c))

    def assign_in_village(self, components, environment, group_ids, step):
        self._update_memory(components, "village")
        self._assign(components, environment, group_ids)

    def assign_in_cave(self, components, environment, group_ids, step):
        self._update_memory(components, "cave")
        self._assign(components, environment, group_ids)
```