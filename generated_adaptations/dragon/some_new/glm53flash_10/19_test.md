Here is a report from running unit tests on your implementation:

...........................FFFFFF..................                      [100%]
================================== FAILURES ===================================
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=1] __
Villager Michael has not eaten for 4 steps and is still in the Cave (step 24). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=2] __
Villager Richard has not eaten for 4 steps and is still in the Cave (step 22). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Ronald has not eaten for 4 steps and is still in the Cave (step 22). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 2 times in total, at steps 22)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=3] __
Villager David has not eaten for 4 steps and is still in the Cave (step 22). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[no_initial_warriors] _
Villager Susan has not eaten for 4 steps and is still in the Cave (step 24). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager David has not eaten for 4 steps and is still in the Cave (step 24). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager David has not eaten for 5 steps and is still in the Cave (step 25). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 3 times in total, at steps 24, 25)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15] _
Villager Ronald has not eaten for 4 steps and is still in the Cave (step 21). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Ronald has not eaten for 5 steps and is still in the Cave (step 22). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 2 times in total, at steps 21, 22)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15,seed=1] _
Villager Michael has not eaten for 4 steps and is still in the Cave (step 23). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Michael has not eaten for 5 steps and is still in the Cave (step 24). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Michael has not eaten for 6 steps and is still in the Cave (step 25). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 3 times in total, at steps 23, 24, 25)

Villager Michael has not eaten for 6 steps, so they are starving (step 25). Every villager must eat at least once in every 6 consecutive steps.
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
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptOptionalConstraints::test_no_optional_constraints_violated:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptOptionalConstraints::test_no_optional_constraints_violated_at_the_end:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptRequiredConstraints::test_no_required_constraints_violated:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
6 failed, 45 passed in 3.14s

Update your code to fix the failing tests.

We also evaluated your code in a simulation of the game. You achieved a win rate of 100%. The average number of turns (steps) to win was 22.7 (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
