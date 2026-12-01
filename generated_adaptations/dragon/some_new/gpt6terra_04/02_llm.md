The strategy builds a small warrior force before launching, while farmers produce food. After launch, warriors rotate between attacking and returning to eat. Villagers in the cave leave at four steps since their last meal, allowing a travel step and then a meal before starvation. An exception is made when attacking immediately can kill the Dragon.

The six-step feeding requirement cannot be guaranteed from every possible starting state—for example, if villagers are already overdue to eat and there is no wheat. The strategy prioritizes their meals and reserves wheat when spawning.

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

        # Once the attack starts, do not revert to the buildup phase even if
        # the Dragon regenerates or the cave temporarily becomes empty.
        if environment.dragon.hp < 100 or any(
            v.location == "Cave" for v in warriors + farmers
        ):
            self.launched = True

        if len(warriors) >= 7 or step >= 12:
            self.launched = True

        assignments = {}
        wheat = environment.farm.wheat
        late_attack = step >= 24 or (self.launched and not warriors)

        # Warriors who are about to deploy need a fresh enough meal to travel,
        # attack, return, and eat before reaching six consecutive missed meals.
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

        # Build the force before launching. After launch, only use spare
        # farmers for spawning, so warriors can keep up the attack.
        spawn_role = None
        if not self.launched and len(available) >= 2:
            if len(farmers) < 2:
                spawn_role = "farmer"
            elif len(warriors) < 7:
                spawn_role = "warrior"
        elif self.launched and len(warriors) < 8 and step < 24:
            spare_farmers = [v for v in available if v.role == "Farmer"]
            if len(spare_farmers) >= 3:
                spawn_role = "warrior"

        if spawn_role is not None:
            cost = 10 if spawn_role == "farmer" else 12
            # Reserve wheat for meals assigned now and a modest food buffer.
            food_buffer = min(len(warriors) + len(farmers), 5)
            if wheat >= meal_count + cost + food_buffer:
                if self.launched:
                    candidates = [v for v in available if v.role == "Farmer"]
                else:
                    # Keep productive farmers farming when possible.
                    candidates = sorted(
                        available, key=lambda v: v.role == "Farmer"
                    )
                if len(candidates) >= 2:
                    for v in candidates[:2]:
                        assignments[id(v)] = "spawn " + spawn_role

        remaining = [v for v in villagers if id(v) not in assignments]

        # Retain one farmer in the village during a late all-out attack.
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

        # Villagers at age four can safely attack for one final step if that
        # attack kills the Dragon immediately.
        potential_damage = sum(
            3 if v.role == "Warrior" else 1
            for v in villagers
            if v.steps_since_meal <= 4
        )
        lethal_attack = potential_damage >= environment.dragon.hp

        for v in villagers:
            if v.steps_since_meal >= 5:
                group = "village"
            elif v.steps_since_meal == 4 and not lethal_attack:
                group = "village"
            else:
                group = "attack"
            environment.assign_group(v, group)
```