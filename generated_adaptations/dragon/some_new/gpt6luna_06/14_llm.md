The remaining failures point to food reserves being depleted by recruitment, leaving villagers unable to eat on schedule. This version protects wheat for meals due soon, keeps a Farmer working when the Dragon is not nearly dead, and recruits only from wheat left over after that reserve. It also returns Cave villagers at hunger 3, before they miss the time needed to travel home and eat.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        all_villagers = list(environment.warriors) + list(environment.farmers)
        population = len(all_villagers)
        warrior_count = len(environment.warriors)

        # Eat when there is wheat, prioritizing the hungriest. Do not assign
        # an unaffordable meal; keep that villager available for farming.
        remaining_wheat = wheat
        available = []
        eaters = []
        for villager in sorted(
            components,
            key=lambda v: v.steps_since_meal,
            reverse=True,
        ):
            if villager.steps_since_meal >= 3 and remaining_wheat >= 1:
                environment.assign_group(villager, "eat")
                eaters.append(villager)
                remaining_wheat -= 1
            else:
                available.append(villager)

        # Reserve wheat for villagers who will need meals shortly. Cave
        # villagers sent home at hunger 3 will be among those due soon.
        due_soon = sum(
            1 for villager in all_villagers
            if villager.steps_since_meal >= 2
        )
        future_reserve = max(0, due_soon - len(eaters))

        # Keep one healthy Farmer working until the Dragon is close to death.
        # This sustains meals and occasional Warrior recruitment without
        # permanently withholding the whole population from combat.
        farmers = [v for v in available if v.role == "Farmer"]
        farmer_to_keep = None
        if farmers and dragon_hp > 10 and (wheat < 30 or warrior_count == 0):
            farmer_to_keep = min(
                farmers,
                key=lambda v: v.steps_since_meal,
            )

        # Recruit from the remaining villagers only when the full spawn cost
        # and near-term meal reserve are both covered.
        candidates = [
            v for v in available
            if v is not farmer_to_keep
        ]
        candidates.sort(
            key=lambda v: (
                v.role != "Farmer",
                v.steps_since_meal,
            )
        )

        if (
            dragon_hp > 0
            and len(candidates) >= 2
            and remaining_wheat >= 12 + future_reserve
        ):
            pair = candidates[:2]
            for villager in pair:
                environment.assign_group(villager, "spawn warrior")
            recruited = set(pair)
        else:
            recruited = set()

        for villager in available:
            if villager is farmer_to_keep:
                environment.assign_group(villager, "farm")
            elif villager in recruited:
                continue
            else:
                environment.assign_group(villager, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Start the return journey before the villager becomes too hungry
            # to reach the Village and eat in time.
            if villager.steps_since_meal >= 3:
                environment.assign_group(villager, "village")
            else:
                environment.assign_group(villager, "attack")
```