## Strategy: Warrior Strike Cycle with Food Discipline

The main goal is to kill the Dragon quickly while keeping every villager fed within the 6-step starvation limit.

1. **Damage focus:** Warriors deal 3 damage per attack, so they are the main attackers. Farmers join the attack only when wheat is plentiful. Attacking every step also prevents the Dragon from regenerating.
2. **Food discipline:** Villagers only attack while `steps_since_meal` is below 3. Any villager in the Cave that reaches 3 steps without food returns to the Village, which leaves a safety margin before the 6-step starvation limit. Villagers in the Village eat whenever they are hungry, as long as wheat is available. When wheat runs short, the most hungry villagers are fed first.
3. **Cycle:** A villager who has just eaten (`steps_since_meal == 0`) and is in the Village goes back to the Cave. This gives a repeating cycle of about 3 steps of attacking, then a return to eat, then another trip out.
4. **Reinforcement:** When wheat is comfortably above what is needed for feeding, and the fight is still early, two fed farmers are assigned to "spawn warrior". Warriors are the stronger attackers, so this increases damage output.
5. **Safety:** Every component gets exactly one group assignment in each method. The wheat budget is tracked locally so the strategy never schedules more meals than the farm can pay for.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # Return from the Cave once a villager has gone this many steps without food
    CAVE_HUNGER_LIMIT = 3
    # Minimum wheat to keep in reserve before spawning or sending farmers to fight
    WHEAT_RESERVE = 6
    SPAWN_WHEAT_COST = 12
    # Only spawn reinforcements during the early part of the fight
    SPAWN_STEP_LIMIT = 12

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._spawned_this_step = False

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        dragon_alive = environment.dragon.hp > 0

        # Sort so the most hungry villagers are fed first if wheat is scarce
        ordered = sorted(components, key=lambda c: c.steps_since_meal, reverse=True)

        eaters = []
        others = []
        for c in ordered:
            if c.steps_since_meal >= 1:
                eaters.append(c)
            else:
                others.append(c)

        # Feed hungry villagers while wheat allows
        assigned = set()
        budget = wheat
        for c in eaters:
            if budget >= 1:
                environment.assign_group(c, "eat")
                budget -= 1
                assigned.add(id(c))

        # Anyone who could not eat must still be placed. Keep them on the farm.
        # Villagers that ate recently are candidates for the fight or spawning.
        remaining = [c for c in others]
        for c in eaters:
            if id(c) not in assigned:
                remaining.append(c)

        # Decide whether to spawn a warrior this step
        spawn_pair = []
        if (step <= self.SPAWN_STEP_LIMIT
                and budget >= self.SPAWN_WHEAT_COST + self.WHEAT_RESERVE):
            fed_farmers = [c for c in remaining
                           if c.role == "Farmer" and c.steps_since_meal == 0]
            if len(fed_farmers) >= 2:
                spawn_pair = fed_farmers[:2]

        spawn_ids = {id(c) for c in spawn_pair}
        for c in spawn_pair:
            environment.assign_group(c, "spawn warrior")

        for c in remaining:
            if id(c) in spawn_ids:
                continue
            if id(c) in assigned:
                continue

            # Fed villagers go to the Cave to fight
            can_fight = (dragon_alive
                         and c.steps_since_meal == 0
                         and c.hp > 0)
            if c.role == "Warrior" and can_fight:
                environment.assign_group(c, "cave")
            elif c.role == "Farmer" and can_fight and budget >= self.WHEAT_RESERVE:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

        # Any eater that was not fed (no wheat) must still get a group
        for c in eaters:
            if id(c) not in assigned and id(c) not in spawn_ids:
                # Already handled by remaining loop, nothing extra needed
                pass

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.hp <= 0:
                # Dead villagers are removed by the game, but guard anyway
                environment.assign_group(c, "village")
                continue

            # Starving villagers deal no damage, so they go home to eat
            if c.steps_since_meal >= self.CAVE_HUNGER_LIMIT:
                environment.assign_group(c, "village")
            elif environment.dragon.hp > 0:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "village")
```