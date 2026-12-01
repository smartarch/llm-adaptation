## Strategy: Continuous Attack with Scheduled Feeding

The Dragon has 100 HP and regenerates 5 HP per step once attacked, so the fight needs near-continuous damage. The strategy has three parts:

1. **Keep the attack going.** Every villager in the Cave attacks each step. Idle steps let the Dragon regenerate, so the Cave group stays on "attack" unless a villager needs food.

2. **Feed before starvation.** A villager starves after 6 steps without eating, and starving villagers deal no damage. In the Village, any villager with `steps_since_meal >= 2` goes to "eat", limited by the available wheat. In the Cave, a villager with `steps_since_meal >= 3` returns to the Village. The return trip takes one step, so the villager arrives with about 4 steps since its last meal and eats on arrival, well before the 6-step limit.

3. **Reinforce when affordable.** If there is enough wheat after feeding (12 per Warrior), at least two spare villagers are available, and enough steps remain for a new Warrior to reach the Cave and fight, two spare villagers go to "spawn warrior". Warriors deal 3 damage versus 1 for Farmers, so they are the better investment. Everyone else who is fed and not heading to the Cave goes to "farm" to produce wheat.

Villagers heading to the Cave are chosen from those with `steps_since_meal <= 2`, so they arrive hungry enough to fight for a few steps but not so hungry that they starve.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Continuous-attack strategy with scheduled feeding.

    - Villagers in the Cave attack every step, and return to the Village
      once they have gone 3 steps without eating (so they never starve).
    - In the Village, villagers that have gone >= 2 steps without eating
      are sent to eat (limited by available wheat).
    - Fed villagers with low hunger are sent to the Cave to attack.
    - If wheat allows and there is enough time left, two spare villagers
      are used to spawn a Warrior (3 damage per attack, the best damage dealer).
    - Everyone else farms wheat.
    """

    EAT_THRESHOLD = 2       # village: eat when steps_since_meal >= this
    CAVE_SEND_MAX = 2       # village: send to cave when steps_since_meal <= this
    CAVE_RETURN = 3         # cave: go back to village when steps_since_meal >= this
    WARRIOR_COST = 12
    SPAWN_MIN_STEPS_LEFT = 10
    MAX_STEPS = 30

    def assign_in_village(self, components, environment, group_ids, step: int):
        comps = list(components)
        wheat = environment.farm.wheat
        steps_left = self.MAX_STEPS - step

        # 1) Feeding: the hungriest villagers eat first, as wheat allows.
        must_eat = sorted(
            [c for c in comps if c.steps_since_meal >= self.EAT_THRESHOLD],
            key=lambda c: -c.steps_since_meal,
        )
        eating = []
        budget = wheat
        for c in must_eat:
            eating.append(c)
            if budget >= 1:
                budget -= 1
        for c in eating:
            environment.assign_group(c, "eat")

        remaining = [c for c in comps if c not in eating]

        # 2) Attackers: fed villagers with low hunger go to the Cave.
        to_cave = [c for c in remaining if c.steps_since_meal <= self.CAVE_SEND_MAX]
        for c in to_cave:
            environment.assign_group(c, "cave")

        remaining = [c for c in remaining if c not in to_cave]

        # 3) Spawning: use two spare villagers to create a Warrior if affordable.
        spawn_group = []
        if (budget >= self.WARRIOR_COST
                and steps_left >= self.SPAWN_MIN_STEPS_LEFT
                and len(remaining) >= 2):
            # Prefer Farmers as spawn sources so Warriors stay on the front line.
            candidates = sorted(remaining, key=lambda c: 0 if c.role == "Farmer" else 1)
            spawn_group = candidates[:2]
            for c in spawn_group:
                environment.assign_group(c, "spawn warrior")

        remaining = [c for c in remaining if c not in spawn_group]

        # 4) Everyone else farms wheat.
        for c in remaining:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.CAVE_RETURN:
                # Hungry: go back to eat before starving.
                environment.assign_group(c, "village")
            else:
                # Fed enough: keep hitting the Dragon.
                environment.assign_group(c, "attack")
```