The failed tests were caused by the lethal-attack exception: it kept hungry villagers in the cave instead of sending them back. Villagers now always return at four missed meals.

To try to shorten games, the attack begins with six warriors instead of seven, while spare farmers can continue spawning warriors. The speed improvement has not been measured.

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

        if environment.dragon.hp < 100 or any(
            v.location == "Cave" for v in warriors + farmers
        ):
            self.launched = True

        if len(warriors) >= 6 or step >= 12:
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

        spawn_role = None
        if not self.launched and len(available) >= 2:
            if len(farmers) < 2:
                spawn_role = "farmer"
            elif len(warriors) < 6:
                spawn_role = "warrior"
        elif self.launched and len(warriors) < 8 and step < 24:
            spare_farmers = [v for v in available if v.role == "Farmer"]
            if len(spare_farmers) >= 3:
                spawn_role = "warrior"

        if spawn_role is not None:
            cost = 10 if spawn_role == "farmer" else 12
            food_buffer = min(len(warriors) + len(farmers), 5)
            if wheat >= meal_count + cost + food_buffer:
                if self.launched:
                    candidates = [v for v in available if v.role == "Farmer"]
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
            if v.steps_since_meal >= 4:
                group = "village"
            else:
                group = "attack"
            environment.assign_group(v, group)
```