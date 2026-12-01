Here is a report from running unit tests on your implementation:

...................FF....FF....FF....F...F.FF....F.                      [100%]
================================== FAILURES ===================================
________ TestAdaptSystem.test_no_invalid_assignments[initial_wheat=15] ________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Susan" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Deborah" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Margaret" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Michelle" to "eat".
____ TestAdaptSystem.test_no_invalid_assignments[initial_wheat=15,seed=1] _____
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Helen" to "eat".
_____________ TestAdaptSystem.test_all_assigned[initial_wheat=15] _____________
The following components have not been assigned to a group:
- in 'assign_in_village': Susan (Farmer), Deborah (Farmer), Margaret (Warrior), Michelle (Warrior)
Each component must be assigned exactly once.
_________ TestAdaptSystem.test_all_assigned[initial_wheat=15,seed=1] __________
The following components have not been assigned to a group:
- in 'assign_in_village': Helen (Warrior)
Each component must be assigned exactly once.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15] _
Only 0 wheat will be left after step 20 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Susan, Deborah, Edward). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 21 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Susan, Deborah, Edward). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 22 (after the meals, spawning and farming in this step), but 4 villagers will have to eat in the next step (Susan, Deborah, Edward, Donald). Keep enough wheat in reserve for the meals that are due.
(violated 7 times in total, at steps 20, 21, 22, 23, 24, 25, 26)

Villager Susan has not eaten for 6 steps, so they are starving (step 22). Every villager must eat at least once in every 6 consecutive steps.
Villager Deborah has not eaten for 6 steps, so they are starving (step 22). Every villager must eat at least once in every 6 consecutive steps.
Villager Edward has not eaten for 6 steps, so they are starving (step 22). Every villager must eat at least once in every 6 consecutive steps.
(violated 10 times in total, at steps 22, 23, 24, 25, 26)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15,seed=1] _
Only 0 wheat will be left after step 12 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Helen). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 22 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Robert). Keep enough wheat in reserve for the meals that are due.
(violated 2 times in total, at steps 12, 22)

Villager Helen has not eaten for 6 steps, so they are starving (step 14). Every villager must eat at least once in every 6 consecutive steps.
Villager Robert has not eaten for 6 steps, so they are starving (step 24). Every villager must eat at least once in every 6 consecutive steps.
(violated 2 times in total, at steps 14, 24)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[initial_wheat=15] _
To win the game, the Dragon must be killed.
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[seed=3] __
Warrior Edward moved to the Cave at step 20, but they did not attack the Dragon at least 2 times in the next 4 steps. After moving to the Cave, a warrior should attack the Dragon at least 2 times before returning to the Village.
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[initial_wheat=15] _
Warrior Michelle moved to the Cave at step 16, but they did not attack the Dragon at least 2 times in the next 4 steps. After moving to the Cave, a warrior should attack the Dragon at least 2 times before returning to the Village.
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[initial_wheat=15,seed=1] _
Warrior Helen moved to the Cave at step 21, but they did not attack the Dragon at least 2 times in the next 4 steps. After moving to the Cave, a warrior should attack the Dragon at least 2 times before returning to the Village.
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated_at_the_end[initial_wheat=15] _
At least one new farmer should be spawned to increase the chance of killing the Dragon.
================================ Test Results =================================
TestAdaptSystem::test_no_repeated_assignments:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_no_invalid_groups:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_no_invalid_assignments:
 - failed for: initial_wheat=15, initial_wheat=15,seed=1
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors
TestAdaptSystem::test_all_assigned:
 - failed for: initial_wheat=15, initial_wheat=15,seed=1
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors
TestAdaptRequiredConstraints::test_no_required_constraints_violated:
 - failed for: initial_wheat=15, initial_wheat=15,seed=1
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors
TestAdaptRequiredConstraints::test_no_required_constraints_violated_at_the_end:
 - failed for: initial_wheat=15
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15,seed=1
TestAdaptOptionalConstraints::test_no_optional_constraints_violated:
 - failed for: seed=3, initial_wheat=15, initial_wheat=15,seed=1
 - passed for: seed=1, seed=2, no_initial_warriors
TestAdaptOptionalConstraints::test_no_optional_constraints_violated_at_the_end:
 - failed for: initial_wheat=15
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15,seed=1
11 failed, 40 passed in 4.07s

Update your code to fix the failing tests. Only the system and required tests need to be fixed, the optional tests are just hints for improving your solution.

We also evaluated your code in a simulation of the game. You achieved a win rate of 100%. The average number of turns (steps) to win was 21.0 (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
