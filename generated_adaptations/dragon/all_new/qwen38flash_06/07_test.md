Here is a report from running unit tests on your implementation:

...................................FFFFFFFFFF..FFF.                      [100%]
================================== FAILURES ===================================
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[seed=3] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[no_initial_warriors] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[initial_wheat=15] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[initial_wheat=15,seed=1] _
To win the game, the Dragon must be killed.
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[seed=1] __
Farmer Karen should stay in the Village.
Farmer Jeff should stay in the Village.
Farmer Steven should stay in the Village.
(violated 23 times in total, at steps 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, ...)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[seed=2] __
Farmer Jeff should stay in the Village.
Farmer Steven should stay in the Village.
Farmer Christopher should stay in the Village.
(violated 14 times in total, at steps 11, 12, 13, 14, 15, 17, 18, 19, 20)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[seed=3] __
Farmer Ronald should stay in the Village.
Farmer Anthony should stay in the Village.
Farmer Steven should stay in the Village.
(violated 15 times in total, at steps 20, 21, 22, 23, 24, 25)

Warrior Kenneth moved to the Cave at step 21, but they did not attack the Dragon at least 2 times in the next 4 steps. After moving to the Cave, a warrior should attack the Dragon at least 2 times before returning to the Village.
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[no_initial_warriors] _
Farmer Steven should stay in the Village.
Farmer Christopher should stay in the Village.
(violated 5 times in total, at steps 12, 13, 14, 15)

Warrior Sharon moved to the Cave at step 21, but they did not attack the Dragon at least 2 times in the next 4 steps. After moving to the Cave, a warrior should attack the Dragon at least 2 times before returning to the Village.
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[initial_wheat=15] _
At step 1, there was 15 wheat, which is enough to spawn a new villager and still keep a reserve of one meal for every villager. When there are fewer than 5 villagers, enough wheat and free farmers, two Farmers should spawn a new villager instead of farming.

Farmer Steven should stay in the Village.
Farmer Christopher should stay in the Village.
Farmer Karen should stay in the Village.
(violated 17 times in total, at steps 7, 8, 9, 10, 22, 23, 24, 25, 26, 29, ...)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[initial_wheat=15,seed=1] _
At step 1, there was 15 wheat, which is enough to spawn a new villager and still keep a reserve of one meal for every villager. When there are fewer than 5 villagers, enough wheat and free farmers, two Farmers should spawn a new villager instead of farming.

Farmer Steven should stay in the Village.
Farmer Christopher should stay in the Village.
Farmer Daniel should stay in the Village.
(violated 17 times in total, at steps 7, 8, 9, 10, 22, 23, 24, 25, 26, 27, ...)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated_at_the_end[seed=3] _
Warrior Kenneth should go to the Cave to attack the Dragon.
(violated 6 times in total, at steps 30)

Warrior Daniel moved to the Cave at step 29, but they did not attack the Dragon at least 2 times in the next 4 steps. After moving to the Cave, a warrior should attack the Dragon at least 2 times before returning to the Village.
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated_at_the_end[no_initial_warriors] _
Warrior Jeff should go to the Cave to attack the Dragon.
Warrior Sharon should go to the Cave to attack the Dragon.
(violated 20 times in total, at steps 30)

At least one new farmer should be spawned to increase the chance of killing the Dragon.
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated_at_the_end[initial_wheat=15] _
Warrior Sharon should go to the Cave to attack the Dragon.
(violated 17 times in total, at steps 30)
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
 - failed for: seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
 - passed for: seed=1, seed=2
TestAdaptOptionalConstraints::test_no_optional_constraints_violated_at_the_end:
 - failed for: seed=3, no_initial_warriors, initial_wheat=15
 - passed for: seed=1, seed=2, initial_wheat=15,seed=1
TestAdaptOptionalConstraints::test_no_optional_constraints_violated:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
13 failed, 38 passed in 6.45s

Update your code to fix the failing tests. Only the system and required tests need to be fixed, the optional tests are just hints for improving your solution.

We also evaluated your code in a simulation of the game. You achieved a win rate of 67%. The average number of turns (steps) to win was 23.5 (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
