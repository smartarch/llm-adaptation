## Strategy

**Village:** villagers who are hungry (`steps_since_meal >= 4`) eat. Warriors with enough HP go to the cave; everyone else farms. If there is a large wheat surplus, pairs of farmers are assigned to spawn warriors (only if enough wheat for a pair, and we keep enough left for food).

**Cave:** villagers attack the dragon. Hungry ones (`steps_since_meal >= 4`, since travel takes a step, so they arrive before starving) return to the village to eat. Severely wounded villagers also retreat briefly (less importantly). While the dragon is being attacked, everyone attacks to out-damage its 5 HP/step regeneration (needs > 5 damage/step, so we need at least 2 warriors attacking — we prioritize spawning warriors).

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        # count how many villagers will be in village next step approx (those not sent to cave)
        spawn_pairs_used = 0
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "eat")
                continue
            if c.role == "Warrior" and c.hp >= 5:
                environment.assign_group(c, "cave")
                continue
            # Farmers and wounded warriors farm
            # Occasionally spawn new warriors from surplus farmers
            if (
                c.role == "Farmer"
                and wheat - spawn_pairs_used * 12 - 10 >= 20  # keep buffer for food
                and environment.dragon.hp > 0
            ):
                spawn_pairs_used += 1
                environment.assign_group(c, "spawn warrior")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # travel takes 1 step; starving starts after 6 steps without food
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```