The revised strategy budgets meals before spawning and reserves enough projected wheat for villagers who will need to eat on the following step. It also starts the attack earlier, while continuing to recruit when food permits. Each villager receives exactly one assignment.

If there is already insufficient wheat to feed everyone due a meal, the strategy prioritizes the hungriest villagers; it cannot guarantee the feeding requirement from an infeasible state.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.started = False

    def _update_phase(self, environment, step):
        warriors = list(environment.warriors)
        if (
            len(warriors) >= 6
            or (step >= 8 and len(warriors) >= 2)
            or environment.dragon.hp < 100
            or any(w.location == "Cave" for w in warriors)
        ):
            self.started = True

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        all_villagers = list(environment.farmers) + list(environment.warriors)
        self._update_phase(environment, step)

        actions = ["farm"] * len(villagers)
        wheat = max(0, environment.farm.wheat)

        # Feed the most urgent villagers first. Combatants eat earlier so
        # they can travel and fight before they need another meal.
        meal_candidates = []
        for i, villager in enumerate(villagers):
            threshold = 3 if self.started and villager.role == "Warrior" else 5
            if villager.steps_since_meal >= threshold:
                meal_candidates.append(i)

        meal_candidates.sort(
            key=lambda i: villagers[i].steps_since_meal,
            reverse=True,
        )
        meals = min(wheat, len(meal_candidates))
        for i in meal_candidates[:meals]:
            actions[i] = "eat"

        # Do not send a villager who cannot complete the trip before eating.
        if self.started:
            for i, villager in enumerate(villagers):
                if (
                    actions[i] == "farm"
                    and villager.role == "Warrior"
                    and villager.steps_since_meal <= 2
                ):
                    actions[i] = "cave"

        # Everyone currently at 4 or more will need a meal next step unless
        # they eat now. Cave villagers at 4 will be sent back this step.
        due_next = sum(
            v.steps_since_meal >= 4 for v in all_villagers
        ) - sum(
            actions[i] == "eat" and v.steps_since_meal >= 4
            for i, v in enumerate(villagers)
        )
        due_next = max(0, due_next)

        def production(i):
            return 5 if villagers[i].role == "Farmer" else 2

        # If necessary, keep warriors home to produce food this step.
        projected = wheat - meals + sum(
            production(i) for i, action in enumerate(actions)
            if action == "farm"
        )
        if projected < due_next:
            for i, action in enumerate(actions):
                if action == "cave":
                    actions[i] = "farm"
                    projected += production(i)
                    if projected >= due_next:
                        break

        farmer_count = len(environment.farmers)
        warrior_count = len(environment.warriors)
        available_wheat = wheat - meals
        births = 0

        # Spend only wheat already available, and protect both next-step meals
        # and a small buffer against clustered future meals.
        while step < 21:
            if farmer_count < 2 and step < 12:
                spawn_group, cost = "spawn farmer", 10
            elif warrior_count < 9:
                spawn_group, cost = "spawn warrior", 12
            else:
                break

            candidates = [
                i for i, action in enumerate(actions) if action == "farm"
            ]
            if len(candidates) < 2 or available_wheat < cost:
                break

            # Prefer warriors as parents, preserving farmer production.
            candidates.sort(
                key=lambda i: (
                    villagers[i].role == "Farmer",
                    -villagers[i].steps_since_meal,
                )
            )

            pair = None
            buffer = max(
                due_next,
                (len(all_villagers) + births + 1 + 2) // 3 + 2,
            )
            # Find an affordable pair, accounting for its lost farm output.
            for pos, first in enumerate(candidates):
                for second in candidates[pos + 1:]:
                    after_spawn = (
                        projected
                        - cost
                        - production(first)
                        - production(second)
                    )
                    if after_spawn >= buffer:
                        pair = (first, second)
                        break
                if pair is not None:
                    break

            if pair is None:
                break

            for i in pair:
                actions[i] = spawn_group
                projected -= production(i)
            projected -= cost
            available_wheat -= cost
            births += 1

            if spawn_group == "spawn farmer":
                farmer_count += 1
            else:
                warrior_count += 1

        # Assign meals before spawning so both use the budgeted wheat safely.
        order = sorted(
            range(len(villagers)),
            key=lambda i: (
                0 if actions[i] == "eat"
                else 2 if actions[i].startswith("spawn ")
                else 1
            ),
        )
        for i in order:
            environment.assign_group(villagers[i], actions[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        self._update_phase(environment, step)

        for villager in components:
            # Travel at 4, then eat in the Village at 5.
            action = "village" if villager.steps_since_meal >= 4 else "attack"
            environment.assign_group(villager, action)
```