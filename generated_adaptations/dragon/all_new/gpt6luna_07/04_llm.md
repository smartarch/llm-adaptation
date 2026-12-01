The earlier strategy reserved too many villagers for farming and delayed spawning Warriors. This version keeps only a small farming base, uses surplus villagers to spawn early (including at least one Farmer when possible), then prioritizes Warriors. It feeds villagers as they approach the hunger limit and rotates Cave attackers back to the Village early enough to eat safely.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._initial_farmer_count = None
        self._farmer_spawn_requested = False

    @staticmethod
    def _attr(component, name, default=0):
        return getattr(component, name, default)

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        all_farmers = list(getattr(environment, "farmers", []))
        all_warriors = list(getattr(environment, "warriors", []))

        if self._initial_farmer_count is None:
            self._initial_farmer_count = len(all_farmers)

        # Note when a requested Farmer has actually appeared.
        if len(all_farmers) > self._initial_farmer_count:
            self._farmer_spawn_requested = True

        wheat = max(0, int(self._attr(environment.farm, "wheat", 0)))
        population = len(all_farmers) + len(all_warriors)

        # Feed villagers before they risk starvation. Prioritize those closest
        # to the six-step limit; never assign a villager to two groups.
        hungry = sorted(
            (v for v in villagers if self._attr(v, "steps_since_meal", 0) >= 4),
            key=lambda v: self._attr(v, "steps_since_meal", 0),
            reverse=True,
        )
        eaters = hungry[:wheat]
        eater_ids = {id(v) for v in eaters}
        for v in eaters:
            environment.assign_group(v, "eat")

        available = [v for v in villagers if id(v) not in eater_ids]
        available_farmers = [
            v for v in available if self._attr(v, "role", "") == "Farmer"
        ]

        # Maintain a modest food-producing base. Other Farmers can be
        # recruited for spawning or sent to fight when needed.
        farm_reserve = available_farmers[:2]
        farm_ids = {id(v) for v in farm_reserve}

        food_after_eating = wheat - len(eaters)
        spawn_role = None
        spawn_cost = 0

        # Ensure that the settlement creates a Farmer when it has the means.
        if not self._farmer_spawn_requested and len(all_farmers) <= self._initial_farmer_count:
            spawn_role, spawn_cost = "spawn farmer", 10
        else:
            spawn_role, spawn_cost = "spawn warrior", 12

        # Retain one meal per villager in reserve before spending wheat on
        # another spawn. Two people must be free to perform the spawn action.
        reserve = population
        eligible = [v for v in available if id(v) not in farm_ids]

        if (
            len(eligible) >= 2
            and food_after_eating >= spawn_cost + reserve
        ):
            # Farmer spawning should use Farmers when possible; Warrior
            # spawning prefers Farmers first so Warriors can reach the Cave.
            if spawn_role == "spawn farmer":
                eligible.sort(
                    key=lambda v: self._attr(v, "role", "") != "Farmer"
                )
            else:
                eligible.sort(
                    key=lambda v: self._attr(v, "role", "") != "Farmer"
                )

            spawners = eligible[:2]
            for v in spawners:
                environment.assign_group(v, spawn_role)
            spawner_ids = {id(v) for v in spawners}
            if spawn_role == "spawn farmer":
                self._farmer_spawn_requested = True
        else:
            spawner_ids = set()

        dragon_hp = max(0, self._attr(environment.dragon, "hp", 100))
        cave_population = sum(
            1
            for v in all_farmers + all_warriors
            if self._attr(v, "location", "") == "Cave"
        )

        for v in available:
            if id(v) in farm_ids or id(v) in spawner_ids:
                if id(v) in farm_ids:
                    environment.assign_group(v, "farm")
                continue

            role = self._attr(v, "role", "")
            if role == "Warrior":
                environment.assign_group(v, "cave")
            elif dragon_hp <= 30 or cave_population == 0:
                # Use Farmers as emergency attackers if there is no Cave
                # force, or when the Dragon is close to being defeated.
                environment.assign_group(v, "cave")
            else:
                environment.assign_group(v, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for v in components:
            hunger = self._attr(v, "steps_since_meal", 0)
            hp = self._attr(v, "hp", 0)

            # Return at hunger 3: the travel step brings the villager back to
            # the Village before starvation, where it can be fed promptly.
            if hunger >= 3 or hp <= 1:
                environment.assign_group(v, "village")
            else:
                # Keep attacking whenever possible to prevent Dragon healing.
                environment.assign_group(v, "attack")
```