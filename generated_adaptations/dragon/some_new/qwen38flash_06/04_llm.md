

Looking at the failures, I need to address:
1. **Required**: Dragon not killed in seeds 1 and 3 - my strategy is too conservative, not enough continuous attack pressure.
2. **Optional (hints)**: Need to spawn villagers more aggressively when population is small.

Key issues with previous approach:
- Warriors weren't being sent to cave fast enough (staggering was too conservative)
- Eating thresholds caused too many warriors to be out of cave simultaneously (dragon regenerates 5 HP/step when unattacked)
- Not spawning aggressively enough when population < 5
- The food reserve was too large, preventing early spawning

My improved strategy:
- **Aggressive deployment**: Send warriors to cave ASAP; only keep 1 warrior in village as buffer to prevent all-leaving-at-once scenarios
- **Tight eat schedule**: threshold ≥4 in village, ≥4 in cave (they arrive at village with 5, eat before 6)
- **Early spawning**: When pop < 5 and wheat allows, spawn warriors using farmers
- **Continuous attack**: Stagger departures by keeping least-urgent warriors in cave if all would leave simultaneously
- **Minimal farming**: 2 farmers sufficient for small populations

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._first_attack_done = False

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        total_pop = len(environment.warriors) + len(environment.farmers)
        wheat = environment.farm.wheat

        # --- Priority 1: Eat if needed (must eat before steps_since_meal reaches 6) ---
        eaters = [c for c in components if c.steps_since_meal >= 4]
        non_eaters = [c for c in components if c.steps_since_meal < 4]

        for c in eaters:
            environment.assign_group(c, "eat")

        # --- Priority 2: Spawn warriors when pop is small ---
        # Reserve: meals needed now + a few steps of food
        food_reserve = len(eaters) + 4
        available_wheat = max(0, wheat - food_reserve)

        # Spawn warriors aggressively when population is low
        spawn_done = set()  # indices into non_eaters that are spawning
        num_w_spawns = 0

        warriors_village = sum(1 for c in environment.warriors if c.location == "Village")
        warriors_total = len(environment.warriors)
        warriors_need = max(0, 7 - warriors_total)  # Target ~7 warriors

        if available_wheat >= 12 and warriors_need > 0:
            # Use warriors or farmers to spawn warriors
            # Prioritize using warriors to spawn (frees farmers for farming)
            spawn_candidates = [i for i, c in enumerate(non_eaters)
                                if c.role == "Warrior" and i not in spawn_done]
            if len(spawn_candidates) < 2:
                # Use farmers too
                spawn_candidates += [i for i, c in enumerate(non_eaters)
                                     if c.role == "Farmer" and i not in spawn_done]

            max_possible = min(available_wheat // 12, len(spawn_candidates) // 2, warriors_need)

            # Optional constraint: when pop < 5, use 2 farmers to spawn
            if total_pop < 5:
                farmer_candidates = [i for i, c in enumerate(non_eaters)
                                     if c.role == "Farmer" and i not in spawn_done]
                if len(farmer_candidates) >= 2:
                    use_indices = farmer_candidates[:2]
                    environment.assign_group(non_eaters[use_indices[0]], "spawn warrior")
                    environment.assign_group(non_eaters[use_indices[1]], "spawn warrior")
                    spawn_done.add(use_indices[0])
                    spawn_done.add(use_indices[1])
                    num_w_spawns = 1
                else:
                    use_indices = spawn_candidates[:2]
                    if len(use_indices) >= 2:
                        environment.assign_group(non_eaters[use_indices[0]], "spawn warrior")
                        environment.assign_group(non_eaters[use_indices[1]], "spawn warrior")
                        spawn_done.add(use_indices[0])
                        spawn_done.add(use_indices[1])
                        num_w_spawns = 1
            else:
                for s in range(max_possible):
                    idx1 = s * 2
                    idx2 = s * 2 + 1
                    if idx2 < len(spawn_candidates):
                        i1, i2 = spawn_candidates[idx1], spawn_candidates[idx2]
                        if i1 not in spawn_done and i2 not in spawn_done:
                            environment.assign_group(non_eaters[i1], "spawn warrior")
                            environment.assign_group(non_eaters[i2], "spawn warrior")
                            spawn_done.add(i1)
                            spawn_done.add(i2)
                            num_w_spawns += 1

        # --- Priority 3: Assign remaining villagers ---
        remaining = [c for i, c in enumerate(non_eaters) if i not in spawn_done]
        warriors_r = [c for c in remaining if c.role == "Warrior"]
        farmers_r = [c for c in remaining if c.role == "Farmer"]

        # Farmers: keep enough farming to sustain the population
        # Each farmer produces 5 wheat; pop eats ~pop/6 wheat per step
        min_farming = max(2, (total_pop + 20) // 25)
        # Cap farming so we don't waste farmers when we have many
        min_farming = min(min_farming, len(farmers_r))

        for i, c in enumerate(farmers_r):
            if i < min_farming:
                environment.assign_group(c, "farm")
            else:
                # Extra farmers go to cave for minor damage
                environment.assign_group(c, "cave")

        # Warriors: send to cave aggressively
        # Keep at most 1 warrior in village as buffer if we have >1 and they're fresh
        warriors_in_cave = sum(1 for w in environment.warriors if w.location == "Cave")
        buffer_needed = 0
        if warriors_in_cave > 0 and warriors_in_cave <= 2:
            buffer_needed = 1  # Keep 1 warrior in village to avoid total gap

        # Stagger: if multiple warriors in village, don't send all same step
        # Use step parity to stagger when we have >2 warriors to deploy
        warriors_to_send = warriors_r[:]
        if len(warriors_to_send) > 2 and warriors_in_cave >= 3:
            # Stagger: only send 1-2 per step
            keep_in_village = len(warriors_to_send) - 2
            for c in warriors_to_send[-keep_in_village:]:
                # Keep them as farm buffer (minimal production loss)
                environment.assign_group(c, "farm")
            warriors_to_send = warriors_to_send[:len(warriors_to_send) - keep_in_village]

        for i, c in enumerate(warriors_to_send):
            if i == 0 and buffer_needed > 0 and len(warriors_to_send) > 1:
                # Keep first as buffer, send rest
                environment.assign_group(c, "farm")
                buffer_needed -= 1
            else:
                environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        # --- Priority 1: Return to village if about to starve ---
        # steps_since_meal >= 4: travel takes 1 step, arrive at village with 5, eat next step. Safe.
        # steps_since_meal >= 5: arrive at village with 6, ALREADY STARVED. Too late.
        need_food = [c for c in components if c.steps_since_meal >= 4]
        others = [c for c in components if c.steps_since_meal < 4]

        # Stagger departures: if ALL would leave, keep the least urgent (counter=4)
        # and send those with higher counter first. But counter=4 is the max we'd see here.
        # If all have counter=4 and there are >1, send all - can't avoid the gap.
        # If some have counter=4 and others have counter<4, send the 4s.

        # Sort by urgency: higher steps_since_meal leave first
        need_food.sort(key=lambda c: -c.steps_since_meal)

        # If ALL cave warriors would leave and we can avoid total gap,
        # keep those with exactly counter=4 if others also have counter=4
        # (they arrive at village with 5, eat - still safe with 1 step margin)
        # Actually we MUST send all >= 4. If steps=4, next step without action=5, then 6=starve.
        # They MUST go. No way to keep them.

        for c in need_food:
            environment.assign_group(c, "village")

        # --- Priority 2: Everyone else attacks ---
        # Critical: prevent dragon regeneration (5 HP/step when unattacked)
        for c in others:
            environment.assign_group(c, "attack")
```