The main throughput problem was sending Cave villagers home at hunger 3 and feeding Village villagers too early. The updated policy lets Cave villagers attack through hunger 3, sends them home at 4, and feeds them on arrival. This increases attack time while preserving the meal deadline. It also recruits Warriors more readily when wheat can cover the spawn cost and the meals assigned that turn, and avoids an arbitrary low cap on Warrior recruitment.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        population = len(environment.warriors) + len(environment.farmers)
        warrior_count = len(environment.warriors)

        available = []
        eaters = []

        # Feed only when needed. This also gives returning villagers priority
        # over being sent straight back to the Cave.
        for villager in components:
            if villager.steps_since_meal >= 4:
                environment.assign_group(villager, "eat")
                eaters.append(villager)
            else:
                available.append(villager)

        # Recruit one Warrior per turn when the assigned meals and spawn cost
        # are affordable. Keep a small wheat buffer for the next meals.
        wheat_after_meals = wheat - len(eaters)
        reserve = max(1, (population + 5) // 6)
        if (
            dragon_hp > 0
            and len(available) >= 2
            and wheat_after_meals >= 12 + reserve
        ):
            candidates = sorted(
                (v for v in available if v.steps_since_meal <= 2),
                key=lambda v: v.steps_since_meal,
            )
            if len(candidates) >= 2:
                recruits = candidates[:2]
                for villager in recruits:
                    environment.assign_group(villager, "spawn warrior")
                recruited = set(recruits)
                available = [v for v in available if v not in recruited]

        # Keep only enough farming capacity to rebuild a low food reserve.
        # Everyone else, including Farmers, can contribute damage in the Cave.
        farmers_here = [v for v in available if v.role == "Farmer"]
        farmers_to_keep = 0
        if dragon_hp > 0:
            if wheat < 12:
                farmers_to_keep = min(2, len(farmers_here))
            elif wheat < 24:
                farmers_to_keep = min(1, len(farmers_here))

        farmers_here.sort(key=lambda v: v.steps_since_meal)
        farming = set(farmers_here[:farmers_to_keep])

        for villager in available:
            if villager in farming:
                environment.assign_group(villager, "farm")
            else:
                environment.assign_group(villager, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Hunger 4 is the last safe point to begin the one-step trip home.
            # At hunger 3, continuing to attack is safe and gains another turn
            # of damage.
            if villager.steps_since_meal >= 4:
                environment.assign_group(villager, "village")
            else:
                environment.assign_group(villager, "attack")
```