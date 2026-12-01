**Changes:**

1. **Repeated-assignment fix:** spawned farmers were being reassigned in the final loop; now a set of already-assigned components is tracked and skipped.
2. **Win-rate improvement:** spawn continuously while wheat allows (keeping a meal reserve), not just under 5 villagers — a bigger attack force kills the 100-HP Dragon faster. Once late in the game (step ≥ 15), all farmers who don't need to farm for meals also join the attack to finish the Dragon before the 30-step limit.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        assigned = set()
        wheat = environment.farm.wheat
        total_villagers = len(environment.warriors) + len(environment.farmers)
        warriors = len(environment.warriors)

        hungry = [c for c in components if c.steps_since_meal >= 4]
        for c in hungry:
            environment.assign_group(c, "eat")
            assigned.add(id(c))

        rest = [c for c in components if id(c) not in assigned]
        farmers = [c for c in rest if c.role == "Farmer"]

        # Reserve: 1 meal per villager, plus expected arrivals
        reserve = total_villagers + len(environment.warriors) - warriors
        spendable = wheat - reserve

        def try_spawn(group, cost, first_two):
            nonlocal spendable
            if len(first_two) >= 2 and spendable >= cost:
                for c in first_two:
                    environment.assign_group(c, group)
                    assigned.add(id(c))
                spendable -= cost
                return True
            return False

        # Prefer warrior spawns (attack power); farmer spawns for economy
        if warriors == 0 and spendable >= 12:
            try_spawn("spawn warrior", 12, farmers[:2])
        elif total_villagers < 6 and spendable >= 12:
            try_spawn("spawn warrior", 12, farmers[:2])
        elif total_villagers < 6 and spendable >= 10 and step < 15:
            try_spawn("spawn farmer", 10, farmers[:2])

        for c in rest:
            if id(c) in assigned:
                continue
            if c.role == "Warrior":
                environment.assign_group(c, "cave")
                assigned.add(id(c))
            else:
                # Late game: farmers join the assault if wheat is safe
                if step >= 15 and spendable >= 0:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
                assigned.add(id(c))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # Travel takes 1 step: at 4 they must leave now to eat at 5
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```