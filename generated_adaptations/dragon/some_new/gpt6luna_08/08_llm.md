The earlier approach was too conservative about spawning: it could leave two available Farmers farming even when they could form a spawn pair, slowing the buildup of the attack force. This version spawns Warriors in pairs when wheat permits, while retaining a Farmer to produce food when possible. It sends ready Warriors to attack promptly, rotates Cave villagers back before they approach starvation, and commits Farmers to the attack when the Dragon is low on health.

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

        # Eat with enough margin to avoid starvation, including the return
        # trip from the Cave.
        for villager in villagers:
            if villager.steps_since_meal >= 4:
                assignments.append((villager, "eat"))
            else:
                available.append(villager)

        available_farmers = [v for v in available if v.role == "Farmer"]
        available_warriors = [v for v in available if v.role == "Warrior"]

        # Build Warriors early. Keep a modest meal reserve, but use two
        # Farmers to spawn even when that temporarily leaves no one farming.
        target_warriors = 8
        should_build = (
            dragon_hp > 0
            and warrior_count < target_warriors
            and (step <= 12 or warrior_count == 0)
        )
        reserve = max(1, population)
        affordable_pairs = max(0, (wheat - reserve) // 12) if wheat >= reserve else 0
        needed = max(0, target_warriors - warrior_count) if warrior_count else 1
        pair_limit = min(affordable_pairs, needed, len(available) // 2)

        if should_build and pair_limit:
            # Prefer Farmers, retaining one to farm if there are at least
            # three available. If that cannot form a pair, use other villagers.
            candidates = []
            if len(available_farmers) >= 3:
                candidates.extend(available_farmers[:-1])
            else:
                candidates.extend(available_farmers)
            candidates.extend(available_warriors)

            pair_limit = min(pair_limit, len(candidates) // 2)
            spawning = candidates[:2 * pair_limit]
            for villager in spawning:
                assignments.append((villager, "spawn warrior"))

            spawning_ids = {id(v) for v in spawning}
            available = [v for v in available if id(v) not in spawning_ids]

        # Send Warriors out to attack; retain food production with Farmers
        # until the Dragon is weak enough that immediate damage takes priority.
        for villager in available:
            if villager.role == "Warrior":
                assignments.append((villager, "cave"))
            elif villager.role == "Farmer":
                if dragon_hp <= 30:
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
            if villager.steps_since_meal >= 4:
                assignments.append((villager, "village"))
            else:
                assignments.append((villager, "attack"))

        self._assign(environment, assignments)
```