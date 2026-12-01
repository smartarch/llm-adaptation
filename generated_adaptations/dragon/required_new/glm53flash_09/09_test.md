Here is a report from running unit tests on your implementation:

...................FF....FFF..FFF..F..Fssssssssssss                      [100%]
================================== FAILURES ===================================
________ TestAdaptSystem.test_no_invalid_assignments[initial_wheat=15] ________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Deborah" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Donald" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Brian" to "eat".
____ TestAdaptSystem.test_no_invalid_assignments[initial_wheat=15,seed=1] _____
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Brian" to "eat".
_____________ TestAdaptSystem.test_all_assigned[initial_wheat=15] _____________
The following components have not been assigned to a group:
- in 'assign_in_village': Deborah (Warrior), Donald (Warrior), Brian (Warrior)
Each component must be assigned exactly once.
_________ TestAdaptSystem.test_all_assigned[initial_wheat=15,seed=1] __________
The following components have not been assigned to a group:
- in 'assign_in_village': Brian (Warrior)
Each component must be assigned exactly once.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=1] __
Villager Brian has not eaten for 4 steps and is still in the Cave (step 25). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[no_initial_warriors] _
Villager Deborah has not eaten for 4 steps and is still in the Cave (step 25). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Donald has not eaten for 4 steps and is still in the Cave (step 25). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 2 times in total, at steps 25)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15] _
Only 0 wheat will be left after step 18 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Deborah, Donald, Brian). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 19 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Deborah, Donald, Brian). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 20 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Deborah, Donald, Brian). Keep enough wheat in reserve for the meals that are due.
(violated 4 times in total, at steps 18, 19, 20, 21)

Villager Deborah has not eaten for 6 steps, so they are starving (step 20). Every villager must eat at least once in every 6 consecutive steps.
Villager Donald has not eaten for 6 steps, so they are starving (step 20). Every villager must eat at least once in every 6 consecutive steps.
Villager Brian has not eaten for 6 steps, so they are starving (step 20). Every villager must eat at least once in every 6 consecutive steps.
(violated 6 times in total, at steps 20, 21)

Villager Lisa has not eaten for 4 steps and is still in the Cave (step 22). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Jennifer has not eaten for 4 steps and is still in the Cave (step 22). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 2 times in total, at steps 22)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15,seed=1] _
Only 1 wheat will be left after step 18 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Donald, Brian). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 19 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Brian). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 20 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Brian). Keep enough wheat in reserve for the meals that are due.
(violated 10 times in total, at steps 18, 19, 20, 21, 22, 23, 24, 25, 26, 27)

Villager Brian has not eaten for 6 steps, so they are starving (step 20). Every villager must eat at least once in every 6 consecutive steps.
Villager Brian has not eaten for 7 steps, so they are starving (step 21). Every villager must eat at least once in every 6 consecutive steps.
Villager Brian has not eaten for 8 steps, so they are starving (step 22). Every villager must eat at least once in every 6 consecutive steps.
(violated 7 times in total, at steps 20, 21, 22, 24, 25, 26, 27)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[seed=3] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[initial_wheat=15,seed=1] _
To win the game, the Dragon must be killed.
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
 - failed for: seed=1, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
 - passed for: seed=2, seed=3
TestAdaptRequiredConstraints::test_no_required_constraints_violated_at_the_end:
 - failed for: seed=3, initial_wheat=15,seed=1
 - passed for: seed=1, seed=2, no_initial_warriors, initial_wheat=15
10 failed, 29 passed, 12 skipped in 1.75s

Update your code to fix the failing tests.

We also evaluated your code in a simulation of the game. You achieved a win rate of 67%. The average number of turns (steps) to win was 23.0 (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
