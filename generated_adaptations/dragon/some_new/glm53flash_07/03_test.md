Here is a report from running unit tests on your implementation:

................F.FFF.F.FFF.F.FFFFFFF.FF.FF.FF.F..F                      [100%]
================================== FAILURES ===================================
_____________ TestAdaptSystem.test_no_invalid_assignments[seed=2] _____________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Sarah" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "David" to "eat".
______ TestAdaptSystem.test_no_invalid_assignments[no_initial_warriors] _______
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Robert" to "eat".
________ TestAdaptSystem.test_no_invalid_assignments[initial_wheat=15] ________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Robert" to "eat".
____ TestAdaptSystem.test_no_invalid_assignments[initial_wheat=15,seed=1] _____
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Robert" to "eat".
__________________ TestAdaptSystem.test_all_assigned[seed=2] __________________
The following components have not been assigned to a group:
- in 'assign_in_village': Sarah (Farmer), David (Farmer)
Each component must be assigned exactly once.
___________ TestAdaptSystem.test_all_assigned[no_initial_warriors] ____________
The following components have not been assigned to a group:
- in 'assign_in_village': Robert (Warrior)
Each component must be assigned exactly once.
_____________ TestAdaptSystem.test_all_assigned[initial_wheat=15] _____________
The following components have not been assigned to a group:
- in 'assign_in_village': Robert (Warrior)
Each component must be assigned exactly once.
_________ TestAdaptSystem.test_all_assigned[initial_wheat=15,seed=1] __________
The following components have not been assigned to a group:
- in 'assign_in_village': Robert (Warrior)
Each component must be assigned exactly once.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=2] __
Only 0 wheat will be left after step 17 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Sarah, David, Michael). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 18 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Sarah, David, Michael). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 19 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Sarah, David, Michael). Keep enough wheat in reserve for the meals that are due.
(violated 11 times in total, at steps 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, ...)

Villager Sarah has not eaten for 6 steps, so they are starving (step 19). Every villager must eat at least once in every 6 consecutive steps.
Villager David has not eaten for 6 steps, so they are starving (step 19). Every villager must eat at least once in every 6 consecutive steps.
Villager Michael has not eaten for 6 steps, so they are starving (step 19). Every villager must eat at least once in every 6 consecutive steps.
(violated 9 times in total, at steps 19, 20, 23, 24, 25, 26, 27)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[no_initial_warriors] _
Only 0 wheat will be left after step 13 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Robert). Keep enough wheat in reserve for the meals that are due.

Villager Robert has not eaten for 6 steps, so they are starving (step 15). Every villager must eat at least once in every 6 consecutive steps.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15] _
Only 0 wheat will be left after step 6 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Robert). Keep enough wheat in reserve for the meals that are due.

Villager Robert has not eaten for 6 steps, so they are starving (step 8). Every villager must eat at least once in every 6 consecutive steps.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15,seed=1] _
Only 0 wheat will be left after step 6 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Robert). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 7 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Robert). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 8 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Robert). Keep enough wheat in reserve for the meals that are due.
(violated 9 times in total, at steps 6, 7, 8, 9, 10, 11, 12, 13, 14)

Villager Robert has not eaten for 6 steps, so they are starving (step 8). Every villager must eat at least once in every 6 consecutive steps.
Villager Robert has not eaten for 7 steps, so they are starving (step 9). Every villager must eat at least once in every 6 consecutive steps.
Villager Robert has not eaten for 8 steps, so they are starving (step 10). Every villager must eat at least once in every 6 consecutive steps.
(violated 5 times in total, at steps 8, 9, 10, 13, 14)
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
There were no Warriors at step 11, so nobody could attack the Dragon, but no new Warrior was spawned in the next 5 steps. When there are no Warriors, a new Warrior should be spawned soon.
There were no Warriors at step 12, so nobody could attack the Dragon, but no new Warrior was spawned in the next 5 steps. When there are no Warriors, a new Warrior should be spawned soon.
There were no Warriors at step 13, so nobody could attack the Dragon, but no new Warrior was spawned in the next 5 steps. When there are no Warriors, a new Warrior should be spawned soon.
(violated 14 times in total, at steps 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, ...)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[seed=3] __
There were no Warriors at step 15, so nobody could attack the Dragon, but no new Warrior was spawned in the next 5 steps. When there are no Warriors, a new Warrior should be spawned soon.
There were no Warriors at step 16, so nobody could attack the Dragon, but no new Warrior was spawned in the next 5 steps. When there are no Warriors, a new Warrior should be spawned soon.
There were no Warriors at step 17, so nobody could attack the Dragon, but no new Warrior was spawned in the next 5 steps. When there are no Warriors, a new Warrior should be spawned soon.
(violated 10 times in total, at steps 20, 21, 22, 23, 24, 25, 26, 27, 28, 29)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[no_initial_warriors] _
There were no Warriors at step 1, so nobody could attack the Dragon, but no new Warrior was spawned in the next 5 steps. When there are no Warriors, a new Warrior should be spawned soon.
There were no Warriors at step 2, so nobody could attack the Dragon, but no new Warrior was spawned in the next 5 steps. When there are no Warriors, a new Warrior should be spawned soon.
(violated 2 times in total, at steps 6, 7)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated[initial_wheat=15,seed=1] _
There were no Warriors at step 11, so nobody could attack the Dragon, but no new Warrior was spawned in the next 5 steps. When there are no Warriors, a new Warrior should be spawned soon.
There were no Warriors at step 12, so nobody could attack the Dragon, but no new Warrior was spawned in the next 5 steps. When there are no Warriors, a new Warrior should be spawned soon.
There were no Warriors at step 13, so nobody could attack the Dragon, but no new Warrior was spawned in the next 5 steps. When there are no Warriors, a new Warrior should be spawned soon.
(violated 14 times in total, at steps 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, ...)
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated_at_the_end[seed=1] _
There were no Warriors at step 25, so nobody could attack the Dragon, but no new Warrior was spawned in the next 5 steps. When there are no Warriors, a new Warrior should be spawned soon.
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated_at_the_end[seed=3] _
There were no Warriors at step 25, so nobody could attack the Dragon, but no new Warrior was spawned in the next 5 steps. When there are no Warriors, a new Warrior should be spawned soon.
_ TestAdaptOptionalConstraints.test_no_optional_constraints_violated_at_the_end[initial_wheat=15,seed=1] _
There were no Warriors at step 25, so nobody could attack the Dragon, but no new Warrior was spawned in the next 5 steps. When there are no Warriors, a new Warrior should be spawned soon.
================================ Test Results =================================
TestAdaptSystem::test_no_repeated_assignments:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_no_invalid_groups:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_no_invalid_assignments:
 - failed for: seed=2, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
 - passed for: seed=1, seed=3
TestAdaptSystem::test_all_assigned:
 - failed for: seed=2, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
 - passed for: seed=1, seed=3
TestAdaptRequiredConstraints::test_no_required_constraints_violated:
 - failed for: seed=2, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
 - passed for: seed=1, seed=3
TestAdaptRequiredConstraints::test_no_required_constraints_violated_at_the_end:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15,seed=1
 - passed for: initial_wheat=15
TestAdaptOptionalConstraints::test_no_optional_constraints_violated:
 - failed for: seed=1, seed=3, no_initial_warriors, initial_wheat=15,seed=1
 - passed for: seed=2, initial_wheat=15
TestAdaptOptionalConstraints::test_no_optional_constraints_violated_at_the_end:
 - failed for: seed=1, seed=3, initial_wheat=15,seed=1
 - passed for: seed=2, no_initial_warriors, initial_wheat=15
24 failed, 27 passed in 2.18s

Update your code to fix the failing tests. Only the system and required tests need to be fixed, the optional tests are just hints for improving your solution.

We also evaluated your code in a simulation of the game. You achieved a win rate of 0%. The average number of turns (steps) to win was N/A (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
