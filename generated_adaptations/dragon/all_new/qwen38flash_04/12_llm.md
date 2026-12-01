

Looking at the failures, I need to fix:
1. **seed=3**: Dragon not killed - need more aggressive spawning and sustained attack
2. **Farmers going to cave**: Optional constraint says farmers should stay in village - they deal only 1 dmg and waste meal resources
3. **Warriors not attacking 2x**: Warriors arriving in cave with high ssm get too few attacks

Key strategy changes:
- **Never send farmers to cave** - they should always farm
- **Ultra-aggressive warrior spawning**: spawn warrior whenever 2 free farmers exist and wheat allows
- **Only send warriors to cave if ssm <= 2** (ensures ≥2 attacks per visit since they arrive at ssm≤3)
- **Warriors with ssm >= 3 in village**: keep them to eat next step, then send to cave
- **More wheat reserve flexibility**: spawn faster to recover from warrior deaths

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        total_villagers = len(environment.warriors) + len(environment.farmers)
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")

        # Step 1: Must-eat villagers (ssm >= 4 → must eat to avoid starving at 6)
        must_eat = [v for v in components if v.steps_since_meal >= 4]
        free = [v for v in components if v.steps_since_meal < 4]
        for v in must_eat:
            environment.assign_group(v, "eat")
        wheat -= len(must_eat)

        free_farmers = [v for v in free if v.role == "Farmer"]
        free_warriors = [v for v in free if v.role == "Warrior"]

        # Step 2: Send warriors to cave only if ssm <= 2
        # (arrive cave with ssm <= 3, get at least 2 attacks before leaving at ssm 4)
        # Warriors with ssm == 3 stay in village to eat soon
        warriors_sent = []
        warriors_stay = []
        for w in free_warriors:
            if w.steps_since_meal <= 2:
                warriors_sent.append(w)
            else:
                warriors_stay.append(w)

        for w in warriors_sent:
            environment.assign_group(w, "cave")

        # Warriors with ssm=3 in village: assign to farm (they'll eat next step at ssm=4)
        for w in warriors_stay:
            environment.assign_group(w, "farm")

        # Step 3: Aggressive spawning - spawn warrior whenever possible
        # Need 2 farmers + 12 wheat
        # Reserve: just enough for the eaters assigned this step + small buffer
        reserve = len(must_eat) + 1

        if len(free_farmers) >= 2:
            if wheat >= 12 + reserve:
                environment.assign_group(free_farmers[0], "spawn warrior")
                environment.assign_group(free_farmers[1], "spawn warrior")
                free_farmers = free_farmers[2:]
                wheat -= 12
            elif len(free_farmers) >= 4 and wheat >= 24 + reserve:
                # Spawn TWO warriors if we have enough farmers and wheat
                environment.assign_group(free_farmers[0], "spawn warrior")
                environment.assign_group(free_farmers[1], "spawn warrior")
                environment.assign_group(free_farmers[2], "spawn warrior")
                environment.assign_group(free_farmers[3], "spawn warrior")
                free_farmers = free_farmers[4:]
                wheat -= 24

        # If we have extra farmers and still enough wheat, spawn a farmer for economy
        if len(free_farmers) >= 4 and wheat >= 10 + reserve:
            environment.assign_group(free_farmers[0], "spawn farmer")
            environment.assign_group(free_farmers[1], "spawn farmer")
            free_farmers = free_farmers[2:]
            wheat -= 10

        # Step 4: All remaining farmers farm (never send farmers to cave)
        for f in free_farmers:
            environment.assign_group(f, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp

        for v in components:
            # Must leave cave at ssm >= 4 (travel to village takes 1 step,
            # arrive at ssm=5, eat that step → safe, never hits 6)
            if v.steps_since_meal >= 4:
                environment.assign_group(v, "village")
            elif v.hp <= 1 and dragon_hp > 20 and step < 26:
                # Very low HP warrior retreats (unless endgame: go down fighting)
                environment.assign_group(v, "village")
            else:
                # Attack the dragon to prevent 5 HP regen
                environment.assign_group(v, "attack")
```