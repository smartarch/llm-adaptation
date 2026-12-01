Here is a report from running unit tests on your implementation:

.................................F.FFFFFFFFFF..F...                      [100%]
================================== FAILURES ===================================
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[seed=1] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[seed=3] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[no_initial_warriors] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[initial_wheat=15] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[initial_wheat=15,seed=1] _
To win the game, the Dragon must be killed.
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[seed=1] __
Farmer Richard should stay in the Village.
Farmer Kenneth should stay in the Village.
Farmer Ruth should stay in the Village.
(violated 24 times in total, at steps 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, ...)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[seed=2] __
Farmer Kenneth should stay in the Village.
Farmer Donald should stay in the Village.
Farmer Ruth should stay in the Village.
(violated 19 times in total, at steps 15, 16, 17, 18, 19, 20, 21, 22, 23, 24)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[seed=3] __
Farmer Richard should stay in the Village.
Farmer Kenneth should stay in the Village.
(violated 10 times in total, at steps 15, 16, 19, 20, 21)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[no_initial_warriors] _
Farmer Ruth should stay in the Village.
Farmer Richard should stay in the Village.
Farmer Kenneth should stay in the Village.
(violated 12 times in total, at steps 13, 14, 15, 18, 19, 20, 23, 24)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[initial_wheat=15] _
Farmer Richard should stay in the Village.
Farmer Kenneth should stay in the Village.
Farmer Ruth should stay in the Village.
(violated 31 times in total, at steps 14, 15, 16, 17, 19, 20, 21, 22, 23, 24, ...)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[initial_wheat=15,seed=1] _
Farmer Richard should stay in the Village.
Farmer Kenneth should stay in the Village.
Farmer Ruth should stay in the Village.
(violated 17 times in total, at steps 14, 15, 16, 17, 18, 19, 20, 23)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated_at_the_end[seed=3] _
At least one new farmer should be spawned to increase the chance of killing the Dragon.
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
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptRequiredConstraints::test_no_required_constraints_violated_at_the_end:
 - failed for: seed=1, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
 - passed for: seed=2
TestAdaptOptionalConstraints::test_no_optional_constraints_violated_at_the_end:
 - failed for: seed=3
 - passed for: seed=1, seed=2, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptOptionalConstraints::test_no_optional_constraints_violated:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
12 failed, 39 passed in 6.45s

Update your code to fix the failing tests. Only the system and required tests need to be fixed, the optional tests are just hints for improving your solution.

We also evaluated your code in a simulation of the game. You achieved a win rate of 33%. The average number of turns (steps) to win was 24.0 (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
