Here is a report from running unit tests on your implementation:

...........................FFFFFFFFFFFF............                      [100%]
================================== FAILURES ===================================
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=1] __
Villager Edward has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Thomas has not eaten for 4 steps and is still in the Cave (step 7). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Edward has not eaten for 4 steps and is still in the Cave (step 12). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 4 times in total, at steps 5, 7, 12, 26)

Villager Edward has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Edward has not eaten for 6 steps, so they are starving (step 14). Every villager must eat at least once in every 6 consecutive steps.
(violated 2 times in total, at steps 7, 14)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=2] __
Villager Edward has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Thomas has not eaten for 4 steps and is still in the Cave (step 7). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Deborah has not eaten for 4 steps and is still in the Cave (step 9). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 7 times in total, at steps 5, 7, 9, 12, 14, 16, 30)

Villager Edward has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Thomas has not eaten for 6 steps, so they are starving (step 9). Every villager must eat at least once in every 6 consecutive steps.
Villager Deborah has not eaten for 6 steps, so they are starving (step 11). Every villager must eat at least once in every 6 consecutive steps.
(violated 5 times in total, at steps 7, 9, 11, 16, 18)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=3] __
Villager Edward has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Kimberly has not eaten for 4 steps and is still in the Cave (step 16). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Steven has not eaten for 4 steps and is still in the Cave (step 22). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 3 times in total, at steps 5, 16, 22)

Villager Steven has not eaten for 6 steps, so they are starving (step 24). Every villager must eat at least once in every 6 consecutive steps.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[no_initial_warriors] _
Villager Thomas has not eaten for 4 steps and is still in the Cave (step 7). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Deborah has not eaten for 4 steps and is still in the Cave (step 9). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 2 times in total, at steps 7, 9)

Villager Thomas has not eaten for 6 steps, so they are starving (step 9). Every villager must eat at least once in every 6 consecutive steps.
Villager Deborah has not eaten for 6 steps, so they are starving (step 11). Every villager must eat at least once in every 6 consecutive steps.
(violated 2 times in total, at steps 9, 11)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15] _
Villager Edward has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Thomas has not eaten for 4 steps and is still in the Cave (step 6). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Deborah has not eaten for 4 steps and is still in the Cave (step 8). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 4 times in total, at steps 5, 6, 8, 12)

Villager Edward has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Thomas has not eaten for 6 steps, so they are starving (step 8). Every villager must eat at least once in every 6 consecutive steps.
Villager Deborah has not eaten for 6 steps, so they are starving (step 10). Every villager must eat at least once in every 6 consecutive steps.
(violated 4 times in total, at steps 7, 8, 10, 14)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15,seed=1] _
Villager Edward has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Thomas has not eaten for 4 steps and is still in the Cave (step 6). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Edward has not eaten for 4 steps and is still in the Cave (step 12). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 6 times in total, at steps 5, 6, 12, 19, 30)

Villager Edward has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Thomas has not eaten for 6 steps, so they are starving (step 8). Every villager must eat at least once in every 6 consecutive steps.
Villager Edward has not eaten for 6 steps, so they are starving (step 14). Every villager must eat at least once in every 6 consecutive steps.
(violated 5 times in total, at steps 7, 8, 14, 21)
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
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_all_assigned:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptOptionalConstraints::test_no_optional_constraints_violated:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptOptionalConstraints::test_no_optional_constraints_violated_at_the_end:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptRequiredConstraints::test_no_required_constraints_violated:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptRequiredConstraints::test_no_required_constraints_violated_at_the_end:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
12 failed, 39 passed in 4.39s

Update your code to fix the failing tests.

We also evaluated your code in a simulation of the game. You achieved a win rate of 0%. The average number of turns (steps) to win was N/A (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
