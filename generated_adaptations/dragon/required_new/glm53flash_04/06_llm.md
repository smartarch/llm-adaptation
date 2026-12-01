The failure came from my endgame exception: when the Dragon was below 11 HP I kept hungry villagers attacking instead of sending them home. The test correctly flags that a villager 4 steps hungry must start the trip home immediately. I'll remove that exception (always send them home at 4), and to speed up wins I'll make the endgame trigger smarter — instead of starving attackers, I compute whether the *fed* warriors can finish the Dragon and only then keep everyone attacking; also I'll rotate warriors out slightly earlier (at 3) so they arrive with margin, avoiding regeneration gaps.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        farmers = environment.farmers
        warriors = environment.warriors
        total = len(farmers) + len(warriors)

        # 1) Anyone at risk of starving eats now (must eat by step 5 of
        #    hunger; eating at 4 leaves a safe margin).
        hungry = [c for c in components if c.steps_since_meal >= 4]
        for c in hungry:
            environment.assign_group(c, "eat")
        fed = [c for c in components if c.steps_since_meal < 4]

        # 2) Stagger eating of warriors so they rotate out of the Cave at
        #    different times (no regeneration gaps).
        if wheat >= total * 3 + 12:
            candidates = [c for c in fed if c.role == "Warrior"
                          and c.steps_since_meal >= 2]
            if candidates:
                candidates.sort(key=lambda c: -c.steps_since_meal)
                environment.assign_group(candidates[0], "eat")
                fed.remove(candidates[0])

        # 3) Reserve wheat for meals so nobody starves while spawning.
        in_cave = [v for v in farmers + warriors if v.location == "Cave"]
        reserve = (len(in_cave) + len(fed)) * 3

        # 4) Aggressive spawning: keep 3 farmers, then pump out warriors.
        if total < 14:
            group = "spawn farmer" if len(farmers) < 3 else "spawn warrior"
            cost = 10 if group == "spawn farmer" else 12
            if wheat - reserve >= cost and len(fed) >= 2:
                environment.assign_group(fed[0], group)
                environment.assign_group(fed[1], group)
                fed = fed[2:]

        # 5) Endgame: if all warriors could kill the Dragon within a few
        #    steps, send everyone (even farmers) to the Cave.
        dragon_hp = environment.dragon.hp
        cave_attackers = [v for v in warriors if v.location == "Cave"]
        potential = 3 * len(cave_attackers) * 2
        all_in = dragon_hp <= potential and dragon_hp > 0

        for c in fed:
            if c.role == "Warrior" or all_in:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        # Always send hungry villagers home in time to eat (travel takes a
        # step, so at 4 steps hungry they must leave now). No exceptions,
        # even in the endgame, to satisfy the starvation constraint.
        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```