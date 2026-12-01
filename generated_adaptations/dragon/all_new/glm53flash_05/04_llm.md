**Changes:**

1. **Cave → threshold 4:** travel takes one step, so a villager with `steps_since_meal == 4` must start moving now (arrives at 5, eats at 5, never hits 6). This fixes the starvation failures.
2. **Village eating threshold 5:** they arrive hungry and eat immediately.
3. **Farmers stay in the Village** (farming/spawning) — only warriors attack, per the optional hints.
4. **Aggressive spawning:** when there are fewer than 5 villagers and wheat covers cost + 1 meal reserve, pair up farmers to spawn (warrior first if none exist). This grows the attack force to actually kill the Dragon in time.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        total_villagers = len(environment.warriors) + len(environment.farmers)
        warriors = len(environment.warriors)

        # Reserve one meal per villager
        reserve = total_villagers
        spendable = wheat - reserve

        spawned_farmer = False
        spawned_warrior = False
        assigned_to_spawn = 0

        # Eat anything hungry enough (arrivals from cave come with 5)
        hungry = [c for c in components if c.steps_since_meal >= 5]
        for c in hungry:
            environment.assign_group(c, "eat")

        rest = [c for c in components if c.steps_since_meal < 5]

        # Decide spawns first: need 2 components per spawn
        want_warrior_spawn = warriors == 0 or (total_villagers < 5 and spendable >= 12)
        want_farmer_spawn = total_villagers < 5 and spendable >= 10 and not want_warrior_spawn

        for c in rest:
            if c.role == "Warrior":
                environment.assign_group(c, "cave")
                continue
            # Farmers: spawn / farm
            if want_warrior_spawn and not spawned_warrior and assigned_to_spawn < 2:
                environment.assign_group(c, "spawn warrior")
                assigned_to_spawn += 1
                if assigned_to_spawn == 2:
                    spawned_warrior = True
                    spendable -= 12
                    assigned_to_spawn = 0
                continue
            if want_farmer_spawn and not spawned_farmer and assigned_to_spawn < 2:
                environment.assign_group(c, "spawn farmer")
                assigned_to_spawn += 1
                if assigned_to_spawn == 2:
                    spawned_farmer = True
                    spendable -= 10
                    assigned_to_spawn = 0
                continue
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Travel takes 1 step: at 4 they must leave now to eat at 5
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```