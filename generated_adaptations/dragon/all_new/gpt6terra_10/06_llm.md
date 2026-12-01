I’ve removed the finishing-blow exception: villagers in the Cave now return to the Village when they have missed four meals, even if another attack might kill the Dragon. The rest of the strategy is unchanged to preserve the reported performance as much as possible. I can’t rerun the tests here.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._raid_started = False

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        actions = ["farm"] * len(villagers)
        free = set(range(len(villagers)))

        all_farmers = list(environment.farmers)
        all_warriors = list(environment.warriors)
        population = len(all_farmers) + len(all_warriors)
        wheat = environment.farm.wheat

        if environment.dragon.hp < 100:
            self._raid_started = True

        preparing_raid = not self._raid_started and len(all_warriors) >= 7

        def meal_priority(i):
            villager = villagers[i]
            urgent = villager.steps_since_meal >= 4
            preparing = (
                preparing_raid
                and villager.role == "Warrior"
                and villager.steps_since_meal >= 1
            )
            return (urgent, preparing, villager.steps_since_meal)

        for i in sorted(free, key=meal_priority, reverse=True):
            villager = villagers[i]
            needs_meal = villager.steps_since_meal >= 4
            if preparing_raid and villager.role == "Warrior":
                needs_meal = needs_meal or villager.steps_since_meal >= 1

            if needs_meal and wheat >= 1:
                actions[i] = "eat"
                free.remove(i)
                wheat -= 1

        ready_warriors = [
            i for i in free
            if villagers[i].role == "Warrior"
            and villagers[i].steps_since_meal <= 1
        ]

        projected_damage = sum(
            9 if villagers[i].steps_since_meal == 0 else 6
            for i in ready_warriors
        )

        if not self._raid_started:
            enough_for_burst = projected_damage >= environment.dragon.hp + 15
            time_to_start = (
                (step >= 15 and len(ready_warriors) >= 7)
                or (step >= 19 and len(ready_warriors) >= 3)
                or (step >= 23 and bool(ready_warriors))
            )
            if enough_for_burst or time_to_start:
                self._raid_started = True

        if self._raid_started:
            for i in list(free):
                villager = villagers[i]
                if villager.role != "Warrior":
                    continue
                if villager.steps_since_meal <= 1:
                    actions[i] = "cave"
                    free.remove(i)
                elif wheat >= 1:
                    actions[i] = "eat"
                    free.remove(i)
                    wheat -= 1

        reserve = max(2, population)

        def spawn_pairs(group, cost, limit):
            nonlocal wheat
            spawned = 0
            while spawned < limit and len(free) >= 2 and wheat >= cost + reserve:
                candidates = sorted(
                    free,
                    key=lambda i: (
                        villagers[i].role != "Warrior",
                        villagers[i].steps_since_meal,
                    ),
                )
                for i in candidates[:2]:
                    actions[i] = group
                    free.remove(i)
                wheat -= cost
                spawned += 1
            return spawned

        if step < 8 and len(all_farmers) < 3:
            spawn_pairs("spawn farmer", 10, 1)

        if step < 25:
            spawn_pairs("spawn warrior", 12, 2)

        if self._raid_started and step >= 24:
            farmers = [i for i in free if villagers[i].role == "Farmer"]
            keep = 1 if step >= 27 else 2
            farmers.sort(key=lambda i: villagers[i].steps_since_meal)
            for i in farmers[:max(0, len(farmers) - keep)]:
                if villagers[i].steps_since_meal <= 1:
                    actions[i] = "cave"
                    free.remove(i)
                elif wheat >= 1:
                    actions[i] = "eat"
                    free.remove(i)
                    wheat -= 1

        for villager, action in zip(villagers, actions):
            environment.assign_group(villager, action)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            if villager.steps_since_meal >= 4:
                action = "village"
            else:
                action = "attack"
            environment.assign_group(villager, action)
```