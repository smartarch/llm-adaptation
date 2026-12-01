

Looking at the results, we're at 67% win rate. The seed=3 failure happens because warriors sometimes return to cave too quickly without attacking enough, wasting steps. The key improvements:

1. **Only send warriors to cave when sm <= 2** - guarantees they can attack at least 2 times before needing to return
2. **Track cave steps per warrior** - don't let them return before 2 attacks
3. **Be more aggressive with spawning and cave assignments** to maximize DPS
4. **Farmers NEVER go to cave** - they're too fragile and deal minimal damage

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Track how many steps each component has spent in the cave
        self.cave_steps = {}  # id(c) -> number of consecutive steps in cave

    def assign_in_village(self, components, environment, group_ids, step):
        wheat = environment.farm.wheat
        all_warriors = environment.warriors
        all_farmers = environment.farmers
        n_warriors = len(all_warriors)
        n_total = n_warriors + len(all_farmers)

        eat_list = []
        spawn_warrior = []
        spawn_farmer = []
        farm_list = []
        cave_list = []
        done_ids = set()

        # 1) Anyone at sm >= 4 must eat (travel takes 1 step, arrive at sm=5, eat)
        for c in components:
            if c.steps_since_meal >= 4:
                eat_list.append(c)
                done_ids.add(id(c))

        remaining = [c for c in components if id(c) not in done_ids]
        farmers_rem = [c for c in remaining if c.role == "Farmer"]
        warriors_rem = [c for c in remaining if c.role == "Warrior"]

        # 2) Aggressive warrior spawning
        if n_warriors < 4 and wheat >= 12 and len(farmers_rem) >= 3:
            spawn_warrior = farmers_rem[:2]
            farmers_rem = farmers_rem[2:]
            for c in spawn_warrior:
                done_ids.add(id(c))
        elif n_warriors == 0 and wheat >= 12 and len(farmers_rem) >= 2:
            spawn_warrior = farmers_rem[:2]
            farmers_rem = farmers_rem[2:]
            for c in spawn_warrior:
                done_ids.add(id(c))

        # 3) Spawn farmers if total villagers are low
        if not spawn_warrior and n_total < 5 and wheat >= 10 and len(farmers_rem) >= 3:
            spawn_farmer = farmers_rem[:2]
            farmers_rem = farmers_rem[2:]
            for c in spawn_farmer:
                done_ids.add(id(c))

        # 4) Send healthy warriors to cave (only if sm <= 2 so they get 2+ attacks)
        for c in warriors_rem:
            if c.hp >= 2 and c.steps_since_meal <= 2:
                cave_list.append(c)
                done_ids.add(id(c))
                self.cave_steps[id(c)] = 0  # just entering cave
            elif c.steps_since_meal >= 3 and c.steps_since_meal < 4:
                # sm=3: can still send but will only get 1-2 attacks
                # Better to eat now and send fresh next cycle
                eat_list.append(c)
                done_ids.add(id(c))
            elif c.hp <= 1:
                eat_list.append(c)
                done_ids.add(id(c))
            elif c.steps_since_meal <= 3 and c.hp >= 2:
                # sm=3, marginal but send if desperate
                cave_list.append(c)
                done_ids.add(id(c))
                self.cave_steps[id(c)] = 0
            else:
                eat_list.append(c)
                done_ids.add(id(c))

        # 5) All remaining farmers farm (never send farmers to cave)
        for c in farmers_rem:
            if id(c) not in done_ids:
                farm_list.append(c)
                done_ids.add(id(c))

        # Safety: unassigned go to farm
        for c in components:
            if id(c) not in done_ids:
                farm_list.append(c)

        # Execute assignments
        for c in eat_list:
            environment.assign_group(c, "eat")
        for c in spawn_warrior:
            environment.assign_group(c, "spawn warrior")
        for c in spawn_farmer:
            environment.assign_group(c, "spawn farmer")
        for c in farm_list:
            environment.assign_group(c, "farm")
        for c in cave_list:
            environment.assign_group(c, "cave")

    def assign_in_cave(self, components, environment, group_ids, step):
        attack = []
        go_village = []
        done_ids = set()

        for c in components:
            cid = id(c)
            # Increment cave step counter
            if cid not in self.cave_steps:
                self.cave_steps[cid] = 0
            self.cave_steps[cid] += 1

            must_eat = c.steps_since_meal >= 4
            too_weak = c.hp <= 1
            is_farmer = c.role == "Farmer"
            attacks_enough = self.cave_steps[cid] >= 2

            if must_eat and (attacks_enough or is_farmer):
                go_village.append(c)
                done_ids.add(cid)
                self.cave_steps.pop(cid, None)
            elif too_weak and (attacks_enough or is_farmer):
                go_village.append(c)
                done_ids.add(cid)
                self.cave_steps.pop(cid, None)
            elif is_farmer:
                go_village.append(c)
                done_ids.add(cid)
                self.cave_steps.pop(cid, None)
            else:
                # Attack the dragon
                attack.append(c)
                done_ids.add(cid)

        # Handle edge case: must_eat but haven't attacked enough yet
        # In this case, let them attack one more time then go next step
        for c in components:
            cid = id(c)
            if cid not in done_ids:
                # sm=4 but hasn't attacked enough - one more attack, go next step
                if c.steps_since_meal >= 4:
                    # Must go even if attacks constraint violated (survival > optional)
                    go_village.append(c)
                    done_ids.add(cid)
                    self.cave_steps.pop(cid, None)
                elif c.steps_since_meal >= 3:
                    # One more step then go
                    go_village.append(c)
                    done_ids.add(cid)
                    self.cave_steps.pop(cid, None)
                else:
                    attack.append(c)
                    done_ids.add(cid)

        for c in go_village:
            environment.assign_group(c, "village")
        for c in attack:
            environment.assign_group(c, "attack")

        # Clean up cave_steps for dead/removed warriors periodically
        if step % 5 == 0:
            all_alive_ids = set()
            for w in environment.warriors:
                all_alive_ids.add(id(w))
            for f in environment.farmers:
                all_alive_ids.add(id(f))
            stale = [k for k in self.cave_steps if k not in all_alive_ids]
            for k in stale:
                del self.cave_steps[k]
```