The critical change is to build a larger Warrior force: three Warriors cannot deal enough damage within the 30-step limit, especially when villagers must leave the Cave to eat. This strategy aims for up to six Warriors, keeps at least two Farmers working where possible, and sends Cave villagers home early enough to eat safely. It also sends Farmers to attack once the Dragon is nearly defeated.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign(self, environment, assignments):
        for villager, group in assignments:
            environment.assign_group(villager, group)

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        all_warriors = list(environment.warriors)
        all_farmers = list(environment.farmers)
        warrior_count = len(all_warriors)
        population = len(all_warriors) + len(all_farmers)
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        assignments = []
        available = []

        # Feed villagers before they become weak or starve.
        for villager in villagers:
            if villager.steps_since_meal >= 4:
                assignments.append((villager, "eat"))
            else:
                available.append(villager)

        # Build a substantial attack force. Leave wheat for food and use
        # Farmers for spawning where possible, while preserving farm workers.
        target_warriors = 6
        farmers_here = [v for v in available if v.role == "Farmer"]
        warriors_here = [v for v in available if v.role == "Warrior"]

        food_reserve = max(4, population)
        if dragon_hp > 0 and warrior_count < target_warriors and wheat >= 12 + food_reserve:
            spawn_candidates = []

            # Keep two available Farmers farming if there are enough.
            if len(farmers_here) > 2:
                spawn_candidates.extend(farmers_here[:-2])
            elif len(farmers_here) >= 2 and warrior_count == 0:
                # When no Warriors exist, getting the first one is urgent.
                spawn_candidates.extend(farmers_here)

            # If needed, use villagers already in the Village to complete a pair.
            spawn_candidates.extend(warriors_here)

            if len(spawn_candidates) >= 2:
                for villager in spawn_candidates[:2]:
                    assignments.append((villager, "spawn warrior"))
                selected = {id(v) for v in spawn_candidates[:2]}
                available = [v for v in available if id(v) not in selected]

        for villager in available:
            if villager.role == "Warrior":
                assignments.append((villager, "cave"))
            elif villager.role == "Farmer":
                # Preserve food production until the Dragon is close to death.
                if dragon_hp <= 18:
                    assignments.append((villager, "cave"))
                else:
                    assignments.append((villager, "farm"))
            else:
                assignments.append((villager, "farm"))

        self._assign(environment, assignments)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        assignments = []
        dragon_hp = environment.dragon.hp

        for villager in components:
            # Rotate villagers through meals before starvation can weaken them.
            if villager.steps_since_meal >= 3:
                assignments.append((villager, "village"))
            else:
                assignments.append((villager, "attack"))

        self._assign(environment, assignments)
```