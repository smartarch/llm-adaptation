The strategy builds a small warrior force, then sends warriors to the Cave while farmers maintain the food supply. Cave villagers return when their next step would bring them close to starvation; they stay to attack instead if the current force can kill the Dragon immediately. Food and spawning decisions use the wheat currently visible, without assuming that farming proceeds before eating or spawning.

This is a heuristic: limited starting food, unlucky Dragon attacks, or too few villagers can make the feeding requirement or victory impossible.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._launched = False
        self._last_step = None

    def _sync_step(self, step):
        # Permit reuse of the adaptation instance for a new game.
        if self._last_step is not None and step < self._last_step:
            self._launched = False
        self._last_step = step

    @staticmethod
    def _damage(villager):
        return 3 if villager.role == "Warrior" else 1

    def assign_in_village(self, components, environment, group_ids, step: int):
        self._sync_step(step)
        villagers = list(components)
        warriors = list(environment.warriors)
        farmers = list(environment.farmers)
        all_villagers = warriors + farmers

        cave_warriors = sum(
            1 for warrior in warriors if warrior.location == "Cave"
        )
        if cave_warriors:
            self._launched = True

        # Launch early with four warriors, or use the available force if
        # building up is taking too long.
        launch = (
            self._launched
            or len(warriors) >= 4
            or step >= 10
            or len(all_villagers) < 2
        )

        assignments = {}
        wheat = max(0, int(environment.farm.wheat))

        # Feed villagers who must eat now first. Feed warriors approaching
        # deployment a little earlier so they have useful time in the Cave.
        meal_candidates = sorted(
            range(len(villagers)),
            key=lambda i: (
                villagers[i].steps_since_meal >= 5,
                villagers[i].steps_since_meal,
                -villagers[i].hp,
            ),
            reverse=True,
        )
        for i in meal_candidates:
            villager = villagers[i]
            needs_meal = villager.steps_since_meal >= 5
            prepare_to_deploy = (
                launch
                and villager.role == "Warrior"
                and villager.steps_since_meal >= 3
            )
            if wheat > 0 and (needs_meal or prepare_to_deploy):
                assignments[i] = "eat"
                wheat -= 1

        # Send fed warriors. A villager at meal age 3 or higher would
        # have little or no safe attacking time after traveling.
        if launch:
            for i, villager in enumerate(villagers):
                if (
                    i not in assignments
                    and villager.role == "Warrior"
                    and villager.steps_since_meal <= 2
                ):
                    assignments[i] = "cave"
                    self._launched = True

        # Late in the game, send spare farmers too, while keeping one
        # farmer in the Village when possible to produce food.
        if step >= 20 and self._launched:
            available_farmers = [
                i for i, villager in enumerate(villagers)
                if i not in assignments and villager.role == "Farmer"
            ]
            for i in available_farmers[1:]:
                if villagers[i].steps_since_meal <= 2:
                    assignments[i] = "cave"

        # Reserve food for villagers who will soon need a meal, including
        # those returning from the Cave. Do not count this turn's harvest.
        reserve = sum(
            1 for villager in all_villagers
            if villager.steps_since_meal >= 3
        )
        reserve = max(
            0,
            reserve - sum(1 for group in assignments.values() if group == "eat"),
        )

        # Spawn warriors while there is time for them to contribute.
        # Prefer using farmers as spawn partners after deployment, so any
        # remaining warriors can travel or prepare for travel.
        if step < 23:
            available = [
                i for i in range(len(villagers)) if i not in assignments
            ]
            available.sort(
                key=lambda i: (
                    villagers[i].role != "Farmer",
                    -villagers[i].steps_since_meal,
                )
            )
            needed = max(0, 7 - len(warriors))
            while len(available) >= 2 and needed > 0 and wheat - reserve >= 12:
                first = available.pop(0)
                second = available.pop(0)
                assignments[first] = "spawn warrior"
                assignments[second] = "spawn warrior"
                wheat -= 12
                needed -= 1

        # Every component is explicitly assigned, including those that
        # continue farming.
        for i, villager in enumerate(villagers):
            environment.assign_group(villager, assignments.get(i, "farm"))

    def assign_in_cave(self, components, environment, group_ids, step: int):
        self._sync_step(step)
        villagers = list(components)

        # Conservatively count only villagers who will not reach six
        # consecutive steps without food on this step.
        immediate_damage = sum(
            self._damage(villager)
            for villager in villagers
            if villager.steps_since_meal < 5
        )
        can_finish = immediate_damage >= environment.dragon.hp

        for villager in villagers:
            if can_finish and villager.steps_since_meal < 5:
                group = "attack"
            elif villager.steps_since_meal >= 4:
                # Travel now, then eat in the Village on the next step.
                group = "village"
            else:
                group = "attack"

            if group == "attack":
                self._launched = True
            environment.assign_group(villager, group)
```