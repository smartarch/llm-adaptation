The main fixes are to never assign more villagers to `eat` than the available wheat can pay for, and to reserve food for villagers due to eat soon before spending wheat on spawns. The policy also sends cave villagers back early enough to eat safely, keeps a small farming workforce when food is low, and prioritizes spawning warriors when none are available. All villagers are explicitly assigned on every call.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    @staticmethod
    def _role(villager):
        return str(villager.role).lower()

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        all_villagers = list(environment.warriors) + list(environment.farmers)
        wheat = max(0, int(environment.farm.wheat))
        dragon_hp = environment.dragon.hp

        assignments = {}
        used = set()

        def assign(villager, group):
            assignments[id(villager)] = group
            used.add(id(villager))

        # Eat before spending food elsewhere. Only assign as many meals as
        # the wheat currently available can cover.
        hungry = sorted(
            (v for v in villagers if v.steps_since_meal >= 4),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        meals = min(wheat, len(hungry))
        for villager in hungry[:meals]:
            assign(villager, "eat")
        wheat_after_meals = wheat - meals

        # Reserve food for villagers who will need to eat soon. This reserve
        # takes priority over spawning.
        due_soon = sum(
            1 for v in all_villagers
            if v.steps_since_meal >= 3 and id(v) not in used
        )

        warriors_alive = sum(
            1 for v in all_villagers if self._role(v).startswith("warrior")
        )
        potential_damage = sum(
            3 if self._role(v).startswith("warrior") else 1
            for v in all_villagers
            if v.steps_since_meal < 6
        )
        finishing_soon = dragon_hp <= max(6, 2 * potential_damage)

        # Keep food production going when the reserve is low. Farmers are
        # most efficient; warriors can farm if no farmer is available.
        food_target = 12 + min(due_soon, len(all_villagers))
        food_deficit = max(0, food_target - wheat_after_meals)
        available = [v for v in villagers if id(v) not in used]
        farmers = [v for v in available if self._role(v).startswith("farmer")]
        workers = farmers + [
            v for v in available if self._role(v).startswith("warrior")
        ]

        # A single farmer is usually sufficient; add workers only when the
        # food deficit is large.
        workers_needed = 1 if food_deficit > 0 else 0
        if food_deficit > 10:
            workers_needed = min(len(workers), (food_deficit + 4) // 5)
        for villager in workers[:workers_needed]:
            assign(villager, "farm")

        # Spawn warriors from surplus wheat. Requiring the reserve to remain
        # after the spawn prevents food shortages caused by repeated spawning.
        if not finishing_soon and dragon_hp > 0:
            spendable = max(0, wheat_after_meals - min(due_soon, len(all_villagers)))
            pairs = min(spendable // 12, len(villagers) // 2)
            if warriors_alive == 0 and spendable >= 12:
                pairs = max(pairs, 1)

            spawn_candidates = [
                v for v in villagers
                if id(v) not in used and v.steps_since_meal <= 3
            ]
            pairs = min(pairs, len(spawn_candidates) // 2)
            for villager in spawn_candidates[: 2 * pairs]:
                assign(villager, "spawn warrior")

        # Send remaining villagers to the Cave unless they are close to
        # needing a meal, in which case keep them in the Village to farm.
        for villager in villagers:
            if id(villager) in used:
                continue
            if villager.steps_since_meal >= 3:
                assign(villager, "farm")
            else:
                assign(villager, "cave")

        for villager in villagers:
            environment.assign_group(villager, assignments[id(villager)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for villager in components:
            # Leave time for the trip back and a meal before starvation.
            if villager.steps_since_meal >= 3:
                environment.assign_group(villager, "village")
            else:
                environment.assign_group(villager, "attack")
```