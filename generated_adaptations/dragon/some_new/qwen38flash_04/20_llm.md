

Looking at the remaining failures (seed=1, seed=3, no_initial_warriors), the issue is that with my "send all eligible warriors at once" approach, they all cycle in sync, creating 2-3 step gaps per cycle where the dragon regenerates 5 HP/step. With synchronized warriors the net damage is too low to kill 100 HP in 30 steps.

The fix: **stagger warrior departures** so there's continuous attack coverage. I'll send at most 1 warrior every 3 steps (matching the ~3-step attack window), and only send everyone in emergencies (0 attackers). I'll also be more aggressive about spawning warriors to build up a roster of 3-4 that can maintain staggered coverage.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.steps_since_send = 99  # allow sending immediately

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        dragon_hp = environment.dragon.hp
        total_villagers = len(environment.warriors) + len(environment.farmers)
        total_warriors = len(environment.warriors)

        # Warriors currently in cave who will still be attacking next step (ssm < 4)
        cave_warriors = [w for w in environment.warriors if w.location == "Cave"]
        attackers_next = len([w for w in cave_warriors if w.steps_since_meal < 4])

        # --- Priority 1: EAT anyone with ssm >= 4 ---
        assigned_ids = set()
        for comp in components:
            if comp.steps_since_meal >= 4:
                environment.assign_group(comp, "eat")
                assigned_ids.add(id(comp))

        remaining = [c for c in components if id(c) not in assigned_ids]
        if not remaining:
            self.steps_since_send += 1
            return

        warriors = [c for c in remaining if c.role == "Warrior"]
        farmers = [c for c in remaining if c.role == "Farmer"]

        if dragon_hp <= 0:
            for c in remaining:
                environment.assign_group(c, "farm")
            self.steps_since_send += 1
            return

        # --- Priority 2: Staggered warrior deployment ---
        # Eligible warriors: ssm <= 2 (arrive cave with ssm <= 3, get 1-3 attacks)
        # ssm=3 warriors can't usefully attack (arrive cave at ssm=4 → forced to leave).
        eligible = [w for w in warriors if w.steps_since_meal <= 2]
        ineligible = [w for w in warriors if w.steps_since_meal == 3]

        self.steps_since_send += 1

        if attackers_next == 0:
            # Emergency: nobody attacking → send all eligible immediately
            to_send = eligible
        elif self.steps_since_send >= 3:
            # Stagger: send 1 fresh warrior per ~3 steps to maintain coverage
            eligible_sorted = sorted(eligible, key=lambda w: w.steps_since_meal)
            to_send = eligible_sorted[:1]
        else:
            to_send = []

        sent_ids = set(id(w) for w in to_send)
        for w in to_send:
            environment.assign_group(w, "cave")
        if to_send:
            self.steps_since_send = 0

        # Remaining eligible warriors: farm (build up wheat, stay ready)
        for w in eligible:
            if id(w) not in sent_ids:
                environment.assign_group(w, "farm")

        # Ineligible warriors (ssm=3): eat now so they're fresh soon
        # Actually ssm=3 will reach ssm=4 next step → must eat next step. Eating now resets
        # them to ssm=0, making them eligible immediately next step.
        for w in ineligible:
            environment.assign_group(w, "eat")

        # --- Priority 3: Aggressive warrior spawning ---
        # We need 3-4 warriors total to maintain staggered continuous attack coverage.
        # Keep minimal farmers for food, use rest to spawn warriors.
        reserve = max(2, total_villagers // 2)  # lean buffer for meals
        available_wheat = max(0, wheat - reserve)
        max_affordable = available_wheat // 12

        num_farmers = len(farmers)
        # Keep at least 1 farmer farming for wheat (1 farmer produces 5/step which sustains ~30 villagers' eating)
        min_farmers = 1
        available_for_spawn = max(0, num_farmers - min_farmers)
        max_pairs = available_for_spawn // 2

        desired_pairs = 0

        if total_warriors == 0:
            # CRITICAL: no warriors at all. Spawn max possible.
            max_pairs_all = num_farmers // 2
            desired_pairs = min(max_pairs_all, max_affordable)
        elif total_warriors < 4:
            # Build up to 4 warriors
            desired_pairs = min(max_pairs, max_affordable)
        elif total_villagers < 5:
            # Population building
            desired_pairs = min(max_pairs, max_affordable)
        else:
            # Maintenance spawning to replace losses
            desired_pairs = min(max_pairs, max_affordable, 1)

        # Always try at least 1 pair if < 5 villagers and affordable (optional constraint hint)
        if total_villagers < 5 and num_farmers >= 2 and available_wheat >= 12:
            desired_pairs = max(desired_pairs, 1)

        desired_pairs = min(desired_pairs, num_farmers // 2)

        for i in range(desired_pairs * 2):
            environment.assign_group(farmers[i], "spawn warrior")
        for i in range(desired_pairs * 2, num_farmers):
            environment.assign_group(farmers[i], "farm")

    def assign_in_cave(self, components, environment, group_ids, step):
        dragon_hp = environment.dragon.hp
        for comp in components:
            if comp.steps_since_meal >= 4:
                # Must leave now: arrive village ssm=5, eat at ssm=5 → safe
                environment.assign_group(comp, "village")
            elif dragon_hp > 0:
                environment.assign_group(comp, "attack")
            else:
                environment.assign_group(comp, "cave")
```