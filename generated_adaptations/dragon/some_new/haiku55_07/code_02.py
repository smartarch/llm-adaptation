from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Continuous-attack strategy with scheduled feeding.

    - Villagers in the Cave attack every step, and return to the Village
      once they have gone 3 steps without eating (so they never starve).
    - In the Village, villagers that have gone >= 2 steps without eating
      are sent to eat (limited by available wheat).
    - Fed villagers with low hunger are sent to the Cave to attack.
    - If wheat allows and there is enough time left, two spare villagers
      are used to spawn a Warrior (3 damage per attack, the best damage dealer).
    - Everyone else farms wheat.
    """

    EAT_THRESHOLD = 2       # village: eat when steps_since_meal >= this
    CAVE_SEND_MAX = 2       # village: send to cave when steps_since_meal <= this
    CAVE_RETURN = 3         # cave: go back to village when steps_since_meal >= this
    WARRIOR_COST = 12
    SPAWN_MIN_STEPS_LEFT = 10
    MAX_STEPS = 30

    def assign_in_village(self, components, environment, group_ids, step: int):
        comps = list(components)
        wheat = environment.farm.wheat
        steps_left = self.MAX_STEPS - step

        # 1) Feeding: the hungriest villagers eat first, as wheat allows.
        must_eat = sorted(
            [c for c in comps if c.steps_since_meal >= self.EAT_THRESHOLD],
            key=lambda c: -c.steps_since_meal,
        )
        eating = []
        budget = wheat
        for c in must_eat:
            eating.append(c)
            if budget >= 1:
                budget -= 1
        for c in eating:
            environment.assign_group(c, "eat")

        remaining = [c for c in comps if c not in eating]

        # 2) Attackers: fed villagers with low hunger go to the Cave.
        to_cave = [c for c in remaining if c.steps_since_meal <= self.CAVE_SEND_MAX]
        for c in to_cave:
            environment.assign_group(c, "cave")

        remaining = [c for c in remaining if c not in to_cave]

        # 3) Spawning: use two spare villagers to create a Warrior if affordable.
        spawn_group = []
        if (budget >= self.WARRIOR_COST
                and steps_left >= self.SPAWN_MIN_STEPS_LEFT
                and len(remaining) >= 2):
            # Prefer Farmers as spawn sources so Warriors stay on the front line.
            candidates = sorted(remaining, key=lambda c: 0 if c.role == "Farmer" else 1)
            spawn_group = candidates[:2]
            for c in spawn_group:
                environment.assign_group(c, "spawn warrior")

        remaining = [c for c in remaining if c not in spawn_group]

        # 4) Everyone else farms wheat.
        for c in remaining:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            if c.steps_since_meal >= self.CAVE_RETURN:
                # Hungry: go back to eat before starving.
                environment.assign_group(c, "village")
            else:
                # Fed enough: keep hitting the Dragon.
                environment.assign_group(c, "attack")