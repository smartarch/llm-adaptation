Here is a report from running unit tests on your implementation:

...............FFFFFFFFFFFFFFFFFFFFFFFFssssssssssss                      [100%]
================================== FAILURES ===================================
_____________ TestAdaptSystem.test_no_invalid_assignments[seed=1] _____________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Steven" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Michael" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Thomas" to "eat".
_____________ TestAdaptSystem.test_no_invalid_assignments[seed=2] _____________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Steven" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Michael" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Thomas" to "eat".
_____________ TestAdaptSystem.test_no_invalid_assignments[seed=3] _____________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Steven" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Michael" to "eat".
______ TestAdaptSystem.test_no_invalid_assignments[no_initial_warriors] _______
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Steven" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Michael" to "eat".
________ TestAdaptSystem.test_no_invalid_assignments[initial_wheat=15] ________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Steven" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Michael" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Laura" to "eat".
____ TestAdaptSystem.test_no_invalid_assignments[initial_wheat=15,seed=1] _____
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Laura" to "eat".
__________________ TestAdaptSystem.test_all_assigned[seed=1] __________________
The following components have not been assigned to a group:
- in 'assign_in_village': Steven (Farmer), Michael (Farmer), Thomas (Warrior)
Each component must be assigned exactly once.
__________________ TestAdaptSystem.test_all_assigned[seed=2] __________________
The following components have not been assigned to a group:
- in 'assign_in_village': Steven (Farmer), Michael (Farmer), Thomas (Warrior)
Each component must be assigned exactly once.
__________________ TestAdaptSystem.test_all_assigned[seed=3] __________________
The following components have not been assigned to a group:
- in 'assign_in_village': Steven (Farmer), Michael (Farmer)
Each component must be assigned exactly once.
___________ TestAdaptSystem.test_all_assigned[no_initial_warriors] ____________
The following components have not been assigned to a group:
- in 'assign_in_village': Steven (Farmer), Michael (Farmer)
Each component must be assigned exactly once.
_____________ TestAdaptSystem.test_all_assigned[initial_wheat=15] _____________
The following components have not been assigned to a group:
- in 'assign_in_village': Steven (Farmer), Michael (Farmer), Laura (Warrior)
Each component must be assigned exactly once.
_________ TestAdaptSystem.test_all_assigned[initial_wheat=15,seed=1] __________
The following components have not been assigned to a group:
- in 'assign_in_village': Laura (Warrior)
Each component must be assigned exactly once.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=1] __
Only 0 wheat will be left after step 5 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Steven, Michael, Thomas). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 6 (after the meals, spawning and farming in this step), but 4 villagers will have to eat in the next step (Steven, Michael, Thomas, Laura). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 7 (after the meals, spawning and farming in this step), but 4 villagers will have to eat in the next step (Steven, Michael, Thomas, Laura). Keep enough wheat in reserve for the meals that are due.
(violated 6 times in total, at steps 5, 6, 7, 8, 9, 10)

Villager Steven has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Michael has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Thomas has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
(violated 9 times in total, at steps 7, 8, 9, 10)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=2] __
Only 0 wheat will be left after step 5 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Steven, Michael, Thomas). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 6 (after the meals, spawning and farming in this step), but 4 villagers will have to eat in the next step (Steven, Michael, Thomas, Laura). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 7 (after the meals, spawning and farming in this step), but 4 villagers will have to eat in the next step (Steven, Michael, Thomas, Laura). Keep enough wheat in reserve for the meals that are due.
(violated 6 times in total, at steps 5, 6, 7, 8, 9, 10)

Villager Steven has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Michael has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Thomas has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
(violated 9 times in total, at steps 7, 8, 9, 10)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=3] __
Only 0 wheat will be left after step 5 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Steven, Michael). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 6 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Steven, Michael). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 7 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Steven, Michael). Keep enough wheat in reserve for the meals that are due.
(violated 4 times in total, at steps 5, 6, 7, 8)

Villager Steven has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Michael has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Steven has not eaten for 7 steps, so they are starving (step 8). Every villager must eat at least once in every 6 consecutive steps.
(violated 4 times in total, at steps 7, 8)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[no_initial_warriors] _
Only 0 wheat will be left after step 5 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Steven, Michael). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 6 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Steven, Michael, Laura). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 7 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Steven, Michael, Laura). Keep enough wheat in reserve for the meals that are due.
(violated 4 times in total, at steps 5, 6, 7, 8)

Villager Steven has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Michael has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Steven has not eaten for 7 steps, so they are starving (step 8). Every villager must eat at least once in every 6 consecutive steps.
(violated 5 times in total, at steps 7, 8)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15] _
Only 0 wheat will be left after step 6 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Laura). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 7 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Laura). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 8 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Laura). Keep enough wheat in reserve for the meals that are due.
(violated 9 times in total, at steps 6, 7, 8, 9, 11, 12, 13, 14, 15)

Villager Laura has not eaten for 6 steps, so they are starving (step 8). Every villager must eat at least once in every 6 consecutive steps.
Villager Laura has not eaten for 7 steps, so they are starving (step 9). Every villager must eat at least once in every 6 consecutive steps.
Villager Steven has not eaten for 6 steps, so they are starving (step 13). Every villager must eat at least once in every 6 consecutive steps.
(violated 7 times in total, at steps 8, 9, 13, 14, 15)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15,seed=1] _
Only 0 wheat will be left after step 6 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Laura). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 7 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Laura). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 8 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Laura). Keep enough wheat in reserve for the meals that are due.
(violated 9 times in total, at steps 6, 7, 8, 9, 10, 11, 12, 13, 14)

Villager Laura has not eaten for 6 steps, so they are starving (step 8). Every villager must eat at least once in every 6 consecutive steps.
Villager Laura has not eaten for 7 steps, so they are starving (step 9). Every villager must eat at least once in every 6 consecutive steps.
Villager Laura has not eaten for 8 steps, so they are starving (step 10). Every villager must eat at least once in every 6 consecutive steps.
(violated 5 times in total, at steps 8, 9, 10, 13, 14)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[seed=1] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[seed=2] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[seed=3] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[no_initial_warriors] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[initial_wheat=15] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[initial_wheat=15,seed=1] _
To win the game, the Dragon must be killed.
================================ Test Results =================================
TestAdaptSystem::test_no_repeated_assignments:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_no_invalid_groups:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_no_invalid_assignments:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_all_assigned:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptRequiredConstraints::test_no_required_constraints_violated:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptRequiredConstraints::test_no_required_constraints_violated_at_the_end:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
24 failed, 15 passed, 12 skipped in 1.10s

Update your code to fix the failing tests.

We also evaluated your code in a simulation of the game. You achieved a win rate of 0%. The average number of turns (steps) to win was N/A (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
