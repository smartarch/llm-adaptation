The strategy prioritizes meals before villagers reach the starvation threshold, keeps farmers in the Village to sustain food production, and cycles healthy warriors between the Cave and Village. Cave warriors attack whenever they are healthy and recently fed; they return to eat before starvation or when critically injured. If the Cave’s available warriors can finish the Dragon immediately, the strategy lets them attack even if they would otherwise retreat. It spawns warriors only when the food reserve is large enough to support the population.

```py
from generated_adaptations.base_classes.dragon import DragonHuntAdaptation


class SmartAdaptation(DragonHuntAdaptation):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    @staticmethod
    def _assign(environment, component, group_id):
        environment.assign_group(component, group_id)

    def assign_in_village(self, components, environment, group_ids, step: int):
        villagers = list(components)
        wheat = max(0, environment.farm.wheat)
        dragon_hp = environment.dragon.hp

        # Eat with a margin before the starvation threshold. If food is scarce,
        # feed the villagers who have gone longest without a meal first.
        due = sorted(
            (v for v in villagers if v.steps_since_meal >= 4),
            key=lambda v: (-v.steps_since_meal, v.hp),
        )
        fed = set()
        for villager in due:
            if wheat < 1:
                break
            self._assign(environment, villager, "eat")
            wheat -= 1
            fed.add(villager)

        remaining = [v for v in villagers if v not in fed]

        all_farmers = list(environment.farmers)
        all_warriors = list(environment.warriors)
        population = max(1, len(all_farmers) + len(all_warriors))

        # Use a pair of residents to spawn when the food stockpile can pay
        # the cost while leaving a reasonable reserve for the population.
        spawn_candidates = [
            v for v in remaining
            if v.steps_since_meal < 4 and v.hp > 0
        ]
        farmer_count = len(all_farmers)
        spawn_role = None
        if dragon_hp > 0 and len(spawn_candidates) >= 2:
            if farmer_count == 0 and wheat >= 10 + 2 * population:
                spawn_role = "spawn farmer"
            elif wheat >= 12 + 2 * population:
                spawn_role = "spawn warrior"

        spawned = set()
        if spawn_role:
            # Prefer farmers for spawning so healthy warriors can reach the Cave.
            spawn_candidates.sort(
                key=lambda v: (v.role != "Farmer", -v.hp, v.steps_since_meal)
            )
            for villager in spawn_candidates[:2]:
                self._assign(environment, villager, spawn_role)
                spawned.add(villager)

        for villager in remaining:
            if villager in spawned:
                continue

            # Warriors are the main source of damage. Send healthy, recently
            # fed ones to the Cave; keep critically injured ones in the Village.
            if (
                dragon_hp > 0
                and villager.role == "Warrior"
                and villager.hp >= 2
                and villager.steps_since_meal <= 3
            ):
                self._assign(environment, villager, "cave")
            else:
                # Farmers produce more food here; warriors not ready to travel
                # still contribute what they can by working.
                self._assign(environment, villager, "farm")

    def assign_in_cave(self, components, environment, group_ids, step: int):
        villagers = list(components)
        dragon_hp = environment.dragon.hp

        # If the available warriors can kill the Dragon this turn, prioritize
        # the kill over retreating to eat or preserve low-health attackers.
        possible_damage = sum(
            3 if v.role == "Warrior" else 1
            for v in villagers
            if v.hp > 0 and v.steps_since_meal < 6
        )
        finish_now = dragon_hp > 0 and possible_damage >= dragon_hp

        for villager in villagers:
            if dragon_hp <= 0:
                self._assign(environment, villager, "village")
            elif villager.role != "Warrior":
                # Farmers are better used producing food in the Village.
                self._assign(environment, villager, "village")
            elif villager.steps_since_meal >= 6:
                # Starving villagers cannot damage the Dragon; send them home.
                self._assign(environment, villager, "village")
            elif not finish_now and (
                villager.steps_since_meal >= 4 or villager.hp <= 1
            ):
                # Leave enough time to travel home and eat before starvation;
                # withdraw fragile warriors when there is no immediate kill.
                self._assign(environment, villager, "village")
            else:
                self._assign(environment, villager, "attack")
```