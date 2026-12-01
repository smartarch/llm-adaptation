Here is a report from running unit tests on your implementation:

.................FFF...FFF.F.FFFFF.FF.Fssssssssssss                      [100%]
================================== FAILURES ===================================
_____________ TestAdaptSystem.test_no_invalid_assignments[seed=3] _____________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Steven" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Jeff" to "eat".
______ TestAdaptSystem.test_no_invalid_assignments[no_initial_warriors] _______
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Maria" to "eat".
________ TestAdaptSystem.test_no_invalid_assignments[initial_wheat=15] ________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Jeff" to "eat".
__________________ TestAdaptSystem.test_all_assigned[seed=3] __________________
The following components have not been assigned to a group:
- in 'assign_in_village': Steven (Farmer), Jeff (Farmer)
Each component must be assigned exactly once.
___________ TestAdaptSystem.test_all_assigned[no_initial_warriors] ____________
The following components have not been assigned to a group:
- in 'assign_in_village': Maria (Warrior)
Each component must be assigned exactly once.
_____________ TestAdaptSystem.test_all_assigned[initial_wheat=15] _____________
The following components have not been assigned to a group:
- in 'assign_in_village': Jeff (Farmer)
Each component must be assigned exactly once.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=1] __
Villager Lisa has not eaten for 4 steps and is still in the Cave (step 7). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Karen has not eaten for 4 steps and is still in the Cave (step 11). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Karen has not eaten for 4 steps and is still in the Cave (step 18). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 4 times in total, at steps 7, 11, 18, 24)

Villager Karen has not eaten for 6 steps, so they are starving (step 13). Every villager must eat at least once in every 6 consecutive steps.
Villager Charles has not eaten for 6 steps, so they are starving (step 26). Every villager must eat at least once in every 6 consecutive steps.
(violated 2 times in total, at steps 13, 26)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=3] __
Villager Karen has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.

Only 0 wheat will be left after step 11 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Steven, Jeff). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 12 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Steven, Jeff). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 13 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Steven, Jeff). Keep enough wheat in reserve for the meals that are due.
(violated 5 times in total, at steps 11, 12, 13, 14, 15)

Villager Steven has not eaten for 6 steps, so they are starving (step 13). Every villager must eat at least once in every 6 consecutive steps.
Villager Jeff has not eaten for 6 steps, so they are starving (step 13). Every villager must eat at least once in every 6 consecutive steps.
Villager Steven has not eaten for 7 steps, so they are starving (step 14). Every villager must eat at least once in every 6 consecutive steps.
(violated 6 times in total, at steps 13, 14, 15)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[no_initial_warriors] _
Only 0 wheat will be left after step 21 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Maria). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 28 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (William). Keep enough wheat in reserve for the meals that are due.
(violated 2 times in total, at steps 21, 28)

Villager Maria has not eaten for 6 steps, so they are starving (step 23). Every villager must eat at least once in every 6 consecutive steps.
Villager William has not eaten for 6 steps, so they are starving (step 30). Every villager must eat at least once in every 6 consecutive steps.
(violated 2 times in total, at steps 23, 30)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15] _
Villager Lisa has not eaten for 4 steps and is still in the Cave (step 6). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.

Villager Lisa has not eaten for 6 steps, so they are starving (step 8). Every villager must eat at least once in every 6 consecutive steps.
Villager George has not eaten for 6 steps, so they are starving (step 27). Every villager must eat at least once in every 6 consecutive steps.
Villager Jeff has not eaten for 6 steps, so they are starving (step 28). Every villager must eat at least once in every 6 consecutive steps.
(violated 4 times in total, at steps 8, 27, 28)

Only 0 wheat will be left after step 25 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (George). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 26 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Jeff, George). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 27 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Jeff, George). Keep enough wheat in reserve for the meals that are due.
(violated 4 times in total, at steps 25, 26, 27, 28)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15,seed=1] _
Villager Lisa has not eaten for 4 steps and is still in the Cave (step 6). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Lisa has not eaten for 5 steps and is still in the Cave (step 7). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Maria has not eaten for 4 steps and is still in the Cave (step 13). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 6 times in total, at steps 6, 7, 13, 14, 21, 27)

Villager Lisa has not eaten for 6 steps, so they are starving (step 8). Every villager must eat at least once in every 6 consecutive steps.
Villager Lisa has not eaten for 7 steps, so they are starving (step 9). Every villager must eat at least once in every 6 consecutive steps.
Villager Maria has not eaten for 6 steps, so they are starving (step 15). Every villager must eat at least once in every 6 consecutive steps.
(violated 5 times in total, at steps 8, 9, 15, 16, 29)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[seed=1] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[seed=3] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[no_initial_warriors] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[initial_wheat=15,seed=1] _
To win the game, the Dragon must be killed.
================================ Test Results =================================
TestAdaptSystem::test_no_repeated_assignments:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_no_invalid_groups:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_no_invalid_assignments:
 - failed for: seed=3, no_initial_warriors, initial_wheat=15
 - passed for: seed=1, seed=2, initial_wheat=15,seed=1
TestAdaptSystem::test_all_assigned:
 - failed for: seed=3, no_initial_warriors, initial_wheat=15
 - passed for: seed=1, seed=2, initial_wheat=15,seed=1
TestAdaptRequiredConstraints::test_no_required_constraints_violated:
 - failed for: seed=1, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
 - passed for: seed=2
TestAdaptRequiredConstraints::test_no_required_constraints_violated_at_the_end:
 - failed for: seed=1, seed=3, no_initial_warriors, initial_wheat=15,seed=1
 - passed for: seed=2, initial_wheat=15
15 failed, 24 passed, 12 skipped in 1.33s

Update your code to fix the failing tests.

We also evaluated your code in a simulation of the game. You achieved a win rate of 33%. The average number of turns (steps) to win was 21.0 (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
