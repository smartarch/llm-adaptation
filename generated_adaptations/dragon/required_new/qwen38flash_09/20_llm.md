

Looking at the errors, the critical fix is: **warriors in the cave at `ssm >= 4` MUST leave immediately**. At ssm=4, leaving → travel → arrive village ssm=5 → eat (safe). If they stay at ssm=4 and attack, next step ssm=5 must leave → arrive village ssm=6 → starved!

The warrior cycle is: eat(ssm=0)→travel(1)→attack(2)→attack(3)→leave(4)→eat(5) = **6-step cycle, 3 attacks**.

With 3 warriors offset by 2 steps, coverage is continuous (1-2 attackers every step ≈ 4 dmg/step, no regen) → ~25 steps to kill. The key is aggressive warrior spawning and proper cave/village rotation.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        wheat = environment.farm.wheat
        num_warriors = len(environment.warriors)

        assigned = {}

        # PASS 1: MUST eat at ssm>=5 (last safe step before starvation)
        for c in components:
            if c.steps_since_meal >= 5:
                if wheat >= 1:
                    assigned[id(c)] = 'eat'
                    wheat -= 1
                else:
                    assigned[id(c)] = 'farm'

        # PASS 2: Farmers at ssm>=4 eat now (they stay in village, eat early = safe)
        for c in components:
            if id(c) in assigned:
                continue
            if c.role == 'Farmer' and c.steps_since_meal >= 4:
                if wheat >= 1:
                    assigned[id(c)] = 'eat'
                    wheat -= 1
                else:
                    assigned[id(c)] = 'farm'

        # PASS 3: Aggressively spawn warriors (need ~3 for continuous coverage)
        # Each warrior does 3 dmg / 6 steps. With 3 offset by 2, avg ~4 dmg/step.
        # Dragon doesn't regen if ANYONE attacks, so we just need coverage.
        if dragon_hp > 20:
            # Count upcoming meals needed soon (ssm>=3 villagers will need to eat within 2 steps)
            upcoming = 0
            for w in environment.warriors:
                if w.location == 'Village' and w.steps_since_meal >= 3:
                    upcoming += 1
            for f in environment.farm