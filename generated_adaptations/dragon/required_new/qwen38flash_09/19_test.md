Here is a report from running unit tests on your implementation:

...........................FFFFFFFFFFFFssssssssssss                      [100%]
================================== FAILURES ===================================
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=1] __
Villager Kimberly has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Jeff has not eaten for 4 steps and is still in the Cave (step 13). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Donna has not eaten for 4 steps and is still in the Cave (step 16). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 3 times in total, at steps 5, 13, 16)

Villager Kimberly has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Donna has not eaten for 6 steps, so they are starving (step 18). Every villager must eat at least once in every 6 consecutive steps.
(violated 2 times in total, at steps 7, 18)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=2] __
Villager Kimberly has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Helen has not eaten for 4 steps and is still in the Cave (step 7). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Joseph has not eaten for 4 steps and is still in the Cave (step 11). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 5 times in total, at steps 5, 7, 11, 18)

Villager Kimberly has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Helen has not eaten for 6 steps, so they are starving (step 9). Every villager must eat at least once in every 6 consecutive steps.
Villager Joseph has not eaten for 6 steps, so they are starving (step 13). Every villager must eat at least once in every 6 consecutive steps.
(violated 5 times in total, at steps 7, 9, 13, 20)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=3] __
Villager Kimberly has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Jeff has not eaten for 4 steps and is still in the Cave (step 12). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Karen has not eaten for 4 steps and is still in the Cave (step 18). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 4 times in total, at steps 5, 12, 18, 22)

Villager Jeff has not eaten for 6 steps, so they are starving (step 14). Every villager must eat at least once in every 6 consecutive steps.
Villager Karen has not eaten for 6 steps, so they are starving (step 20). Every villager must eat at least once in every 6 consecutive steps.
Villager Maria has not eaten for 6 steps, so they are starving (step 24). Every villager must eat at least once in every 6 consecutive steps.
(violated 3 times in total, at steps 14, 20, 24)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[no_initial_warriors] _
Villager Helen has not eaten for 4 steps and is still in the Cave (step 7). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Joseph has not eaten for 4 steps and is still in the Cave (step 11). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Donna has not eaten for 4 steps and is still in the Cave (step 18). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 3 times in total, at steps 7, 11, 18)

Villager Helen has not eaten for 6 steps, so they are starving (step 9). Every villager must eat at least once in every 6 consecutive steps.
Villager Joseph has not eaten for 6 steps, so they are starving (step 13). Every villager must eat at least once in every 6 consecutive steps.
(violated 2 times in total, at steps 9, 13)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15] _
Villager Kimberly has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Helen has not eaten for 4 steps and is still in the Cave (step 6). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Joseph has not eaten for 4 steps and is still in the Cave (step 11). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 4 times in total, at steps 5, 6, 11, 17)

Villager Kimberly has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Helen has not eaten for 6 steps, so they are starving (step 8). Every villager must eat at least once in every 6 consecutive steps.
(violated 2 times in total, at steps 7, 8)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15,seed=1] _
Villager Kimberly has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Helen has not eaten for 4 steps and is still in the Cave (step 6). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Jeff has not eaten for 4 steps and is still in the Cave (step 12). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 4 times in total, at steps 5, 6, 12, 26)

Villager Kimberly has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Jeff has not eaten for 6 steps, so they are starving (step 14). Every villager must eat at least once in every 6 consecutive steps.
(violated 2 times in total, at steps 7, 14)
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
TestAdaptRequiredConstraints::test_no_required_constraints_violated:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptRequiredConstraints::test_no_required_constraints_violated_at_the_end:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
12 failed, 27 passed, 12 skipped in 1.67s

Update your code to fix the failing tests.

We also evaluated your code in a simulation of the game. You achieved a win rate of 0%. The average number of turns (steps) to win was N/A (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
