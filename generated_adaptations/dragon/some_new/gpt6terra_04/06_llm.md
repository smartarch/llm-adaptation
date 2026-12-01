I’ve restored the seven-warrior launch threshold, which had a better measured average in the earlier simulation. When fewer than five villagers remain, two free farmers will now spawn a warrior if wheat is sufficient, even late in the game. The four-step cave return rule remains unchanged.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.launched = False

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        population = len(warriors) + len(farmers)

        if environment.dragon.hp < 100 or any(
            v.location == "Cave" for v in warriors + farmers
        ):
            self.launched = True

        if len(warriors) >= 7 or step >= 12:
            self.launched = True

        assignments = {}
        wheat = environment.farm.wheat
        late_attack = step >= 24 or (self.launched and not warriors)

        for v in villagers:
            needs_food = v.steps_since_meal >= 5
            if self.launched and v.role == "Warrior":
                needs_food = needs_food or v.steps_since_meal >= 3
            if late_attack and v.role == "Farmer":
                needs_food = needs_food or v.steps_since_meal >= 3
            if needs_food:
                assignments[id(v)] = "eat"

        meal_count = sum(group == "eat" for group in assignments.values())
        available = [v for v in villagers if id(v) not in assignments]
        free_farmers = [v for v in available if v.role == "Farmer"]

        # Rebuild a small population whenever two farmers and enough wheat
        # are available, including near the end of the game.
        if (
            population < 5
            and len(free_farmers) >= 2
            and wheat >= 12 + population
        ):
            for v in free_farmers[:2]:
                assignments[id(v)] = "spawn warrior"
        else:
            spawn_role = None
            if not self.launched and len(available) >= 2:
                if len(farmers) < 2:
                    spawn_role = "farmer"
                elif len(warriors) < 7:
                    spawn_role = "warrior"
            elif self.launched and len(warriors) < 8 and step < 24:
                if len(free_farmers) >= 3:
                    spawn_role = "warrior"

            if spawn_role is not None:
                cost = 10 if spawn_role == "farmer" else 12
                food_buffer = min(population, 5)
                if wheat >= meal_count + cost + food_buffer:
                    if self.launched:
                        candidates = free_farmers
                    else:
                        candidates = sorted(
                            available, key=lambda v: v.role == "Farmer"
                        )
                    if len(candidates) >= 2:
                        for v in candidates[:2]:
                            assignments[id(v)] = "spawn " + spawn_role

        remaining = [v for v in villagers if id(v) not in assignments]
        remaining_farmers = [v for v in remaining if v.role == "Farmer"]
        farmer_to_keep = remaining_farmers[0] if remaining_farmers else None

        for v in remaining:
            if self.launched and v.role == "Warrior":
                assignments[id(v)] = "cave"
            elif late_attack and v.role == "Farmer" and v is not farmer_to_keep:
                assignments[id(v)] = "cave"
            else:
                assignments[id(v)] = "farm"

        for v in villagers:
            environment.assign_group(v, assignments[id(v)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)
        if villagers:
            self.launched = True

        for v in villagers:
            group = "village" if v.steps_since_meal >= 4 else "attack"
            environment.assign_group(v, group)
```