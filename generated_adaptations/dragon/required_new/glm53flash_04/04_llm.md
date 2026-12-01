Looking at the failure and slow wins, the main problems are: (1) warriors rotating home to eat leave gaps where the Dragon regenerates 5 HP/step, so I need enough warriors and staggered eating so *someone* attacks every step; (2) spawning was too conservative — I'll spawn warriors aggressively once a few farmers sustain the economy; (3) in the endgame, throw everyone at the Dragon.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        farmers = environment.farmers
        warriors = environment.warriors
        total = len(farmers) + len(warriors)

        # 1) Anyone at risk of starving eats now.
        hungry = [c for c in components if c.steps_since_meal >= 4]
        for c in hungry:
            environment.assign_group(c, "eat")
        fed = [c for c in components if c.steps_since_meal < 4]

        # 2) Stagger eating: if nobody is hungry but a warrior is close to
        #    the threshold and wheat is plentiful, feed them early so the
        #    warriors rotate out of the Cave at different times (avoids
        #    gaps where the Dragon regenerates).
        if wheat >= total * 3 + 12 and fed:
            candidates = [c for c in fed if c.role == "Warrior"
                          and c.steps_since_meal >= 2]
            if candidates:
                candidates.sort(key=lambda c: -c.steps_since_meal)
                environment.assign_group(candidates[0], "eat")
                fed.remove(candidates[0])

        # 3) Reserve wheat for meals so nobody starves while we spawn.
        in_cave = [v for v in farmers + warriors if v.location == "Cave"]
        reserve = (len(in_cave) + len(fed)) * 3

        # 4) Aggressive spawning: keep a few farmers for the economy,
        #    then pump out warriors.
        n_farmers = len(farmers)
        spawned = False
        if total < 14:
            if n_farmers < 3:
                cost, group = 10, "spawn farmer"
            else:
                cost, group = 12, "spawn warrior"
            if wheat - reserve >= cost and len(fed) >= 2:
                environment.assign_group(fed[0], group)
                environment.assign_group(fed[1], group)
                fed = fed[2:]
                spawned = True

        # 5) Endgame: if the Dragon is nearly dead, throw everyone at it.
        dragon_hp = environment.dragon.hp
        cave_attackers = [v for v in warriors if v.location == "Cave"]
        potential = 3 * len(cave_attackers)
        all_in = dragon_hp <= potential + 6

        # 6) Remaining villagers: farmers farm, warriors go to the Cave.
        for c in fed:
            if c.role == "Warrior" or all_in:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp
        # Endgame: attack even if hungry, starving (weak) villagers can't
        # hurt, but we may still win this step before they matter.
        for c in components:
            if c.steps_since_meal >= 4 and dragon_hp > 10:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```