**Strategy description:**

- **In the Cave:** everyone attacks the Dragon (needed continuously, since the Dragon regenerates 5 HP per unattacked step). Any villager with `steps_since_meal >= 5` is sent back to the Village so they can eat next step (travel takes one step, so they arrive just in time before starving at 6).
- **In the Village:**
  1. Villagers with `steps_since_meal >= 5` eat first (starvation prevention).
  2. Otherwise, if wheat is plentiful (>= 26), spawn warriors (2 per pair, strongest attackers) to grow the attack force; if wheat is very high (>= 30) also top up with farmers.
  3. Remaining villagers split: warriors (the better fighters) go to the Cave; farmers stay on the farm if wheat is below a safety threshold (must cover food + future spawns), otherwise a farmer also heads to the Cave to help attack.
- Wheat buffer accounts for meal consumption during travel steps.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        total_villagers = len(environment.warriors) + len(environment.farmers)
        # Rough food upkeep for the coming steps
        food_reserve = total_villagers * 3
        spawn_budget = wheat - food_reserve

        spawned_farmer = False
        spawned_warrior = False

        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "eat")
                continue

            # Prefer spawning warriors (best attackers) when rich
            if not spawned_warrior and spawn_budget >= 12 + 6:
                environment.assign_group(c, "spawn warrior")
                spawned_warrior = True
                spawn_budget -= 12
                continue
            if not spawned_farmer and spawn_budget >= 10 + 6:
                environment.assign_group(c, "spawn farmer")
                spawned_farmer = True
                spawn_budget -= 10
                continue

            if c.role == "Warrior":
                # Warriors are the main attack force
                environment.assign_group(c, "cave")
            else:
                # Farmers keep farming until wheat reserve is comfortable,
                # then join the assault
                if wheat < 20:
                    environment.assign_group(c, "farm")
                else:
                    environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= 5:
                # Travel back so they can eat next step (before starving at 6)
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```