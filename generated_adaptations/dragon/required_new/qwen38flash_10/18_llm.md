

Looking at this more carefully, I now understand the cycle timing issue. A warrior arriving at the cave with sm=1 gets 3 attacks (sm=1,2,3 then must leave at sm=4). Arriving with sm=2 or sm=3 wastes attacks. So the optimal cycle is:

- **Village sm=0**: travel to cave (arrive sm=1 → 3 attacks)
- **Village sm=1**: travel to cave (arrive sm=2 → 2 attacks)  
- **Village sm≥2**: eat (so next cycle starts fresh with 3 attacks)
- **Cave sm≤3**: attack
- **Cave sm≥4**: travel back to village (arrive sm=5, must eat next step)

The Dragon only regenerates when **nobody** attacks. Two perfectly staggered warriors = 3 dmg/step, needing 34 steps (>30). I need 3-4 warriors with staggered phases (offset by ~2 steps) to maintain ~4.5-6 dmg/step continuously. I'll spawn warriors as aggressively as possible from step 0, prioritizing getting 3+ attackers with staggered timing, while keeping enough farmers to feed everyone.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def _count_in_cave_attacking(self, environment):
        # Count warriors currently in cave who can attack this step (sm<=3)
        cnt = 0
        for w in environment.warriors:
            if w.location == "Cave" and w.steps_since_meal <= 3:
                cnt += 1
        return cnt

    def assign_in_village(self, components, environment, group_ids, step):
        if not components:
            return

        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp

        warriors = [c for c in components if c.role == "Warrior"]
        farmers = [c for c in components if c.role == "Farmer"]

        # Count attackers in cave this step
        attacking_in_cave = self._count_in_cave_attacking(environment)

        # --- FINAL ASSAULT: if everyone we have can finish the dragon, send all to cave ---
        # damage if everyone in village with sm<=2 goes to cave and attacks next step
        potential_next_dmg = sum(3 for c in warriors if c.steps_since_meal <= 2) + \
                             sum(3 for w in environment.warriors
                                 if w.location == "Cave" and w.steps_since_meal <= 3)
        # If dragon low and we have enough, send everyone capable
        if dragon_hp <= 30 and potential_next_dmg >= dragon_hp:
            for c in components:
                if c.steps_since_meal >= 4:
                    environment.assign_group(c, "eat")
                elif c.steps_since_meal <= 2:
                    environment.assign_group(c, "cave")
                else:
                    # sm=3: eat then they can join next cycle, but dragon is urgent
                    environment.assign_group(c, "eat")
            return

        # --- Handle warriors in village ---
        for c in warriors:
            if c.steps_since_meal <= 1:
                # Travel to cave (arrive sm=1 or sm=2 → 3 or 2 attacks)
                environment.assign_group(c, "cave")
            else:
                # sm>=2: eat to reset, next cycle gets 3 attacks
                environment.assign_group(c, "eat")

        # --- Handle farmers in village ---
        # Farmers at sm>=4 must eat (constraint: 4 in village could farm 1 more step,
        # but at sm=5 they're forced. To be safe use sm>=3 to eat to not be forced.)
        # Actually constraint: at sm=5 must eat or starve at sm=6. So sm=4 farm is OK.
        # But to be safe & simple, eat at sm>=4.
        hungry_farmers = [c for c in farmers if c.steps_since_meal >= 4]
        other_farmers = [c for c in farmers if c.steps_since_meal < 4]

        for c in hungry_farmers:
            environment.assign_group(c, "eat")

        total_w = len(environment.warriors)
        total_f = len(environment.farmers)

        # Estimate food needs: villagers at sm>=2 will need a meal in next 3 steps
        meals_reserve = 0
        for w in environment.warriors:
            if w.steps_since_meal >= 2:
                meals_reserve += 1
        for f in environment.farmers:
            if f.steps_since_meal >= 3:
                meals_reserve += 1
        food_reserve = meals_reserve + 2  # small buffer

        free_wheat = max(0, wheat - food_reserve)

        # Aggressively spawn warriors to get 3-5 for staggered coverage.
        # Need 2 farmers (not hungry) and 12 wheat.
        can_spawn = (free_wheat >= 12 and len(other_farmers) >= 3)

        if can_spawn:
            # Spawn as many warrior-pairs as reasonable (up to 2 per step if wheat allows)
            pairs = min(free_wheat // 12, (len(other_farmers) - 1) // 2)
            pairs = min(pairs, 2)
            if pairs < 1 and free_wheat >= 12 and len(other_farmers) >= 3:
                pairs = 1
            used = 0
            for c in other_farmers:
                if used < pairs * 2:
                    environment.assign_group(c, "spawn warrior")
                    used += 1
                else:
                    # farm or eat based on hunger
                    if c.steps_since_meal >= 3:
                        environment.assign_group(c, "eat")
                    else:
                        environment.assign_group(c, "farm")
        else:
            # No spawning; farm or eat
            for c in other_farmers:
                if c.steps_since_meal >= 3:
                    environment.assign_group(c, "eat")
                else:
                    environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        if not components:
            return

        dragon_hp = environment.dragon.hp

        # Warriors at sm>=4 MUST leave (arrive village sm=5, eat).
        # Warriors at sm<=3 attack.
        # Farmers: only attack if no warriors will attack this step (to prevent regen),
        #           otherwise send back (they're weak and 1 dmg is poor).

        # First, decide who will attack:
        will_attack_now = [c for c in components if c.steps_since_meal <= 3]
        warriors_attacking = [c for c in will_attack_now if c.role == "Warrior"]
        farmers_attacking = [c for c in will_attack_now if c.role == "Farmer"]
        total_dmg_now = sum(3 if c.role == "Warrior" else 1 for c in will_attack_now)

        # Kill shot: attack everyone available
        if total_dmg_now >= dragon_hp and dragon_hp <= 40:
            for c in components:
                if c.steps_since_meal <= 3:
                    environment.assign_group(c, "attack")
                else:
                    environment.assign_group(c, "village")
            return

        # How many warriors will be in cave next step (those traveling from village)?
        # Approximate: we already sent village warriors with sm<=1 to cave, they arrive next step sm<=2.

        for c in components:
            if c.steps_since_meal >= 4:
                environment.assign_group(c, "village")
            elif c.role == "Warrior":
                # Always attack if able (sm<=3). Prevents regen.
                environment.assign_group(c, "attack")
            else:
                # Farmer
                # Only attack if no warriors attacking this step (else regen happens).
                # Otherwise return to village.
                if len(warriors_attacking) == 0:
                    environment.assign_group(c, "attack")
                else:
                    environment.assign_group(c, "village")
```