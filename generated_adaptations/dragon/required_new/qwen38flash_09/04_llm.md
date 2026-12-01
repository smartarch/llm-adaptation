

Looking at the test failures, I can identify several critical issues:

1. **Wheat management**: Assigning to "eat" when wheat is 0, and not maintaining sufficient wheat reserves for upcoming meals
2. **Unassigned components**: Some villagers fall through all conditions without getting assigned
3. **Starvation**: Villagers aren't being fed on time because wheat economy is broken
4. **Dragon not killed**: Strategy too passive, not enough attackers

The core problems:
- I wasn't checking wheat availability before assigning to eat
- My component categorization had gaps (some villagers didn't get any assignment)
- Spawning was too aggressive, depleting wheat before villagers needed food
- I needed to plan ahead for meals and ensure sufficient farmers were always producing

New strategy:
- **Wheat safety**: Track wheat budget carefully; never eat/spawn if it would cause future starvation
- **Always keep producers**: Warriors in village farm if they can't go to cave
- **Controlled spawning**: Only spawn warriors when wheat > 25, sacrificing farmers (net 0F + 3W for better attack)
- **Cave rotation**: Warriors leave cave at ssm≥4 (arrive village at 5, eat immediately)
- **Exhaustive assignment**: Every component gets assigned with a guaranteed fallback

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.spawned = False

    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp
        wheat = environment.farm.wheat
        all_warriors = environment.warriors
        all_farmers = environment.farmers

        # Count villagers needing to eat in upcoming steps (for wheat budget planning)
        # Villagers with ssm == 4 will have ssm == 5 next step (MUST eat)
        # Villagers in cave with ssm == 3 will need to leave, arrive at 5, eat next step
        upcoming_meals = 0
        for w in all_warriors:
            if w.location == "Village" and w.steps_since_meal == 4:
                upcoming_meals += 1
            elif w.location == "Cave" and w.steps_since_meal == 3:
                upcoming_meals += 1
        for f in all_farm