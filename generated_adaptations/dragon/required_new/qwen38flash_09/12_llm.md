

Looking at the failures, the dragon isn't being killed within 30 steps. The core problem: with dragon regen of 5 HP/step when not attacked, we need continuous attack coverage which requires multiple warriors. I need to spawn warriors more aggressively early, ensure proper cave/village rotation, and have a strong all-in finisher.

Key insights:
- Spawning villagers are NOT consumed - they just spend the step spawning
- Need 3-4 warriors for consistent attack coverage (with 1 warrior, dragon actually grows due to regen)
- Must send warriors to cave early (at ssm=0-2) so they arrive with low ssm and attack multiple times
- Warriors in village resting should farm (2/step) to sustain the economy
- Critical eat at ssm=5 (in village), leave cave at ssm=4 (arrive village ssm=5, eat immediately)
- Late-game all-in when dragon is low

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        remaining_wheat = environment.farm.wheat
        num_warriors = len(environment.warriors)
        total_farmers = len(environment.farmers)

        assigned = set()

        def do_assign(c, group):
            nonlocal remaining_wheat
            environment.assign_group(c, group)
            assigned.add(id(c))
            if group == "eat":
                remaining_wheat -= 1
            elif group == "spawn warrior":
                remaining_wheat -= 12
            elif group == "spawn farmer":
                remaining_wheat -= 10

        # Pass 1: Urgent eating (ssm >= 5 means ssm=6 next step if we don't eat;
        # ssm=4 in village means if we send to cave they arrive at ssm=5 which is fine.
        # But if we want them to stay/eat, ssm=4 means eat now to be safe.)
        for c in components:
            if id(c) in assigned:
                continue
            if c.steps_since_meal >= 5:
                if remaining_wheat > 0:
                    do_assign(c, "eat")
                else:
                    do_assign(c, "farm")
            elif c.steps_since_meal == 4 and (c.role == "Farmer" or c.hp <= 2):
                # Farmer with ssm=4 in village: eat now (they're staying anyway)
                if remaining_wheat > 0:
                    do_assign(c, "eat")
                else:
                    do_assign(c, "farm")
            elif c.hp <= 1 and c.steps_since_meal >= 2:
                if remaining_wheat > 0:
                    do_assign(c, "eat")
                else:
                    do_assign(c, "farm")

        # Pass 2: Aggressively spawn warriors using pairs of farmers.
        # Target 4 warriors for strong attack coverage.
        target_w = 4 if dragon_hp > 25 else (3 if dragon_hp > 12 else 2)
        while num_warriors < target_w and dragon_hp > 8:
            avail = [c for c in components if id(c) not in assigned]
            farmers = [c for c in avail if c.role == "Farmer"]
            # Keep at least 1 farmer for wheat production
            if len(farmers) < 2:
                break
            # Reserve wheat for upcoming meals
            upcoming = 0
            for v in environment.warriors + environment.farmers:
                if v.steps_since_meal >= 3:
                    upcoming += 1
            reserve = max(upcoming + 3, 5)
            if remaining_wheat < 12 + reserve:
                break
            do_assign(farmers[0], "spawn warrior")
            do_assign(farmers[1], "spawn warrior")
            num_warriors += 1

        # Pass 3: Send healthy warriors to cave.
        # Send early (ssm <= 2) so they arrive with ssm <= 3 and attack 2-3 times.
        for c in components:
            if id(c) in assigned:
                continue
            if c.role == "Warrior" and c.hp >= 3 and c.steps_since_meal <= 2:
                do_assign(c, "cave")
                continue
            if c.role == "Warrior" and c.hp >= 2 and c.steps_since_meal <= 1 and dragon_hp <= 20:
                do_assign(c, "cave")

        # Pass 4: Late-game all-in — send everyone healthy to cave.
        for c in components:
            if id(c) in assigned:
                continue
            if dragon_hp <= 18 and c.hp >= 2 and c.steps_since_meal <= 3:
                do_assign(c, "cave")
            elif dragon_hp <= 8 and c.hp >= 1 and c.steps_since_meal <= 4:
                do_assign(c, "cave")

        # Pass 5: Default — farm.
        for c in components:
            if id(c) in assigned:
                continue
            do_assign(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        for c in components:
            # Leave cave if hungry (ssm=4 → travel → village ssm=5 → eat, safe)
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif c.hp <= 1:
                # Critically hurt, leave to recover
                environment.assign_group(c, "village")
            elif c.hp <= 2 and dragon_hp > 20:
                # Hurt but dragon still has HP, leave to recover
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")
```