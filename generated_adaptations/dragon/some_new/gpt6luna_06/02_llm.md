The strategy builds a modest reserve of Warriors when wheat allows, while keeping food production and meals ahead of recruitment. Healthy Warriors are sent to the Cave as soon as possible; Farmers join when food is plentiful or the Dragon is close to death. Cave villagers attack whenever they can, but return to the Village before their meal deadline. A fallback keeps one villager attacking briefly if everyone would otherwise leave at once, reducing the chance that the Dragon regenerates.

```py
import math

from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def assign_in_village(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp
        wheat = environment.farm.wheat
        population = len(environment.warriors) + len(environment.farmers)

        # Feed villagers before they risk missing the six-step deadline.
        available = []
        for villager in components:
            if villager.steps_since_meal >= 4:
                environment.assign_group(villager, "eat")
            else:
                available.append(villager)

        # Recruit Warriors while there is a food buffer. The target falls as
        # the Dragon loses health, so recruitment does not distract from the
        # final attack.
        warrior_count = len(environment.warriors)
        target_warriors = min(12, max(2, math.ceil(dragon_hp / 9) + 2))
        reserve = max(4, min(12, population))
        spawn_candidates = sorted(
            available,
            key=lambda v: v.steps_since_meal
        )

        if (
            dragon_hp > 0
            and warrior_count < target_warriors
            and wheat >= 12 + reserve
        ):
            ready = [v for v in spawn_candidates if v.steps_since_meal <= 2]
            if len(ready) >= 2:
                for villager in ready[:2]:
                    environment.assign_group(villager, "spawn warrior")
                used = set(ready[:2])
                available = [v for v in available if v not in used]

        # Send healthy Warriors first. Leave a Farmer working when food is
        # scarce; when food is plentiful, or the Dragon is nearly dead, send
        # more villagers to increase damage.
        farmers_here = [v for v in available if v.role == "Farmer"]
        keep_farming = (
            dragon_hp > 15
            and wheat < 25
            and bool(farmers_here)
        )
        farmer_to_keep = min(
            farmers_here,
            key=lambda v: v.steps_since_meal
        ) if keep_farming else None

        for villager in available:
            if villager is farmer_to_keep:
                environment.assign_group(villager, "farm")
            elif villager.steps_since_meal <= 2:
                environment.assign_group(villager, "cave")
            else:
                environment.assign_group(villager, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        # Return villagers with enough time to reach the Village and eat.
        # If that would leave no attacker, keep the least-hungry villager
        # fighting for one more step to limit Dragon regeneration.
        can_attack = [
            v for v in components
            if v.steps_since_meal < 4
        ]
        returning = [
            v for v in components
            if v.steps_since_meal >= 4
        ]

        if not can_attack and returning:
            keeper = min(returning, key=lambda v: v.steps_since_meal)
            if keeper.steps_since_meal <= 4:
                can_attack = [keeper]
                returning = [v for v in returning if v is not keeper]

        for villager in can_attack:
            environment.assign_group(villager, "attack")

        for villager in returning:
            environment.assign_group(villager, "village")
```