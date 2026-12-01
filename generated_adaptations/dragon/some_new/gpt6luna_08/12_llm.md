The revised strategy grows the workforce when the population is small, then spends surplus wheat on Warrior spawns while preserving farm production and meal reserves. It sends Warriors to attack promptly, but rotates them back before hunger makes them weak. Farmers join the fight when the Dragon is close to defeat.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, assignments):
        for villager, group in assignments:
            environment.assign_group(villager, group)

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        population = len(environment.warriors) + len(environment.farmers)
        warrior_count = len(environment.warriors)
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        assignments = []
        available = []

        # Eat early enough to allow for travel between the Village and Cave.
        for villager in villagers:
            if villager.steps_since_meal >= 4:
                assignments.append((villager, "eat"))
            else:
                available.append(villager)

        available_farmers = [v for v in available if v.role == "Farmer"]
        available_warriors = [v for v in available if v.role == "Warrior"]

        # Grow the farming workforce while the population is small. Do this
        # only when at least one Warrior already exists, so the first attacker
        # is not delayed when starting without Warriors.
        spawn_farmers = (
            0 < warrior_count
            and population < 5
            and wheat >= 10 + population
            and len(available_farmers) >= 2
        )

        spawning = []
        if spawn_farmers:
            spawning = available_farmers[:2]
            for villager in spawning:
                assignments.append((villager, "spawn farmer"))

        spawning_ids = {id(v) for v in spawning}
        available = [v for v in available if id(v) not in spawning_ids]
        available_farmers = [v for v in available if v.role == "Farmer"]
        available_warriors = [v for v in available if v.role == "Warrior"]

        # Keep a meal reserve, but continue to build the attack force while
        # the Dragon is alive. Leave one Farmer free to maintain food output.
        target_warriors = 10
        reserve = max(2, population)
        can_spawn_warriors = (
            dragon_hp > 0
            and warrior_count < target_warriors
            and wheat >= 12 + reserve
        )

        if can_spawn_warriors:
            candidates = []
            if len(available_farmers) > 1:
                candidates.extend(available_farmers[:-1])
            elif warrior_count == 0:
                candidates.extend(available_farmers)
            candidates.extend(available_warriors)

            pair_count = min(
                (target_warriors - warrior_count + 1) // 2,
                (wheat - reserve) // 12,
                len(candidates) // 2,
            )
            if pair_count > 0:
                spawning = candidates[:2 * pair_count]
                for villager in spawning:
                    assignments.append((villager, "spawn warrior"))
                spawning_ids = {id(v) for v in spawning}
                available = [v for v in available if id(v) not in spawning_ids]

        for villager in available:
            if villager.role == "Warrior":
                assignments.append((villager, "cave"))
            elif villager.role == "Farmer":
                # Preserve farm production until damage is urgently needed.
                if dragon_hp <= 25:
                    assignments.append((villager, "cave"))
                else:
                    assignments.append((villager, "farm"))
            else:
                assignments.append((villager, "farm"))

        assigned_ids = {id(v) for v, _ in assignments}
        for villager in villagers:
            if id(villager) not in assigned_ids:
                assignments.append((villager, "farm"))

        self._assign(environment, assignments)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        assignments = []
        for villager in components:
            # Return with enough time to travel home and eat before starvation.
            if villager.steps_since_meal >= 4:
                assignments.append((villager, "village"))
            else:
                assignments.append((villager, "attack"))

        self._assign(environment, assignments)
```