

Looking at the failures, the core issues are:
1. Seed=1 and seed=3 fail to kill the Dragon - not enough sustained damage
2. Warriors not going to cave fast enough ("Warrior John should go to Cave")
3. Not spawning farmers enough ("At least one new farmer should be spawned")

Key analysis: Each warrior gets only 2 attacks per 7-step cycle (eat→move→arrive→attack→attack→leave→travel). With 4 warriors staggered by 1-2 steps, we get nearly continuous 1-warrior coverage. The dragon does NO regen if even 1 person attacks. So the strategy must: (a) NEVER have a gap in attackers, (b) get 4+ warriors cycling, (c) spawn aggressively.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation
import abc


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        all_warriors = environment.warriors
        all_farmers = environment.farmers
        total_warr = len(all_warriors)
        total_villagers = total_warr + len(all_farmers)
        warriors_in_cave = sum(1 for w in all_warriors if w.location == "Cave")

        # Categorize
        eat_now = []
        eat_soon_warriors = []
        ready_warriors = []
        farmers = []

        for c in components:
            if c.steps_since_meal >= 4:
                eat_now.append(c)
            elif c.role == "Warrior" and c.steps_since_meal <= 1:
                ready_warriors.append(c)
            elif c.role == "Warrior":
                eat_soon_warriors.append(c)
            else:
                farmers.append(c)

        # Priority 1: Critical eaters
        for c in eat_now:
            environment.assign_group(c, "eat")

        # Priority 2: Warriors eat to be ready next step
        for c in eat_soon_warriors:
            environment.assign_group(c, "eat")

        remaining_farmers = list(farmers)

        # Priority 3: Aggressively spawn warriors
        # Need ~4-6 warriors for continuous coverage
        if total_warr < 6 and len(remaining_farmers) >= 2:
            # 12 wheat for warrior + reserve of 1 meal per remaining villager
            reserve = max(total_villagers - 1, 1)
            if wheat >= 12 + reserve:
                for c in remaining_farmers[:2]:
                    environment.assign_group(c, "spawn warrior")
                remaining_farmers = remaining_farmers[2:]

        # Spawn farmer to keep farm economy going
        elif total_villagers < 7 and len(remaining_farmers) >= 2:
            reserve = max(total_villagers, 1)
            if wheat >= 10 + reserve:
                for c in remaining_farmers[:2]:
                    environment.assign_group(c, "spawn farmer")
                remaining_farmers = remaining_farmers[2:]

        # Priority 4: Send ready warriors to cave
        # Stagger slightly: if multiple ready, send 1-2 to create offset cycles
        if ready_warriors:
            if warriors_in_cave == 0:
                # Emergency: send all to start attacks
                for c in ready_warriors:
                    environment.assign_group(c, "cave")
            else:
                # Send up to 2 to maintain coverage without over-synchronizing
                to_send = min(len(ready_warriors), 2)
                for c in ready_warriors[:to_send]:
                    environment.assign_group(c, "cave")
                # Remaining: eat so they're ready very soon (avoid wasting time)
                for c in ready_warriors[to_send:]:
                    environment.assign_group(c, "eat")

        # Priority 5: Farmers farm
        for c in remaining_farmers:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        for c in components:
            # MUST leave at since >= 4 (travel 1 step, arrive village since=5, eat)
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                # Always attack - even at low HP, dealing 3 damage before dying
                # is worth more than retreating (dragon splash might kill anyway)
                environment.assign_group(c, "attack")
```