## Changes

Key insight: before the Dragon is first attacked it doesn't regenerate, so **the economy phase is free**. The winning plan:

1. **Buildup phase** (Dragon untouched, no regeneration): farmers farm and spawn more farmers (up to 6), and farmers spawn warriors in pairs until we have **5+ warriors** and a good wheat pile. No one attacks yet — nothing is lost.
2. **Assault phase**: all warriors flood the Cave simultaneously. With 5 warriors dealing 15 damage/step, the Dragon (100 HP, regenerating 5/step at worst gaps) dies in roughly 8–10 attack steps — well within the limit, and starving is handled by the tight rotation (leave Cave at hunger 4, eat at 5).
3. **Sustain**: farmers keep spawning warrior pairs whenever wheat allows, replacing losses from Dragon attacks/eating.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        total_warriors = sum(1 for w in environment.warriors)
        total_farmers = sum(1 for f in environment.farmers)
        total_villagers = total_warriors + total_farmers
        reserve = total_villagers + 2
        spawn_w = 0
        spawn_f = 0
        # attack ready once we have a massed force and supplies
        ready = total_warriors >= 5 and wheat >= reserve + 6

        for c in components:
            if c.steps_since_meal >= 5:
                environment.assign_group(c, "eat")
                continue

            if c.role == "Warrior":
                if ready:
                    environment.assign_group(c, "cave")
                else:
                    environment.assign_group(c, "farm")
                continue

            # Farmer
            # 1) pump warriors (pairs) to build the assault force
            if total_warriors + spawn_w < 8 and \
                    wheat - 12 * (spawn_w + 1) >= reserve:
                environment.assign_group(c, "spawn warrior")
                spawn_w += 1
                continue
            # 2) build the economy early
            if total_farmers < 6 and \
                    wheat - 12 * spawn_w - 10 * (spawn_f + 1) >= reserve:
                environment.assign_group(c, "spawn farmer")
                spawn_f += 1
                continue
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            # must leave now (>= 4) to arrive in the Village and eat by step 5
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
                continue
            environment.assign_group(c, "attack")
```