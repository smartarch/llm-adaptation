Here is a report from running unit tests on your implementation:

.................FFFF..FFFF..FFFF......ssssssssssss                      [100%]
================================== FAILURES ===================================
_____________ TestAdaptSystem.test_no_invalid_assignments[seed=3] _____________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Maria" to "eat".
______ TestAdaptSystem.test_no_invalid_assignments[no_initial_warriors] _______
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Sharon" to "eat".
________ TestAdaptSystem.test_no_invalid_assignments[initial_wheat=15] ________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Mary" to "eat".
____ TestAdaptSystem.test_no_invalid_assignments[initial_wheat=15,seed=1] _____
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Mary" to "eat".
__________________ TestAdaptSystem.test_all_assigned[seed=3] __________________
The following components have not been assigned to a group:
- in 'assign_in_village': Maria (Warrior)
Each component must be assigned exactly once.
___________ TestAdaptSystem.test_all_assigned[no_initial_warriors] ____________
The following components have not been assigned to a group:
- in 'assign_in_village': Sharon (Warrior)
Each component must be assigned exactly once.
_____________ TestAdaptSystem.test_all_assigned[initial_wheat=15] _____________
The following components have not been assigned to a group:
- in 'assign_in_village': Mary (Warrior)
Each component must be assigned exactly once.
_________ TestAdaptSystem.test_all_assigned[initial_wheat=15,seed=1] __________
The following components have not been assigned to a group:
- in 'assign_in_village': Mary (Warrior)
Each component must be assigned exactly once.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=3] __
Only 2 wheat will be left after step 15 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Charles, Elizabeth, Maria). Keep enough wheat in reserve for the meals that are due.

Villager Maria has not eaten for 6 steps, so they are starving (step 17). Every villager must eat at least once in every 6 consecutive steps.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[no_initial_warriors] _
Only 0 wheat will be left after step 18 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Sharon). Keep enough wheat in reserve for the meals that are due.

Villager Sharon has not eaten for 6 steps, so they are starving (step 20). Every villager must eat at least once in every 6 consecutive steps.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15] _
Only 3 wheat will be left after step 11 (after the meals, spawning and farming in this step), but 4 villagers will have to eat in the next step (Karen, James, Charles, Mary). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 12 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Mary, Michael). Keep enough wheat in reserve for the meals that are due.
(violated 2 times in total, at steps 11, 12)

Villager Mary has not eaten for 6 steps, so they are starving (step 13). Every villager must eat at least once in every 6 consecutive steps.
Villager Michael has not eaten for 6 steps, so they are starving (step 14). Every villager must eat at least once in every 6 consecutive steps.
Villager Mary has not eaten for 7 steps, so they are starving (step 14). Every villager must eat at least once in every 6 consecutive steps.
(violated 3 times in total, at steps 13, 14)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15,seed=1] _
Only 3 wheat will be left after step 11 (after the meals, spawning and farming in this step), but 4 villagers will have to eat in the next step (Karen, James, Charles, Mary). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 12 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Mary, Michael). Keep enough wheat in reserve for the meals that are due.
(violated 2 times in total, at steps 11, 12)

Villager Mary has not eaten for 6 steps, so they are starving (step 13). Every villager must eat at least once in every 6 consecutive steps.
Villager Michael has not eaten for 6 steps, so they are starving (step 14). Every villager must eat at least once in every 6 consecutive steps.
Villager Mary has not eaten for 7 steps, so they are starving (step 14). Every villager must eat at least once in every 6 consecutive steps.
(violated 3 times in total, at steps 13, 14)
================================ Test Results =================================
TestAdaptSystem::test_no_repeated_assignments:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_no_invalid_groups:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_no_invalid_assignments:
 - failed for: seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
 - passed for: seed=1, seed=2
TestAdaptSystem::test_all_assigned:
 - failed for: seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
 - passed for: seed=1, seed=2
TestAdaptRequiredConstraints::test_no_required_constraints_violated:
 - failed for: seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
 - passed for: seed=1, seed=2
TestAdaptRequiredConstraints::test_no_required_constraints_violated_at_the_end:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
12 failed, 27 passed, 12 skipped in 1.33s

Update your code to fix the failing tests.

We also evaluated your code in a simulation of the game. You achieved a win rate of 100%. The average number of turns (steps) to win was 17.3 (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
