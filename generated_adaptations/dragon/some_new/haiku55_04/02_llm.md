## Strategy: Warriors Hunt, Farmers Feed and Breed

The Dragon has 100 HP and regenerates 5 HP per step without attacks, so the damage rate matters most. A Warrior deals 3 damage per attack versus 1 for a Farmer, and Farmers produce more wheat. The strategy therefore splits the roles:

1. **Warriors are the attackers.** Fed warriors (`steps_since_meal <= 2`) go to the Cave and attack. Warriors that have not eaten recently return to the Village, which keeps them from starving on the six-step limit.
2. **Farmers stay on the farm.** They produce the wheat needed for food and spawning. A Farmer only enters the Cave to attack if no fed Warrior remains and it has enough HP to survive the Dragon's counterattacks.
3. **Eating has priority.** Any villager with `steps_since_meal >= 3` is sent to eat, starting with the most starved. Eating stops once the wheat runs out, and the threshold leaves a margin before the six-step starvation limit (the trip out and back also takes steps).
4. **Spawning reinforces the attack.** When enough wheat remains after feeding, two fed Farmers are placed in "spawn warrior" to create a new Warrior. Spawning stops at a population cap so the Village keeps enough farmers for food.
5. **Cave retreat.** Cave villagers that have gone too long without food (`steps_since_meal >= 3`) return to the Village to eat, so attackers do not starve.

Every component is assigned in each step, and only the group IDs from the specification are used.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    # A villager that has not eaten for this many steps must eat now
    EAT_THRESHOLD = 3
    # A villager may stay in the Cave and attack only while steps_since_meal <= this
    CAVE_MAX_SINCE_MEAL = 2
    # Cap on the total number of warriors we try to maintain
    MAX_WARRIORS = 10
    # Minimum number of fed farmers that must remain on the farm after spawning
    MIN_FARMERS_FOR_SPAWN = 3
    # Farmers attack only when they have more HP than this
    FARMER_MIN_HP_TO_ATTACK = 2

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def assign_in_village(self, components, environment, group_ids, step: int):
        wheat = int(environment.farm.wheat)

        # 1. Feeding: the most starved villagers eat first, limited by available wheat
        hungry = [c for c in components if c.steps_since_meal >= self.EAT_THRESHOLD]
        hungry.sort(key=lambda c: -c.steps_since_meal)
        eating = hungry[:max(0, wheat)]
        eating_ids = {id(c) for c in eating}
        for c in eating:
            environment.assign_group(c, "eat")
        wheat_left = wheat - len(eating)

        fed = [c for c in components if id(c) not in eating_ids]

        # 2. Spawning: create a new Warrior from two fed Farmers if affordable
        spawn_ids = set()
        fed_farmers = [c for c in fed if c.role == "Farmer"]
        num_warriors = len(environment.warriors)
        if (wheat_left >= 12
                and len(fed_farmers) >= self.MIN_FARMERS_FOR_SPAWN
                and num_warriors < self.MAX_WARRIORS):
            spawners = fed_farmers[:2]
            for c in spawners:
                environment.assign_group(c, "spawn warrior")
                spawn_ids.add(id(c))
            wheat_left -= 12

        # 3. Remaining villagers: recently fed warriors go hunting, the rest farm
        for c in fed:
            if id(c) in spawn_ids:
                continue
            if c.role == "Warrior" and c.steps_since_meal <= self.CAVE_MAX_SINCE_MEAL:
                environment.assign_group(c, "cave")
            else:
                environment.assign_group(c, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        has_fed_warrior = any(
            c.role == "Warrior" and c.steps_since_meal <= self.CAVE_MAX_SINCE_MEAL
            for c in components
        )
        for c in components:
            fed = c.steps_since_meal <= self.CAVE_MAX_SINCE_MEAL
            if c.role == "Warrior":
                if fed:
                    environment.assign_group(c, "attack")
                else:
                    # Starving soon: return to the Village to eat
                    environment.assign_group(c, "village")
            else:
                # Farmers only join the fight if no fed warrior is present
                # and they are healthy enough to survive the Dragon's counterattacks
                if (not has_fed_warrior and fed
                        and c.hp > self.FARMER_MIN_HP_TO_ATTACK):
                    environment.assign_group(c, "attack")
                else:
                    environment.assign_group(c, "village")
```