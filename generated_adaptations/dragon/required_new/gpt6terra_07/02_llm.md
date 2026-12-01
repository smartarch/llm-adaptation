Build a farm-backed force of warriors, then send them to the Cave in waves. Villagers return when their meal counter reaches 4, leaving a step for travel and a step to eat before six consecutive non-eating steps. Farmers normally maintain the food supply; surplus farmers join late in the game.

The meal schedule assumes movement consumes one step and eating resets the counter. It cannot guarantee feeding if the initial food, population, or villager locations make the requirement impossible.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.started = False

    def _update_phase(self, environment, step):
        warriors = list(environment.warriors)
        if (
            len(warriors) >= 8
            or step >= 12
            or environment.dragon.hp < 100
            or any(w.location == "Cave" for w in warriors)
        ):
            self.started = True

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        self._update_phase(environment, step)

        # Keep one default assignment for every villager, replacing it below
        # when another action has priority.
        actions = ["farm"] * len(villagers)

        for i, villager in enumerate(villagers):
            # Combatants eat early enough to make a useful round trip.
            eat_at = 3 if self.started and villager.role == "Warrior" else 5
            if villager.steps_since_meal >= eat_at:
                actions[i] = "eat"

        if self.started:
            for i, villager in enumerate(villagers):
                if (
                    actions[i] == "farm"
                    and villager.role == "Warrior"
                    and villager.steps_since_meal <= 2
                ):
                    actions[i] = "cave"

            # Late in the game, send surplus farmers as well, while keeping
            # at least one farmer in the Village when possible.
            if step >= 20:
                farmers = [
                    i for i, v in enumerate(villagers)
                    if v.role == "Farmer"
                ]
                available = [
                    i for i in farmers
                    if actions[i] == "farm"
                    and villagers[i].steps_since_meal <= 2
                ]
                for i in available[:max(0, len(farmers) - 1)]:
                    actions[i] = "cave"

        # Do not count this step's farm production as already available.
        meals = sum(action == "eat" for action in actions)
        budget = max(0, environment.farm.wheat - meals - 2)
        farmer_count = len(environment.farmers)
        warrior_count = len(environment.warriors)

        if step < 24:
            while True:
                candidates = [
                    i for i, action in enumerate(actions) if action == "farm"
                ]
                if len(candidates) < 2:
                    break

                if farmer_count < 2 and step < 15:
                    spawn_group, cost = "spawn farmer", 10
                elif warrior_count < 10:
                    spawn_group, cost = "spawn warrior", 12
                else:
                    break

                if budget < cost:
                    break

                # Prefer using warriors as parents, leaving farmers to produce
                # wheat. Keep a farmer farming when there are enough workers.
                candidates.sort(
                    key=lambda i: (
                        villagers[i].role == "Farmer",
                        -villagers[i].steps_since_meal,
                    )
                )
                pair = candidates[:2]
                farming_farmers = [
                    i for i in candidates
                    if villagers[i].role == "Farmer"
                ]
                if (
                    farming_farmers
                    and all(i in pair for i in farming_farmers)
                    and len(candidates) > 2
                ):
                    protected = farming_farmers[0]
                    pair = [i for i in candidates if i != protected][:2]

                if len(pair) < 2:
                    break

                for i in pair:
                    actions[i] = spawn_group
                budget -= cost
                if spawn_group == "spawn farmer":
                    farmer_count += 1
                else:
                    warrior_count += 1

        for villager, action in zip(villagers, actions):
            environment.assign_group(villager, action)

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)
        self._update_phase(environment, step)

        for villager in villagers:
            # Returning at 4 permits eating in the Village at 5.
            if villager.steps_since_meal >= 4:
                action = "village"
            else:
                action = "attack"
            environment.assign_group(villager, action)
```