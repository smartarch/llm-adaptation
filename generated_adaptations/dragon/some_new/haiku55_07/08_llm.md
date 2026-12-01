## Revised strategy: aggressive warrior spawning and all-in attack

The last run failed the "kill within 30 steps" requirement, and the win rate dropped to 0%. The previous version spawned at most one warrior per step and kept too many villagers farming, so the damage output was too low for the 30-step limit.

This version changes four things:

1. **Multiple spawns per step.** Spare farmers are grouped into pairs, and each pair spawns a Warrior as long as wheat remains after reserves. Spawners sit out one step, so the number of pairs is limited by the spare villagers.
2. **Continuous warrior attacks.** Every fed Warrior attacks from the start, since warriors deal 3 damage and are the main source of damage.
3. **Damage-rate check for an all-in push.** Each step I estimate the damage needed. If the remaining steps times the current damage rate cannot kill the Dragon, fed farmers join the attack as well. Otherwise farmers keep producing wheat for the spawns.
4. **Unchanged safety rules.** Villagers eat at 2 steps without food, and Cave villagers return at 3. The wheat reserve for next step's meals is still kept before any spawning, and every villager is assigned exactly once.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Aggressive warrior-buildup strategy with an all-in push when the
    30-step deadline becomes tight.

    - Meals first; a wheat reserve covers meals due next step.
    - Spare villagers are grouped into pairs; each pair spawns a Warrior
      (or a Farmer early, when there are too few to farm).
    - Fed Warriors always attack. Fed Farmers attack only when the
      remaining steps cannot finish the Dragon with the current attackers.
    - Cave villagers return to the Village at 3 steps without food.
    - Every villager is assigned exactly once.
    """

    MAX_STEPS = 30
    EAT_AT = 2
    CAVE_RETURN_AT = 3
    FARMER_COST = 10
    WARRIOR_COST = 12
    MAX_WARRIORS = 12
    MIN_FARMERS_FARMING = 1

    def assign_in_village(self, components, environment, group_ids, step: int):
        comps = list(components)
        wheat = environment.farm.wheat
        steps_left = self.MAX_STEPS - step
        all_villagers = list(environment.warriors) + list(environment.farmers)
        n_farmers = len(environment.farmers)
        n_warriors = len(environment.warriors)
        dragon_hp = environment.dragon.hp

        assign = {}

        # 1) Meals first, hungriest first, never more than the wheat we have.
        must_eat = sorted(
            [c for c in comps if c.steps_since_meal >= self.EAT_AT],
            key=lambda c: -c.steps_since_meal,
        )
        eaters = must_eat[:max(0, int(wheat))]
        for c in eaters:
            assign[id(c)] = "eat"
        budget = wheat - len(eaters)

        # 2) Reserve wheat for meals due next step.
        unassigned = [c for c in comps if id(c) not in assign]
        reserve = sum(1 for c in unassigned if c.steps_since_meal >= 1)
        reserve += sum(
            1 for v in all_villagers
            if v.location == "Cave" and v.steps_since_meal >= self.CAVE_RETURN_AT - 1
        )
        avail = budget - reserve

        # 3) Spawning: pairs of fed, free villagers. Farmers are preferred
        #    spawners so that Warriors keep attacking.
        fed_free = [c for c in unassigned if c.steps_since_meal <= 1]
        fed_free.sort(key=lambda c: 0 if c.role == "Farmer" else 1)

        spawn_steps_ok = steps_left >= 3  # a new Warrior needs time to reach the Cave

        if spawn_steps_ok and len(fed_free) >= 2:
            # Keep at least MIN_FARMERS_FARMING farmers farming for wheat.
            farmers_free = [c for c in fed_free if c.role == "Farmer"]
            max_spare = len(fed_free)
            if len(farmers_free) > self.MIN_FARMERS_FARMING:
                max_spare = len(fed_free) - self.MIN_FARMERS_FARMING

            pairs_by_people = max_spare // 2
            spawn_group = None
            pairs = 0

            if n_warriors < self.MAX_WARRIORS and avail >= self.WARRIOR_COST:
                spawn_group = "spawn warrior"
                pairs = min(pairs_by_people, int(avail // self.WARRIOR_COST))
            elif n_farmers < 2 and avail >= self.FARMER_COST and steps_left >= 3:
                spawn_group = "spawn farmer"
                pairs = min(pairs_by_people, int(avail // self.FARMER_COST), 1)

            if spawn_group is not None and pairs > 0:
                spawners = fed_free[:2 * pairs]
                for c in spawners:
                    assign[id(c)] = spawn_group

        # 4) Attackers and farmers.
        # Damage rate if every fed Warrior and Farmer attacks this step.
        warrior_rate = 3 * n_warriors
        farmer_rate = 1 * n_farmers
        all_in = (warrior_rate + farmer_rate) * steps_left < dragon_hp + 5 * steps_left
        for c in comps:
            if id(c) in assign:
                continue
            fed = c.steps_since_meal <= 1
            if fed and (c.role == "Warrior" or all_in):
                assign[id(c)] = "cave"
            else:
                assign[id(c)] = "farm"

        for c in comps:
            environment.assign_group(c, assign[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.CAVE_RETURN_AT:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```