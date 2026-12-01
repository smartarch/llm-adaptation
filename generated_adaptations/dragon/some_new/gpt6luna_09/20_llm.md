The policy should keep spawning Warriors without sacrificing the food supply, and avoid leaving the Cave without attackers for long stretches. This version farms with at most one villager when wheat is sufficient, prioritizes Warrior recruitment when the population is small or the force is depleted, and shifts spare villagers toward combat as the Dragon takes damage. It only assigns meals when wheat is available and sends Cave villagers back with time to travel and eat.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, component, group):
        environment.assign_group(component, group)

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        if not villagers:
            return

        wheat = max(0, getattr(environment.farm, "wheat", 0))
        dragon_hp = max(0, getattr(environment.dragon, "hp", 0))
        farmers_all = list(environment.farmers)
        warriors_all = list(environment.warriors)
        population = len(farmers_all) + len(warriors_all)
        warrior_count = len(warriors_all)

        # Eat when due, but never issue an assignment that cannot be paid for.
        due = sorted(
            (
                (i, v) for i, v in enumerate(villagers)
                if getattr(v, "steps_since_meal", 0) >= 4
            ),
            key=lambda item: getattr(item[1], "steps_since_meal", 0),
            reverse=True,
        )
        eaten = set()
        for i, v in due:
            if wheat <= 0:
                break
            self._assign(environment, v, "eat")
            eaten.add(i)
            wheat -= 1

        available = [
            (i, v) for i, v in enumerate(villagers)
            if i not in eaten
        ]
        if not available:
            return

        local_farmers = [
            (i, v) for i, v in available
            if getattr(v, "role", "") == "Farmer"
        ]

        # Save enough wheat for a meal per villager before spawning.
        reserve = max(1, population)
        affordable_warrior_spawn = wheat >= 12 + reserve

        # Recruit especially aggressively when the population is small or
        # there are no Warriors left. Keep a Farmer working if this leaves
        # enough Farmers to form a spawn pair.
        spawn_pair = []
        if len(local_farmers) >= 2 and affordable_warrior_spawn:
            if population < 5 or warrior_count < 3:
                spawn_pair = local_farmers[:2]
            elif len(local_farmers) >= 3:
                spawn_pair = local_farmers[1:3]
            elif warrior_count < 6:
                spawn_pair = local_farmers[:2]

        spawn_indices = {i for i, _ in spawn_pair}

        # Keep a single Farmer working while food is low. As the Dragon is
        # weakened, favor combat and use accumulated wheat for meals.
        farm_index = None
        food_low = wheat < max(8, population)
        combat_push = dragon_hp <= 70 or step >= 16

        remaining_farmers = [
            (i, v) for i, v in local_farmers if i not in spawn_indices
        ]
        if remaining_farmers and food_low:
            farm_index = min(
                remaining_farmers,
                key=lambda item: getattr(item[1], "hp", 0),
            )[0]
        elif remaining_farmers and not combat_push and not spawn_pair:
            farm_index = min(
                remaining_farmers,
                key=lambda item: getattr(item[1], "hp", 0),
            )[0]

        for i, v in available:
            if i in spawn_indices:
                self._assign(environment, v, "spawn warrior")
            elif i == farm_index:
                self._assign(environment, v, "farm")
            else:
                # All surplus villagers, especially Warriors, join the fight.
                self._assign(environment, v, "cave")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            hunger = getattr(villager, "steps_since_meal", 0)
            if hunger >= 4:
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```