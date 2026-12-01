## Revised strategy: wheat reserve, economy-first spawning, and full assignment tracking

The failures show three problems in the previous version:

1. **Wheat ran out.** Spawning and farming left no wheat for meals, so villagers starved (Lisa at steps 22-23). The fix is a wheat reserve: spawning only uses wheat left after this step's meals and an estimate of the next step's meals.
2. **Some villagers were never assigned.** When wheat ran out, the eat group could not take everyone, and the leftovers were skipped. Every villager is now assigned exactly once through a single dictionary, and anyone who cannot eat goes to farm.
3. **No warriors meant no damage.** The previous version spawned warriors too rarely. The new version targets a warrior count and spawns when wheat allows. It also spawns a few farmers early to build the economy, because a farmer pays back its 10 wheat in about two steps.

Other changes:
- Fed warriors go to the Cave every step. Fed farmers join only late in the game (step 15 onward), when their farming output matters less than their damage.
- Villagers in the Cave return to the Village at 3 steps without food, so they arrive with enough margin to eat.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Economy-first attack strategy.

    - Meals have priority: hungry villagers in the Village eat (as wheat allows).
    - A wheat reserve is kept for the meals that will be due next step, so
      spawning never starves anybody.
    - Spawning: early farmers to grow the economy, then warriors up to a target.
    - Fed warriors attack in the Cave; farmers join the attack late in the game.
    - Every villager is assigned exactly once.
    """

    MAX_STEPS = 30
    EAT_AT = 2              # village: eat when steps_since_meal >= this
    CAVE_RETURN_AT = 3      # cave: return to village when steps_since_meal >= this
    FARMER_COST = 10
    WARRIOR_COST = 12
    TARGET_FARMERS = 4
    TARGET_WARRIORS = 6
    EARLY_FARMER_STEP = 8   # spawn farmers early to build the economy
    LATE_PUSH_STEP = 15     # farmers join the attack from this step on
    MIN_STEPS_LEFT_SPAWN = 8

    def assign_in_village(self, components, environment, group_ids, step: int):
        comps = list(components)
        wheat = environment.farm.wheat
        steps_left = self.MAX_STEPS - step
        all_villagers = list(environment.warriors) + list(environment.farmers)
        n_farmers = len(environment.farmers)
        n_warriors = len(environment.warriors)

        assign = {}  # id(component) -> group name

        # 1) Meals first, hungriest first, never more than the wheat we have.
        must_eat = sorted(
            [c for c in comps if c.steps_since_meal >= self.EAT_AT],
            key=lambda c: -c.steps_since_meal,
        )
        eaters = must_eat[:max(0, int(wheat))]
        for c in eaters:
            assign[id(c)] = "eat"
        budget = wheat - len(eaters)

        # 2) Reserve wheat for meals due next step (village villagers who will
        #    be hungry, plus cave villagers who are about to return hungry).
        unassigned = [c for c in comps if id(c) not in assign]
        reserve = sum(1 for c in unassigned if c.steps_since_meal >= 1)
        reserve += sum(
            1 for v in all_villagers
            if v.location == "Cave" and v.steps_since_meal >= self.CAVE_RETURN_AT - 1
        )
        avail = budget - reserve

        # 3) Spawning (spawners must be fed and not eating this step).
        fed_free = [c for c in unassigned if c.steps_since_meal <= 1]
        spawn_group = None
        spawners = []
        if len(fed_free) >= 2 and steps_left >= self.MIN_STEPS_LEFT_SPAWN:
            if n_farmers < 3 and step <= self.EARLY_FARMER_STEP and avail >= self.FARMER_COST:
                spawn_group = "spawn farmer"
            elif n_warriors < self.TARGET_WARRIORS and avail >= self.WARRIOR_COST:
                spawn_group = "spawn warrior"
            elif n_farmers < self.TARGET_FARMERS and avail >= self.FARMER_COST and step <= self.LATE_PUSH_STEP:
                spawn_group = "spawn farmer"

        if spawn_group is not None:
            # Warriors produce less wheat than farmers, so they are the cheaper spawners.
            pool = sorted(fed_free, key=lambda c: 0 if c.role == "Warrior" else 1)
            spawners = pool[:2]
            for c in spawners:
                assign[id(c)] = spawn_group

        # 4) Attackers: fed warriors always; farmers only in the late push.
        for c in comps:
            if id(c) in assign:
                continue
            fed = c.steps_since_meal <= 1
            if fed and c.role == "Warrior":
                assign[id(c)] = "cave"
            elif fed and step >= self.LATE_PUSH_STEP:
                assign[id(c)] = "cave"
            else:
                # Everyone else (including hungry villagers who could not eat) farms.
                assign[id(c)] = "farm"

        # Every component is assigned exactly once.
        for c in comps:
            environment.assign_group(c, assign[id(c)])

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.CAVE_RETURN_AT:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```