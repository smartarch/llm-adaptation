Here is a report from running unit tests on your implementation:

...............FFFFFFFFFFFFFFFFFFFFFF.FFFFFFF..FF..                      [100%]
================================== FAILURES ===================================
_____________ TestAdaptSystem.test_no_invalid_assignments[seed=1] _____________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Kimberly" to "eat".
_____________ TestAdaptSystem.test_no_invalid_assignments[seed=2] _____________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Susan" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Daniel" to "eat".
_____________ TestAdaptSystem.test_no_invalid_assignments[seed=3] _____________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Kimberly" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Barbara" to "eat".
______ TestAdaptSystem.test_no_invalid_assignments[no_initial_warriors] _______
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Kimberly" to "eat".
________ TestAdaptSystem.test_no_invalid_assignments[initial_wheat=15] ________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "James" to "eat".
____ TestAdaptSystem.test_no_invalid_assignments[initial_wheat=15,seed=1] _____
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Kimberly" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Michelle" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Paul" to "eat".
__________________ TestAdaptSystem.test_all_assigned[seed=1] __________________
The following components have not been assigned to a group:
- in 'assign_in_village': Kimberly (Farmer)
Each component must be assigned exactly once.
__________________ TestAdaptSystem.test_all_assigned[seed=2] __________________
The following components have not been assigned to a group:
- in 'assign_in_village': Susan (Warrior), Daniel (Warrior)
Each component must be assigned exactly once.
__________________ TestAdaptSystem.test_all_assigned[seed=3] __________________
The following components have not been assigned to a group:
- in 'assign_in_village': Kimberly (Farmer), Barbara (Warrior)
Each component must be assigned exactly once.
___________ TestAdaptSystem.test_all_assigned[no_initial_warriors] ____________
The following components have not been assigned to a group:
- in 'assign_in_village': Kimberly (Farmer)
Each component must be assigned exactly once.
_____________ TestAdaptSystem.test_all_assigned[initial_wheat=15] _____________
The following components have not been assigned to a group:
- in 'assign_in_village': James (Warrior)
Each component must be assigned exactly once.
_________ TestAdaptSystem.test_all_assigned[initial_wheat=15,seed=1] __________
The following components have not been assigned to a group:
- in 'assign_in_village': Kimberly (Farmer), Michelle (Warrior), Paul (Warrior)
Each component must be assigned exactly once.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=1] __
Only 0 wheat will be left after step 20 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Kimberly). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 21 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Kimberly, Maria, James). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 22 (after the meals, spawning and farming in this step), but 4 villagers will have to eat in the next step (Kimberly, Betty, Maria, James). Keep enough wheat in reserve for the meals that are due.
(violated 8 times in total, at steps 20, 21, 22, 23, 24, 25, 26, 27)

Villager Kimberly has not eaten for 6 steps, so they are starving (step 22). Every villager must eat at least once in every 6 consecutive steps.
Villager Kimberly has not eaten for 7 steps, so they are starving (step 23). Every villager must eat at least once in every 6 consecutive steps.
Villager Maria has not eaten for 6 steps, so they are starving (step 23). Every villager must eat at least once in every 6 consecutive steps.
(violated 13 times in total, at steps 22, 23, 24, 25, 26, 27)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=2] __
Only 0 wheat will be left after step 18 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Susan, Daniel). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 19 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Barbara, Susan, Daniel). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 20 (after the meals, spawning and farming in this step), but 5 villagers will have to eat in the next step (William, Kimberly, Barbara, Susan, Daniel). Keep enough wheat in reserve for the meals that are due.
(violated 10 times in total, at steps 18, 19, 20, 21, 22, 23, 24, 25, 26, 27)

Villager Susan has not eaten for 6 steps, so they are starving (step 20). Every villager must eat at least once in every 6 consecutive steps.
Villager Daniel has not eaten for 6 steps, so they are starving (step 20). Every villager must eat at least once in every 6 consecutive steps.
Villager Barbara has not eaten for 6 steps, so they are starving (step 21). Every villager must eat at least once in every 6 consecutive steps.
(violated 23 times in total, at steps 20, 21, 22, 23, 24, 25, 26, 27)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=3] __
Only 0 wheat will be left after step 30 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Kimberly, Barbara). Keep enough wheat in reserve for the meals that are due.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[no_initial_warriors] _
Only 0 wheat will be left after step 30 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Kimberly). Keep enough wheat in reserve for the meals that are due.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15] _
Only 0 wheat will be left after step 27 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (James). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 28 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (James). Keep enough wheat in reserve for the meals that are due.
(violated 2 times in total, at steps 27, 28)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15,seed=1] _
Only 0 wheat will be left after step 20 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Kimberly, Michelle, Paul). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 21 (after the meals, spawning and farming in this step), but 7 villagers will have to eat in the next step (Kimberly, Michelle, Barbara, Susan, Daniel, Paul, Donald). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 22 (after the meals, spawning and farming in this step), but 8 villagers will have to eat in the next step (Kimberly, Michelle, Barbara, Susan, Daniel, James, Paul, Donald). Keep enough wheat in reserve for the meals that are due.
(violated 7 times in total, at steps 20, 21, 22, 23, 24, 25, 26)

Villager Kimberly has not eaten for 6 steps, so they are starving (step 22). Every villager must eat at least once in every 6 consecutive steps.
Villager Michelle has not eaten for 6 steps, so they are starving (step 22). Every villager must eat at least once in every 6 consecutive steps.
Villager Paul has not eaten for 6 steps, so they are starving (step 22). Every villager must eat at least once in every 6 consecutive steps.
(violated 22 times in total, at steps 22, 23, 24, 25, 26)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[seed=1] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[seed=2] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[seed=3] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[no_initial_warriors] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[initial_wheat=15,seed=1] _
To win the game, the Dragon must be killed.
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[seed=1] __
Farmer Barbara should stay in the Village.
Farmer William should stay in the Village.
Farmer Kimberly should stay in the Village.
(violated 5 times in total, at steps 16, 18, 19)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[seed=2] __
Farmer Barbara should stay in the Village.
Farmer William should stay in the Village.
Farmer Kimberly should stay in the Village.
(violated 7 times in total, at steps 16, 17, 18, 19)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[seed=3] __
Farmer William should stay in the Village.
Farmer Kimberly should stay in the Village.
(violated 18 times in total, at steps 17, 18, 19, 22, 23, 24, 27, 28, 29)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[no_initial_warriors] _
Farmer William should stay in the Village.
Farmer Kimberly should stay in the Village.
(violated 12 times in total, at steps 17, 18, 19, 22, 23, 24, 27, 28, 29)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[initial_wheat=15] _
Farmer William should stay in the Village.
Farmer Kimberly should stay in the Village.
Farmer Barbara should stay in the Village.
(violated 17 times in total, at steps 17, 18, 19, 20, 22, 23, 24)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[initial_wheat=15,seed=1] _
Farmer Kimberly should stay in the Village.
Farmer Barbara should stay in the Village.
Farmer Susan should stay in the Village.
(violated 8 times in total, at steps 18, 19, 20)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated_at_the_end[seed=3] _
At least one new farmer should be spawned to increase the chance of killing the Dragon.
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated_at_the_end[no_initial_warriors] _
At least one new farmer should be spawned to increase the chance of killing the Dragon.
================================ Test Results =================================
TestAdaptSystem::test_no_repeated_assignments:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_no_invalid_groups:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptRequiredConstraints::test_no_required_constraints_violated_at_the_end:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15,seed=1
 - passed for: initial_wheat=15
TestAdaptOptionalConstraints::test_no_optional_constraints_violated_at_the_end:
 - failed for: seed=3, no_initial_warriors
 - passed for: seed=1, seed=2, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_no_invalid_assignments:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_all_assigned:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptRequiredConstraints::test_no_required_constraints_violated:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptOptionalConstraints::test_no_optional_constraints_violated:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
31 failed, 20 passed in 7.30s

Update your code to fix the failing tests. Only the system and required tests need to be fixed, the optional tests are just hints for improving your solution.

We also evaluated your code in a simulation of the game. You achieved a win rate of 0%. The average number of turns (steps) to win was N/A (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
