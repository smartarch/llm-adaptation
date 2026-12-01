from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = environment.farm.wheat
        hungry = [c for c in components if c.steps_since_meal >= 4]
        ready = [c for c in components if c.steps_since_meal < 4]

        # 1) Eat if close to starving
        for c in hungry:
            environment.assign_group(c, "eat")

        farmers = [c for c in ready if c.role == "Farmer"]
        warriors = [c for c in ready if c.role == "Warrior"]

        # 2) Spawn new warriors if we can afford it (leave a food buffer)
        spawned = set()
        if wheat >= 20 and len(farmers) >= 2:
            for c in farmers[:2]:
                environment.assign_group(c, "spawn warrior")
                spawned.add(id(c))
            farmers = farmers[2:]

        # 3) Healthy warriors go to the Cave
        for c in warriors:
            if c.hp >= 3:
                environment.assign_group(c, "cave")
                spawned.add(id(c))
            else:
                spawned.add(id(c))  # stay in village (no group available for rest)

        # 4) Remaining farmers farm
        for c in farmers:
            if id(c) not in spawned:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        dragon_hp = environment.dragon.hp
        attackers = [c for c in components if c.role == "Warrior" and c.hp > 1
                     and c.steps_since_meal < 4 and not (c.hp <= 1)]
        starving_or_weak = [c for c in components if c not in attackers]

        # Everyone who can fight attacks (keep pressure so Dragon can't regen)
        for c in attackers:
            if dragon_hp > 0:
                environment.assign_group(c, "attack")
            else:
                environment.assign_group(c, "attack")

        # Hungry, starving or badly wounded villagers head home to recover/eat
        for c in starving_or_weak:
            environment.assign_group(c, "village")