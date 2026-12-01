

Looking at this problem, I need to design an adaptation strategy that:
1. Keeps all villagers fed (eat before starvation)
2. Builds up enough warriors to sustain continuous attacks (dragon regens 5 HP/step after first attack)
3. Maintains a rotation so at least 1 warrior attacks every step after the first attack
4. Manages wheat economy for food and spawning

**Key Strategy Insights:**
- Once the dragon is first attacked, it regenerates 5 HP/step unless attacked. So after the first attack, we MUST attack every single step.
- A warrior's cycle: eat(1) → move to cave(1) → attack(4) → move back(1) → eat(1) = 7 steps, 4 attacks
- Staggering 4+ warriors by ~2 steps ensures continuous attack coverage
- Farmers should stay in village (produce 5 wheat/step) rather than deal 1 damage in cave
- Spawn warriors (3 dmg) over farmers when possible; need 2 villagers + 12 wheat

**Rotation Design:** With 4 warriors staggered by 2 steps, we always have 1-2 attackers. With 6, we get 2-3 attackers (6-9 dmg/step > 5 regen, net positive).

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._attack_started = False
        self._first_attack_done = False

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon = environment.dragon
        farm = environment.farm
        wheat = farm.wheat

        # Dragon dead or no components
        if dragon.hp <= 0 or not components:
            for c in components:
                environment.assign_group(c, "farm")
            return

        # Detect if attack has started (dragon hp dropped or warriors in cave)
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        if dragon.hp < 100 or warriors_in_cave > 0:
            self._attack_started = True

        total_warriors = len(environment.warriors)

        # --- Categorize villagers ---
        hungry = []          # must eat NOW
        need_food_soon = []  # should eat soon (steps >= 3)
        warriors_ready = []  # warriors that can go to cave
        farmers_avail = []   # farmers for farming/spawning

        for c in components:
            if c.steps_since_meal >= 4:
                hungry.append(c)
            elif c.steps_since_meal >= 3:
                need_food_soon.append(c)
            elif c.role == "Warrior":
                warriors_ready.append(c)
            else:
                farmers_avail.append(c)

        # --- Assign hungry to eat ---
        for c in hungry:
            environment.assign_group(c, "eat")

        # --- Assign "need food soon" based on situation ---
        for c in need_food_soon:
            if c.role == "Warrior":
                # Warrior about to go to cave: eat now to get full cycle
                environment.assign_group(c, "eat")
            else:
                # Farmer: eat if we can afford it, otherwise farm
                if wheat > 0:
                    environment.assign_group(c, "eat")
                else:
                    environment.assign_group(c, "farm")

        # --- Warrior assignment logic ---
        # Calculate how many warriors are currently attacking or in cave
        # We want a pipeline of warriors in cave: attacking, arriving, leaving
        warriors_in_cave_now = sum(1 for w in environment.warriors if w.location == "Cave")
        warriors_in_village_now = sum(1 for w in environment.warriors if w.location == "Village")

        if not self._attack_started:
            # Building phase: spawn warriors, farm for wheat
            # Don't start attack until we have >= 4 warriors total
            if total_warriors >= 4:
                # Start the attack: send warriors in waves (1-2 per step to stagger)
                num_to_send = min(2, len(warriors_ready))
                for i, c in enumerate(warriors_ready):
                    if i < num_to_send:
                        environment.assign_group(c, "cave")
                    else:
                        environment.assign_group(c, "farm")
                self._attack_started = True
            else:
                # Keep warriors in village, spawn more
                for c in warriors_ready:
                    environment.assign_group(c, "farm")
        else:
            # Attack started: maintain rotation
            # Target: ~3 warriors in cave at any time (some attacking, some in transit)
            target_in_cave = min(3, total_warriors)
            deficit = target_in_cave - warriors_in_cave_now

            num_to_send = min(deficit, len(warriors_ready))
            for i, c in enumerate(warriors_ready):
                if i < num_to_send and wheat >= 1:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")

        # --- Farmer assignment: spawn or farm ---
        remaining_farmers = farmers_avail[:]

        # Try to spawn warriors if we need them
        if not self._attack_started and wheat >= 12 and len(remaining_farmers) >= 2:
            # Spawn a warrior (use 2 farmers)
            for c in remaining_farmers[:2]:
                environment.assign_group(c, "spawn warrior")
            remaining_farmers = remaining_farmers[2:]
        elif not self._attack_started and wheat >= 10 and len(remaining_farmers) >= 4 and step < 8:
            # Spawn a farmer for more food production early game
            for c in remaining_farmers[:2]:
                environment.assign_group(c, "spawn farmer")
            remaining_farmers = remaining_farmers[2:]
        elif self._attack_started and wheat >= 12 and len(remaining_farmers) >= 3 and total_warriors < 6:
            # Even during attack, spawn more warriors if we have surplus farmers
            for c in remaining_farmers[:2]:
                environment.assign_group(c, "spawn warrior")
            remaining_farmers = remaining_farmers[2:]

        # Rest of farmers: farm (produce wheat)
        for c in remaining_farmers:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon = environment.dragon

        # Dragon dead: everyone goes home
        if dragon.hp <= 0:
            for c in components:
                environment.assign_group(c, "village")
            return

        # Categorize cave villagers
        for c in components:
            # Critical: must leave before starving
            # If steps_since_meal >= 4, leaving now means: move(5), eat(reset) → safe
            # If steps_since_meal >= 5, leaving now means: move(6,starving), eat → 1 HP loss
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif c.role == "Warrior":
                # Warriors attack
                environment.assign_group(c, "attack")
            else:
                # Farmers in cave: deal only 1 damage, better to farm in village
                # But if we're in a tight spot (few attackers), let them attack
                warriors_attacking = sum(
                    1 for w in environment.warriors
                    if w.location == "Cave" and w.steps_since_meal < 4
                )
                if warriors_attacking < 2 and dragon.hp > 50:
                    # Not enough attackers, farmer can help
                    environment.assign_group(c, "attack")
                else:
                    environment.assign_group(c, "village")
```