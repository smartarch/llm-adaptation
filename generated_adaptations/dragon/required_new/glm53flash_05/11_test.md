Here is a report from running unit tests on your implementation:

...........................FFFFFF..F..Fssssssssssss                      [100%]
================================== FAILURES ===================================
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=1] __
Villager Robert has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Jason has not eaten for 4 steps and is still in the Cave (step 7). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Robert has not eaten for 4 steps and is still in the Cave (step 12). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 11 times in total, at steps 5, 7, 12, 14, 19, 21, 23, 24)

Villager Robert has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Robert has not eaten for 6 steps, so they are starving (step 14). Every villager must eat at least once in every 6 consecutive steps.
Villager Daniel has not eaten for 6 steps, so they are starving (step 14). Every villager must eat at least once in every 6 consecutive steps.
(violated 9 times in total, at steps 7, 14, 16, 18, 21, 23, 25)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=2] __
Villager Robert has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Jason has not eaten for 4 steps and is still in the Cave (step 7). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Sharon has not eaten for 4 steps and is still in the Cave (step 9). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 14 times in total, at steps 5, 7, 9, 12, 14, 16, 19, 21)

Villager Robert has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Jason has not eaten for 6 steps, so they are starving (step 9). Every villager must eat at least once in every 6 consecutive steps.
Villager Sharon has not eaten for 6 steps, so they are starving (step 11). Every villager must eat at least once in every 6 consecutive steps.
(violated 11 times in total, at steps 7, 9, 11, 14, 16, 18, 21)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=3] __
Villager Robert has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Daniel has not eaten for 4 steps and is still in the Cave (step 12). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Daniel has not eaten for 4 steps and is still in the Cave (step 19). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 10 times in total, at steps 5, 12, 19, 21, 23, 24, 26, 30)

Villager Daniel has not eaten for 6 steps, so they are starving (step 14). Every villager must eat at least once in every 6 consecutive steps.
Villager Edward has not eaten for 6 steps, so they are starving (step 18). Every villager must eat at least once in every 6 consecutive steps.
Villager Daniel has not eaten for 6 steps, so they are starving (step 21). Every villager must eat at least once in every 6 consecutive steps.
(violated 10 times in total, at steps 14, 18, 21, 23, 25, 26, 28, 30)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[no_initial_warriors] _
Villager Jason has not eaten for 4 steps and is still in the Cave (step 7). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Sharon has not eaten for 4 steps and is still in the Cave (step 9). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Daniel has not eaten for 4 steps and is still in the Cave (step 12). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 11 times in total, at steps 7, 9, 12, 14, 16, 19, 21, 23)

Villager Jason has not eaten for 6 steps, so they are starving (step 9). Every villager must eat at least once in every 6 consecutive steps.
Villager Sharon has not eaten for 6 steps, so they are starving (step 11). Every villager must eat at least once in every 6 consecutive steps.
Villager Daniel has not eaten for 6 steps, so they are starving (step 14). Every villager must eat at least once in every 6 consecutive steps.
(violated 8 times in total, at steps 9, 11, 14, 16, 18, 21, 23, 25)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15] _
Villager Robert has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Jason has not eaten for 4 steps and is still in the Cave (step 6). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Sharon has not eaten for 4 steps and is still in the Cave (step 8). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 11 times in total, at steps 5, 6, 8, 12, 13, 15, 17, 18, 22)

Villager Robert has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Jason has not eaten for 6 steps, so they are starving (step 8). Every villager must eat at least once in every 6 consecutive steps.
Villager Sharon has not eaten for 6 steps, so they are starving (step 10). Every villager must eat at least once in every 6 consecutive steps.
(violated 8 times in total, at steps 7, 8, 10, 12, 15, 17, 19, 20)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15,seed=1] _
Villager Robert has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Jason has not eaten for 4 steps and is still in the Cave (step 6). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Robert has not eaten for 4 steps and is still in the Cave (step 12). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 15 times in total, at steps 5, 6, 12, 13, 18, 19, 20, 26, 27, 28, ...)

Villager Robert has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Jason has not eaten for 6 steps, so they are starving (step 8). Every villager must eat at least once in every 6 consecutive steps.
Villager Daniel has not eaten for 6 steps, so they are starving (step 12). Every villager must eat at least once in every 6 consecutive steps.
(violated 13 times in total, at steps 7, 8, 12, 14, 15, 20, 22, 27, 28, 29, ...)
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
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_all_assigned:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptRequiredConstraints::test_no_required_constraints_violated_at_the_end:
 - failed for: seed=3, initial_wheat=15,seed=1
 - passed for: seed=1, seed=2, no_initial_warriors, initial_wheat=15
TestAdaptRequiredConstraints::test_no_required_constraints_violated:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
8 failed, 31 passed, 12 skipped in 2.20s

Update your code to fix the failing tests.

We also evaluated your code in a simulation of the game. You achieved a win rate of 67%. The average number of turns (steps) to win was 23.0 (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
