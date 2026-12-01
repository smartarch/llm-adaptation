from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    """
    Strategy:
      - Village: feed villagers before they approach starvation, spawn warriors
        early while wheat allows, launch warriors to the cave once a strong
        enough force exists (or late enough in the game), farm otherwise.
      - Cave: keep attacking with all villagers that are healthy and fed;
        send starving or badly wounded villagers back to the village.
    """

    FEED_THRESHOLD = 3       # eat when steps_since_meal >= 3 (starvation at 6)
    RETREAT_THRESHOLD = 4    # leave cave when steps_since_meal >= 4
    SPAWN_STEP_LIMIT = 20    # stop spawning after this step
    LAUNCH_WARRIORS = 4      # send warriors to the cave with this many total
    LAUNCH_STEP = 15         # ...or at this step regardless
    WARRIOR_MIN_HP = 3
    WARRIOR_RETREAT_HP = 2
    FARMER_RETREAT_HP = 1

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        all_warriors = list(environment.warriors)
        all_farmers = list(environment.farmers)
        total_warriors = len(all_warriors)

        eat, spawn, cave, farm = [], [], [], []
        remaining = []

        # 1) Feed villagers approaching the starvation limit.
        for c in components:
            if c.steps_since_meal >= self.FEED_THRESHOLD:
                eat.append(c)
            else:
                remaining.append(c)

        # Wheat budget after this step's meals.
        budget = wheat - len(eat)

        # 2) Spawn a warrior if affordable (needs 2 villagers in spawn group).
        if step < self.SPAWN_STEP_LIMIT and budget >= 12 and len(remaining) >= 2:
            # Prefer farmers as the spawning pair; they are weaker attackers.
            farmers_rem = [c for c in remaining if c.role == "Farmer"]
            warriors_rem = [c for c in remaining if c.role == "Warrior"]
            pair = (farmers_rem + warriors_rem)[:2]
            if len(pair) == 2:
                spawn.extend(pair)
                for c in pair:
                    remaining.remove(c)
                budget -= 12

        # 3) Launch the assault when force is large enough or time is running out.
        launch = (total_warriors >= self.LAUNCH_WARRIORS) or (step >= self.LAUNCH_STEP)
        for c in remaining:
            if (c.role == "Warrior" and launch
                    and c.hp >= self.WARRIOR_MIN_HP
                    and c.steps_since_meal < self.FEED_THRESHOLD):
                cave.append(c)
            else:
                farm.append(c)

        # 4) Apply assignments.
        for c in eat:
            environment.assign_group(c, "eat")
        for c in spawn:
            environment.assign_group(c, "spawn warrior")
        for c in cave:
            environment.assign_group(c, "cave")
        for c in farm:
            environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        for c in components:
            needs_food = c.steps_since_meal >= self.RETREAT_THRESHOLD
            if c.role == "Warrior":
                too_weak = c.hp <= self.WARRIOR_RETREAT_HP
            else:
                too_weak = c.hp <= self.FARMER_RETREAT_HP

            if needs_food or too_weak:
                environment.assign_group(c, "village")
            else:
                environment.assign_group(c, "attack")