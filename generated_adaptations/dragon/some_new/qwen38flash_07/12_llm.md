

Looking at the failures, the dragon is never killed within 30 steps. The root cause is my previous strategy had warriors eating too eagerly (sc=1,2,3 all eat) and only sending 1 warrior per step to the cave. This creates massive gaps where the dragon regenerates 5 HP/step.

**Key Fix**: Warriors at sc=0 or sc=1 in village should **go to cave** (arrive at sc=1 or sc=2, getting 2-3 attacks). Only eat at sc≥3 (which resets to sc=0, then sc=1 next step → cave → 2 attacks per cycle). Farmers fill gaps in cave when warriors are eating. Aggressive warrior spawning from farmer pairs.

**Attack cycle**: sc=0→cave→arrive sc=1→attack(1,2,3)→leave(4)→village eat(5)→sc=0→sc=1→cave→arrive(2)→attack(2,3)→leave(4)→village eat(5)... = 2 attacks per 5 steps steady-state, 3 attacks on first trip.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        total_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)
        total_villagers = total_warriors + total_farmers
        cave_warriors = sum(1 for w in environment.warriors if w.location == "Cave")
        dragon_hp = environment.dragon.hp

        # Categorize all villagers
        must_eat = []
        warriors_go_cave = []   # sc 0-1: good attackers (2-3 attacks)
        warriors_margin