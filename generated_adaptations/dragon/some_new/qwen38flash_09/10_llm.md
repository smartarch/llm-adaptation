

Looking at the failures, I see three critical issues:

1. **Wheat starvation**: Spawning warriors when there isn't enough wheat for upcoming meals. I need to properly reserve wheat for both current AND future eaters.
2. **`no_initial_warriors` starvation**: Wheat management failures cascade into starvation.
3. **Dragon not killed (seed=3, no_initial_warriors)**: Not enough sustained attack pressure.

Key fixes:
- **Wheat accounting**: Before spawning, verify `wheat - immediate_eaters >= spawn_cost + future_eaters + buffer`
- **Future eater tracking**: Count villagers with ssm==3 (eat next step) AND cave villagers with ssm>=3 (will return soon)
- **More aggressive warrior building**: Spawn warriors whenever count < 7 and wheat allows
- **Endgame rush**: When dragon HP ≤ 40, send everyone to cave
- **Cave ssm=5 survival**: If dragon HP is low, push through one more attack step even at high ssm

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        if not components:
            return

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp if environment.dragon else 100

        warriors = list(environment.warriors) if environment.warriors else []
        farmers = list(environment.farmers) if environment.farmers else []
        total_warriors = len(warriors)
        total_farmers = len(farmers)
        total_villagers = total_warriors + total_farmers

        # Villagers in cave who will need to eat soon (return to village within 1-2 steps)
        cave_returning_eaters = 0
        for c in warriors + farmers:
            if c.location == "Cave" and c.steps_since_meal >= 3:
                cave_returning_eaters += 1

        n = len(components)
        assign = ["farm"] * n  # default

        # --- 1. EAT: ssm >= 4 (highest priority) ---
        num_eat_assigned = 0
        for i in range(n):
            if components[i].steps_since_meal >= 4:
                if num_eat_assigned < wheat:  # enough wheat for this meal
                    assign[i] = "eat"
                    num_eat_assigned += 1

        # --- 2. Count future eaters (next step) ---
        # Village villagers with ssm==3 who will farm (not going to cave) → eat next step
        # Cave villagers arriving in village with ssm >= 4 → eat next step
        future_village_eaters = sum(
            1 for i in range(n)
            if assign[i] == "farm" and components[i].steps_since_meal == 3
        )
        total_future_eaters = future_village_eaters + cave_returning_eaters

        # --- 3. SPAWN (only if wheat is plentiful after all meal obligations) ---
        remaining = [i for i in range(n) if assign[i] == "farm"]
        # Must keep at least 2 farming to sustain wheat production
        max_spare = max(0, len(remaining) - 2)

        spawn_type = None
        spawn_cost = 0
        if total_warriors < 7:
            spawn_type = "warrior"
            spawn_cost = 12
        elif total_villagers < 5:
            spawn_type = "farmer"
            spawn_cost = 10

        if spawn_type and max_spare >= 2:
            # Wheat check: after eating + spawning, must still have enough for
            # future eaters AND some farming production to continue (buffer)
            wheat_remaining = wheat - num_eat_assigned - spawn_cost
            if wheat_remaining >= total_future_eaters + 3:
                # Pick 2 villagers to consume (prefer farmers with low ssm)
                candidates = sorted(remaining, key=lambda i: (
                    components[i].role == "Warrior",   # prefer consuming farmers
                    components[i].steps_since_meal
                ))
                assign[candidates[0]] = f"spawn {spawn_type}"
                assign[candidates[1]] = f"spawn {spawn_type}"
                remaining = remaining[2:]

        # --- 4. GO TO CAVE: warriors with low ssm ---
        # ssm <= 2 → arrive cave ssm 1-3 → at least 1 attack before ssm=4 return
        # After eating (ssm=0), go cave immediately for best cycle:
        #   cave(ssm=1)→attack, attack(ssm=2), attack(ssm=3), village(ssm=4)
        #   arrive village ssm=5 → eat → ssm=0. Perfect 6-step cycle.
        endgame = dragon_hp <= 40
        for i in range(n):
            if assign[i] != "farm":
                continue
            v = components[i]
            if v.steps_since_meal <= 2 and v.hp >= 2:
                if v.role == "Warrior":
                    assign[i] = "cave"
                elif total_warriors == 0 and v.hp >= 3:
                    # No warriors: farmers attack to prevent regen
                    assign[i] = "cave"
                elif endgame:
                    assign[i] = "cave"

        for i, v in enumerate(components):
            environment.assign_group(v, assign[i])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        if not components:
            return

        dragon_hp = environment.dragon.hp if environment.dragon else 100
        # In endgame, push through even with high hunger to finish the dragon
        # A villager at ssm=5 who stays attacks (ssm→6, lose 1 HP) then goes to
        # village and eats. Worth it if it kills the dragon.
        push_through = dragon_hp <= 8

        for v in components:
            if v.steps_since_meal >= 5 and not push_through:
                # Must leave: arrive village ssm=6 (starve 1 step) then eat.
                # At ssm=4 leave → arrive village ssm=5 → eat. Safe.
                # At ssm=5 stay → ssm=6 starve 1 step. Bad but survivable.
                # Best to leave at ssm=4. But if we somehow miss it, leave now.
                environment.assign_group(v, "village")
            elif v.steps_since_meal >= 4:
                environment.assign_group(v, "village")
            elif v.hp <= 1:
                environment.assign_group(v, "village")
            else:
                environment.assign_group(v, "attack")
```