Here is a report from running unit tests on your implementation:

...................................FF..FFFFFF..F...                      [100%]
================================== FAILURES ===================================
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[seed=3] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[no_initial_warriors] _
To win the game, the Dragon must be killed.
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[seed=1] __
Farmer Patricia should stay in the Village.
Farmer Kenneth should stay in the Village.
Farmer Christopher should stay in the Village.
(violated 15 times in total, at steps 17, 18, 19, 20, 22, 23, 24, 25, 27)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[seed=2] __
Farmer Laura should stay in the Village.
Farmer Patricia should stay in the Village.
Farmer Kenneth should stay in the Village.
(violated 15 times in total, at steps 16, 17, 18, 19, 20, 23)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[seed=3] __
Farmer Kenneth should stay in the Village.
Farmer Christopher should stay in the Village.
(violated 18 times in total, at steps 18, 19, 20, 23, 24, 25, 28, 29, 30)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[no_initial_warriors] _
Farmer Patricia should stay in the Village.
Farmer Kenneth should stay in the Village.
Farmer Christopher should stay in the Village.
(violated 27 times in total, at steps 17, 18, 19, 20, 22, 23, 24, 25, 27, 28, ...)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[initial_wheat=15] _
Farmer Laura should stay in the Village.
Farmer Patricia should stay in the Village.
Farmer Kenneth should stay in the Village.
(violated 12 times in total, at steps 16, 17, 18, 19, 20, 22, 23)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[initial_wheat=15,seed=1] _
Farmer Laura should stay in the Village.
Farmer Patricia should stay in the Village.
Farmer Kenneth should stay in the Village.
(violated 25 times in total, at steps 16, 17, 18, 19, 20, 22, 23, 24, 25, 27, ...)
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
 - failed for: seed=3, no_initial_warriors
 - passed for: seed=1, seed=2, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptOptionalConstraints::test_no_optional_constraints_violated_at_the_end:
 - failed for: seed=3
 - passed for: seed=1, seed=2, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptOptionalConstraints::test_no_optional_constraints_violated:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
9 failed, 42 passed in 5.50s

Update your code to fix the failing tests. Only the system and required tests need to be fixed, the optional tests are just hints for improving your solution.

We also evaluated your code in a simulation of the game. You achieved a win rate of 67%. The average number of turns (steps) to win was 25.0 (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
