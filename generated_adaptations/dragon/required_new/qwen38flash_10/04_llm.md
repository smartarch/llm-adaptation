

Looking at the test failures, the Dragon is never being killed. The main issues are:
1. The eating threshold was too conservative, causing warriors to arrive in cave at high hunger and immediately need to leave
2. Not aggressive enough warrior spawning early on
3. Not enough warriors attacking simultaneously to overcome Dragon's 5 HP/step regen
4. No emergency attack logic for when warrior count is low

The key insight: Dragon only regens when **nobody** attacks. We need staggered warriors so at least someone always attacks. With 50% uptime per warrior (3 attacks / 6-step cycle), we need ~6+ warriors for continuous coverage.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        if not components:
            return

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        total_w