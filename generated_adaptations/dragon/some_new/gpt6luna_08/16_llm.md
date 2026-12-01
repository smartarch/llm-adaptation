When there are no Warriors, the strategy now prioritizes a Warrior spawn and does not reserve Farmers in a way that prevents forming a pair. After establishing an attack force, it keeps building Warriors when wheat allows, while maintaining food production and rotating Cave villagers home to eat.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, assignments):
        for villager, group in assignments:
            environment.assign_group(villager, group)

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        population = len(warriors) + len(farmers)
        warrior_count = len(warriors)
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        assignments = []
        available = []

        # Eat before hunger becomes critical. Villagers in the Cave return
        # early enough to travel home and eat before starving.
        for villager in villagers:
            if villager.steps_since_meal >= 4:
                assignments.append((villager, "eat"))
            else:
                available.append(villager)

        available_farmers = [v for v in available if v.role == "Farmer"]
        available_warriors = [v for v in available if v.role == "Warrior"]

        # If no Warriors remain, prioritize creating one. In particular,
        # do not reserve a Farmer and thereby prevent the required spawn pair.
        if warrior_count == 0 and wheat >= 12 and len(available) >= 2:
            candidates = available[:]
            pair_count = min(len(candidates) // 2, wheat // 12)
            spawning = candidates[:2 * pair_count]
            for villager in spawning:
                assignments.append((villager, "spawn warrior"))
            spawning_ids = {id(v) for v in spawning}
            available = [v for v in available if id(v) not in spawning_ids]
        else:
            # When the population is small, expand it with Farmers if there
            # are two free Farmers and enough wheat for the spawn and meals.
            available_farmers = [v for v in available if v.role == "Farmer"]
            reserve = max(1, population)
            if (
                population < 5
                and len(available_farmers) >= 2
                and wheat >= 10 + reserve
            ):
                spawning = available_farmers[:2]
                for villager in spawning:
                    assignments.append((villager, "spawn farmer"))
                spawning_ids = {id(v) for v in spawning}
                available = [v for v in available if id(v) not in spawning_ids]

            available_farmers = [v for v in available if v.role == "Farmer"]
            available_warriors = [v for v in available if v.role == "Warrior"]

            # Build up the attack force whenever food reserves permit.
            target_warriors = 10
            reserve = max(2, population)
            if (
                dragon_hp > 0
                and warrior_count < target_warriors
                and wheat >= 12 + reserve
            ):
                candidates = []
                # Preserve farm output if possible, but use all farmers when
                # necessary to complete a Warrior spawn pair.
                if len(available_farmers) > 1:
                    candidates.extend(available_farmers[:-1])
                else:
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

        # Warriors go to the Cave promptly. Farmers keep producing food until
        # urgent damage is needed.
        for villager in available:
            if villager.role == "Warrior":
                assignments.append((villager, "cave"))
            elif villager.role == "Farmer":
                assignments.append(
                    (villager, "cave" if dragon_hp <= 25 else "farm")
                )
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
            if villager.steps_since_meal >= 4:
                assignments.append((villager, "village"))
            else:
                assignments.append((villager, "attack"))

        self._assign(environment, assignments)
```