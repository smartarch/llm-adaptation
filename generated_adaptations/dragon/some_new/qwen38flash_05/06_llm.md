

Looking at the failures, I see two main issues:
1. **Dragon not killed in 30 steps**: The warrior pipeline isn't dense enough. I need to spawn warriors more aggressively and maintain tighter eating/attacking cycles.
2. **Optional constraint**: When < 5 villagers exist, 2 farmers should spawn instead of farming.

Key analysis:
- **Optimal warrior pipeline**: eat(0)→cave(1)→atk(2)→atk(3)→atk(4)→village(5)→eat(0) = 6 steps, 3 attacks (rate=3/6=0.5). This requires sending warriors at counter 0 or 1, and eating them at counter ≥2.
- **Dragon regen** is 5 HP/step, so we need net positive damage. With N warriors cycling: `9N/7 - 5 > 0` requires N≥4. With 8 warriors: ~5.3 net damage/step → kill in ~19 combat steps.
- **Spawning must be very aggressive** in early game (steps 0-10) to build 8+ warriors by step ~10.

```py
import abc
from generated_adaptations.base_classes.dragon import DragonHuntAdapt