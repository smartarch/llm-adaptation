

Looking at the test failures, I need to address several issues:

1. **Dragon not killed fast enough**: The warrior pipeline wasn't dense enough - warriors were being held back too long in village, and not spawned aggressively enough.
2. **Optional constraint violations**: Need to spawn farmers when total villagers < 5 and wheat is sufficient.

Key insight about the warrior pipeline: the optimal cycle is `eat(→0) → move(→1) → atk(→2) → atk(→3) → atk(→4) → leave(→5) → eat(→0)` = 7 steps, 3 attacks. Warriors must be sent at counter 0 or 1 for maximum attacks. Eating warriors at counter ≥ 2 ensures they go out fresh next step. Farmers should farm until counter 5 to maximize wheat production.

The self-sustaining pipeline: at any point, ~3/7 of warriors are attacking, preventing the 5 HP/step regen. With 7+ warriors cycling, we get ~3 attacking warriors doing 9 damage/step.