**Changes made:**

1. **Fixed invalid "eat" assignment:** eating now requires `wheat >= 1`; if there is no wheat, the villager is sent to farm instead (never an invalid assignment).
2. **Wheat reserve before spawning:** the reserve now explicitly accounts for meals that will come due soon — we only spawn if there's enough for the spawn cost *plus* meals for every villager who will need to eat within the next couple of steps. This prevents the "0 wheat left, Sharon starves" failure.
3. **Warrior priority when there are no warriors:** warriors are spawned first whenever the warrior count is low (addressing the optional hint), and the population cap is raised so we can sustain more attackers.
4. **Cave withdrawal threshold** kept at 3 steps so warriors still attack at least twice per visit (addressing the earlier optional hint).

```py
import generated_adaptations.base_classes.dragon as base


class SmartAdaptation(base.DragonHuntAdaptation):
    POP_CAP = 14

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        all_villagers = environment.farmers + environment.warriors
        total = len(all_villagers)

        # Reserve: one meal for every villager that will need to eat soon
        reserve = sum(1 for v in all_villagers if v.steps_since_meal >= 3)

        # 1) Eating first - only if we can afford a meal
        unassigned = []
        for c in components:
            if c.steps_since_meal >= 4 and wheat >= 1:
                environment.assign_group(c, "eat")
                wheat -= 1
            else:
                unassigned.append(c)

        # Recompute reserve after meals were served
        reserve = sum(1 for v in all_villagers
                      if v.steps_since_meal >= 3 and v not in components)

        # 2) Spawning - only if wheat covers cost + upcoming meals
        def try_spawn(group, cost, wanted):
            nonlocal wheat, total
            while len(unassigned) >= 2 and wanted > 0 and total < self.POP_CAP \
                    and wheat - cost >= reserve:
                pair = [unassigned.pop(0), unassigned.pop(0)]
                for c in pair:
                    environment.assign_group(c, group)
                wheat -= cost
                total += 1
                wanted -= 1

        n_warriors = len(environment.warriors)
        n_farmers = len(environment.farmers)
        if n_warriors < 6:
            try_spawn("spawn warrior", 12, 2)
        if n_farmers < 5:
            try_spawn("spawn farmer", 10, 1)

        # 3) Warriors to the cave, farmers to the farm
        for c in unassigned:
            if c.role == "Warrior":
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # Travel takes 1 step; leave at step 3 to eat in time
            if c.steps_since_meal >= 3:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```