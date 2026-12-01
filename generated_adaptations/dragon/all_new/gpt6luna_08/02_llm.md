The strategy builds a small warrior force early, while keeping enough villagers farming to cover food demand. Warriors with time before their next meal are sent to the Cave; Cave villagers return to eat before reaching the starvation threshold. Healthy Cave warriors attack continuously to prevent Dragon regeneration, with low-health villagers prioritized for retreat. Every component is explicitly assigned on every call.

```py
import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, component, group):
        environment.assign_group(component, group)

    def assign_in_village(self, components, environment, group_ids, step: int):
        components = list(components)
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        population = len(environment.warriors) + len(environment.farmers)
        warrior_count = len(environment.warriors)

        assigned = set()

        def put(component, group):
            self._assign(environment, component, group)
            assigned.add(id(component))

        # Eat with a margin: villagers returning from the Cave should be able
        # to eat before reaching six consecutive steps without a meal.
        for villager in components:
            if villager.steps_since_meal >= 4:
                put(villager, "eat")

        available = [
            villager for villager in components
            if id(villager) not in assigned
        ]

        # Maintain food production, with a little extra production when stores
        # are low. Prefer farmers because they produce more wheat.
        food_rate = max(1, math.ceil(population / 6))
        low_stock = wheat < max(12, population)
        farm_target = food_rate + (1 if low_stock else 0)

        farm_workers = sorted(
            available,
            key=lambda v: (v.role != "Farmer", -v.hp)
        )
        production = 0
        for villager in farm_workers:
            if production >= farm_target:
                break
            put(villager, "farm")
            production += 5 if villager.role == "Farmer" else 2

        # Send healthy, recently fed warriors to fight. Leave villagers needed
        # to meet the food-production target at the farm.
        available = [
            villager for villager in components
            if id(villager) not in assigned
        ]
        warriors_to_send = sorted(
            (
                v for v in available
                if v.role == "Warrior" and v.steps_since_meal <= 2
            ),
            key=lambda v: (-v.hp, v.steps_since_meal)
        )
        for villager in warriors_to_send:
            put(villager, "cave")

        # Grow the fighting force early, when there is enough wheat and the
        # Dragon still has substantial health. One pair can spawn a warrior.
        target_warriors = max(3, min(7, math.ceil(max(0, dragon_hp) / 15)))
        available = [
            villager for villager in components
            if id(villager) not in assigned
        ]
        if (
            len(available) >= 2
            and wheat >= 12
            and warrior_count < target_warriors
            and step <= 12
        ):
            put(available[0], "spawn warrior")
            put(available[1], "spawn warrior")

        # Explicitly assign everyone not otherwise occupied.
        for villager in components:
            if id(villager) not in assigned:
                put(villager, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        components = list(components)
        dragon_hp = environment.dragon.hp

        potential_damage = sum(
            3 if v.role == "Warrior" else 1
            for v in components
            if v.hp > 0 and v.steps_since_meal < 6
        )
        this_attack_can_finish = dragon_hp <= potential_damage

        assigned = set()

        def put(component, group):
            self._assign(environment, component, group)
            assigned.add(id(component))

        # Healthy warriors attack every turn, preventing the Dragon from
        # regenerating. Return villagers who need food or are at risk of dying,
        # except when their attack can finish the Dragon immediately.
        attackers = []
        for villager in components:
            needs_food = villager.steps_since_meal >= 4
            critically_weak = villager.hp <= 1

            if (needs_food or critically_weak) and not this_attack_can_finish:
                put(villager, "village")
            elif villager.role == "Warrior" and villager.hp > 0:
                attackers.append(villager)

        for villager in attackers:
            if id(villager) not in assigned:
                put(villager, "attack")

        # Farmers in the Cave are useful as emergency attackers only when no
        # warrior can attack; otherwise send them back to support the food
        # supply.
        warrior_attacking = any(
            v.role == "Warrior" and id(v) in assigned
            for v in components
        )
        for villager in components:
            if id(villager) in assigned:
                continue
            if (
                villager.role == "Farmer"
                and villager.hp > 0
                and villager.steps_since_meal < 4
                and (not warrior_attacking or this_attack_can_finish)
            ):
                put(villager, "attack")
            else:
                put(villager, "village")
```