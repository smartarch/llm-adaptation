The previous version could leave two available villagers farming instead of using them to spawn, preventing the army from rebuilding. This revision allows both to spawn, builds a small warrior force before launching, and continues recruiting during combat. It always returns Cave villagers at a meal counter of 4.

I can’t verify the reported test cases without running the simulator; the strategy remains subject to Dragon-attack randomness.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.launched = False
        self.launch_step = None

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        farmers = list(environment.farmers)
        warriors = list(environment.warriors)
        population = len(farmers) + len(warriors)
        wheat = environment.farm.wheat
        assignments = {}

        village_warriors = [
            v for v in villagers if v.role == "Warrior"
        ]

        # Build a force before exposing warriors to the Dragon. Start earlier
        # if the deadline is approaching or combat has already begun.
        if not self.launched and (
            len(village_warriors) >= 5
            or step >= 10
            or environment.dragon.hp < 100
        ):
            self.launched = True
            self.launch_step = step

        # Feed before spending wheat on recruitment.
        hungry = sorted(
            (
                v for v in villagers
                if v.steps_since_meal >= 4
                or (v.role == "Warrior" and v.steps_since_meal >= 3)
            ),
            key=lambda v: (v.steps_since_meal, -v.hp),
            reverse=True,
        )
        for v in hungry:
            if wheat >= 1:
                assignments[id(v)] = "eat"
                wheat -= 1

        available = [
            v for v in villagers
            if id(v) not in assignments and v.steps_since_meal < 4
        ]

        # Recruit while retaining a meal reserve. Before combat, warriors
        # are preferred as parents so farmers can produce more wheat.
        # During combat, farmers are preferred so warriors can attack.
        candidates = sorted(
            available,
            key=lambda v: (
                (v.role != "Farmer") if self.launched
                else (v.role != "Warrior"),
                v.steps_since_meal,
                -v.hp,
            ),
        )

        projected_warriors = len(warriors)
        reserve = max(3, population)

        while (
            step < 27
            and projected_warriors < 8
            and len(candidates) >= 2
            and wheat >= 12 + reserve
        ):
            first = candidates.pop(0)
            second = candidates.pop(0)
            assignments[id(first)] = "spawn warrior"
            assignments[id(second)] = "spawn warrior"
            wheat -= 12
            projected_warriors += 1
            reserve += 1

        remaining_warriors = [
            v for v in villagers
            if id(v) not in assignments
            and v.role == "Warrior"
            and v.steps_since_meal <= 2
        ]

        # Split the initial deployment across two turns to reduce gaps
        # in attacks when the first wave returns to eat.
        if self.launched and step == self.launch_step:
            send_count = max(1, (len(remaining_warriors) + 1) // 2)
        elif self.launched:
            send_count = len(remaining_warriors)
        else:
            send_count = 0

        remaining_warriors.sort(
            key=lambda v: (v.steps_since_meal, -v.hp)
        )
        for v in remaining_warriors[:send_count]:
            assignments[id(v)] = "cave"

        # Keep farmers producing food and available for recruitment.
        # In the final stretch, send surplus farmers to help finish.
        village_farmers = [
            v for v in villagers
            if v.role == "Farmer" and id(v) not in assignments
        ]
        if self.launched and (
            environment.dragon.hp <= 12 or step >= 25
        ):
            village_farmers.sort(
                key=lambda v: (v.steps_since_meal, -v.hp)
            )
            for v in village_farmers[2:]:
                if v.steps_since_meal <= 2:
                    assignments[id(v)] = "cave"

        # A lone survivor cannot recruit; attempt an attack rather than
        # farming until the deadline.
        if population == 1 and self.launched:
            for v in villagers:
                if id(v) not in assignments and v.steps_since_meal <= 2:
                    assignments[id(v)] = "cave"

        for v in villagers:
            environment.assign_group(
                v, assignments.get(id(v), "farm")
            )

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for v in components:
            group = "village" if v.steps_since_meal >= 4 else "attack"
            environment.assign_group(v, group)
```