Here is a report from running unit tests on your implementation:

...........................F.FF.F..................                      [100%]
================================== FAILURES ===================================
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=1] __
Villager Dorothy has not eaten for 4 steps and is still in the Cave (step 25). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Mary has not eaten for 4 steps and is still in the Cave (step 25). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Joseph has not eaten for 4 steps and is still in the Cave (step 25). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 3 times in total, at steps 25)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=3] __
Villager Carol has not eaten for 4 steps and is still in the Cave (step 27). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Maria has not eaten for 4 steps and is still in the Cave (step 27). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 2 times in total, at steps 27)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[no_initial_warriors] _
Villager Dorothy has not eaten for 4 steps and is still in the Cave (step 25). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Mary has not eaten for 4 steps and is still in the Cave (step 25). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 2 times in total, at steps 25)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15,seed=1] _
Villager Mary has not eaten for 4 steps and is still in the Cave (step 24). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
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
 - failed for: seed=1, seed=3, no_initial_warriors, initial_wheat=15,seed=1
 - passed for: seed=2, initial_wheat=15
TestAdaptRequiredConstraints::test_no_required_constraints_violated_at_the_end:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptOptionalConstraints::test_no_optional_constraints_violated:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptOptionalConstraints::test_no_optional_constraints_violated_at_the_end:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
4 failed, 47 passed in 3.22s

Update your code to fix the failing tests.

We also evaluated your code in a simulation of the game. You achieved a win rate of 100%. The average number of turns (steps) to win was 23.3 (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
