The main issue was that the previous strategy stopped spawning Warriors early and kept too few villagers attacking consistently. This version continues to spawn Warriors when the food supply allows, sends available Warriors to the Cave, and rotates Cave villagers back to eat before they approach starvation. It keeps at least one Farmer working when possible, while allowing Farmers to join the attack if the Dragon is nearly defeated.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def _assign_all(self, environment, assignments):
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

        # Eat with a margin for villagers who are returning from the Cave.
        for villager in villagers:
            if villager.steps_since_meal >= 4:
                assignments.append((villager, "eat"))
            else:
                available.append(villager)

        # Build a small Warrior force early, and replace it if it has been lost.
        # In an emergency, spend the Warrior cost as soon as it is affordable.
        target_warriors = 3
        emergency = warrior_count == 0
        reserve = min(population, 4)
        can_spawn = (
            dragon_hp > 0
            and warrior_count < target_warriors
            and wheat >= 12 + (0 if emergency else reserve)
        )

        if can_spawn and len(available) >= 2:
            farmers = [v for v in available if v.role == "Farmer"]
            warriors = [v for v in available if v.role == "Warrior"]

            # Prefer Farmers for the spawn pair, but leave a Farmer farming
            # whenever there are enough villagers to do so.
            candidates = []
            if len(farmers) >= 3:
                candidates.extend(farmers[:-1])
            else:
                candidates.extend(farmers)
            candidates.extend(warriors)

            if len(candidates) >= 2:
                spawn_pair = candidates[:2]
                for villager in spawn_pair:
                    assignments.append((villager, "spawn warrior"))
                chosen = {id(v) for v in spawn_pair}
                available = [v for v in available if id(v) not in chosen]

        farmers = [v for v in available if v.role == "Farmer"]
        warriors = [v for v in available if v.role == "Warrior"]

        # Warriors are the primary attackers. Send them to the Cave whenever
        # they are ready; the Cave assignment handles the one-step journey.
        for villager in warriors:
            assignments.append((villager, "cave"))

        # Keep food production going, but join the attack with surplus Farmers
        # or when the Dragon is close to death.
        keep_farmers = 1
        if dragon_hp > 20 and len(farmers) <= 1:
            keep_farmers = len(farmers)
        elif dragon_hp > 20 and wheat < 2 * max(1, population):
            keep_farmers = max(1, min(2, len(farmers)))

        farmers_to_send = 0
        if dragon_hp <= 20:
            farmers_to_send = len(farmers)
        else:
            farmers_to_send = max(0, len(farmers) - keep_farmers)

        for index, villager in enumerate(farmers):
            assignments.append(
                (villager, "cave" if index < farmers_to_send else "farm")
            )

        # Explicitly assign every villager, even if a role is unexpected.
        assigned_ids = {id(v) for v, _ in assignments}
        for villager in villagers:
            if id(villager) not in assigned_ids:
                assignments.append((villager, "farm"))

        self._assign_all(environment, assignments)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        assignments = []

        for villager in components:
            # Return early enough to travel home and eat before starvation.
            if villager.steps_since_meal >= 3:
                assignments.append((villager, "village"))
            else:
                assignments.append((villager, "attack"))

        self._assign_all(environment, assignments)
```