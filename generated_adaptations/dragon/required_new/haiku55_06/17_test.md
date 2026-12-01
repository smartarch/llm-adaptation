Here is a report from running unit tests on your implementation:

...............FFFFFFFFFFFFFFFFFFF..F..ssssssssssss                      [100%]
================================== FAILURES ===================================
_____________ TestAdaptSystem.test_no_invalid_assignments[seed=1] _____________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Thomas" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "David" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Robert" to "eat".
_____________ TestAdaptSystem.test_no_invalid_assignments[seed=2] _____________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Thomas" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "David" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Robert" to "eat".
_____________ TestAdaptSystem.test_no_invalid_assignments[seed=3] _____________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "David" to "eat".
______ TestAdaptSystem.test_no_invalid_assignments[no_initial_warriors] _______
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Mark" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Carol" to "eat".
________ TestAdaptSystem.test_no_invalid_assignments[initial_wheat=15] ________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Nancy" to "eat".
____ TestAdaptSystem.test_no_invalid_assignments[initial_wheat=15,seed=1] _____
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Nancy" to "eat".
__________________ TestAdaptSystem.test_all_assigned[seed=1] __________________
The following components have not been assigned to a group:
- in 'assign_in_village': Thomas (Warrior), David (Warrior), Robert (Warrior)
Each component must be assigned exactly once.
__________________ TestAdaptSystem.test_all_assigned[seed=2] __________________
The following components have not been assigned to a group:
- in 'assign_in_village': Thomas (Warrior), David (Warrior), Robert (Warrior)
Each component must be assigned exactly once.
__________________ TestAdaptSystem.test_all_assigned[seed=3] __________________
The following components have not been assigned to a group:
- in 'assign_in_village': David (Warrior)
Each component must be assigned exactly once.
___________ TestAdaptSystem.test_all_assigned[no_initial_warriors] ____________
The following components have not been assigned to a group:
- in 'assign_in_village': Mark (Warrior), Carol (Warrior)
Each component must be assigned exactly once.
_____________ TestAdaptSystem.test_all_assigned[initial_wheat=15] _____________
The following components have not been assigned to a group:
- in 'assign_in_village': Nancy (Warrior)
Each component must be assigned exactly once.
_________ TestAdaptSystem.test_all_assigned[initial_wheat=15,seed=1] __________
The following components have not been assigned to a group:
- in 'assign_in_village': Nancy (Warrior)
Each component must be assigned exactly once.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=1] __
Only 2 wheat will be left after step 17 (after the meals, spawning and farming in this step), but 5 villagers will have to eat in the next step (Sandra, Ronald, Thomas, David, Robert). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 18 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Thomas, David, Robert). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 23 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Sandra). Keep enough wheat in reserve for the meals that are due.
(violated 7 times in total, at steps 17, 18, 23, 24, 28, 29, 30)

Villager Thomas has not eaten for 6 steps, so they are starving (step 19). Every villager must eat at least once in every 6 consecutive steps.
Villager David has not eaten for 6 steps, so they are starving (step 19). Every villager must eat at least once in every 6 consecutive steps.
Villager Robert has not eaten for 6 steps, so they are starving (step 19). Every villager must eat at least once in every 6 consecutive steps.
(violated 7 times in total, at steps 19, 20, 30)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=2] __
Only 2 wheat will be left after step 17 (after the meals, spawning and farming in this step), but 5 villagers will have to eat in the next step (Sandra, Ronald, Thomas, David, Robert). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 18 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Thomas, David, Robert). Keep enough wheat in reserve for the meals that are due.
(violated 2 times in total, at steps 17, 18)

Villager Thomas has not eaten for 6 steps, so they are starving (step 19). Every villager must eat at least once in every 6 consecutive steps.
Villager David has not eaten for 6 steps, so they are starving (step 19). Every villager must eat at least once in every 6 consecutive steps.
Villager Robert has not eaten for 6 steps, so they are starving (step 19). Every villager must eat at least once in every 6 consecutive steps.
(violated 6 times in total, at steps 19, 20)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=3] __
Only 3 wheat will be left after step 17 (after the meals, spawning and farming in this step), but 4 villagers will have to eat in the next step (Sandra, Ronald, Thomas, David). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 18 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (David). Keep enough wheat in reserve for the meals that are due.
Only 1 wheat will be left after step 23 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Sandra, Thomas). Keep enough wheat in reserve for the meals that are due.
(violated 4 times in total, at steps 17, 18, 23, 24)

Villager David has not eaten for 6 steps, so they are starving (step 19). Every villager must eat at least once in every 6 consecutive steps.
Villager David has not eaten for 7 steps, so they are starving (step 20). Every villager must eat at least once in every 6 consecutive steps.
Villager Thomas has not eaten for 6 steps, so they are starving (step 25). Every villager must eat at least once in every 6 consecutive steps.
(violated 3 times in total, at steps 19, 20, 25)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[no_initial_warriors] _
Only 1 wheat will be left after step 16 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Laura, Mark, Carol). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 17 (after the meals, spawning and farming in this step), but 5 villagers will have to eat in the next step (Mark, Carol, Sandra, Ronald, Nancy). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 18 (after the meals, spawning and farming in this step), but 5 villagers will have to eat in the next step (Sandra, Ronald, Mark, Carol, Nancy). Keep enough wheat in reserve for the meals that are due.
(violated 11 times in total, at steps 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, ...)

Villager Mark has not eaten for 6 steps, so they are starving (step 18). Every villager must eat at least once in every 6 consecutive steps.
Villager Carol has not eaten for 6 steps, so they are starving (step 18). Every villager must eat at least once in every 6 consecutive steps.
Villager Mark has not eaten for 7 steps, so they are starving (step 19). Every villager must eat at least once in every 6 consecutive steps.
(violated 14 times in total, at steps 18, 19, 20, 23, 24, 25, 26)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15] _
Only 4 wheat will be left after step 14 (after the meals, spawning and farming in this step), but 5 villagers will have to eat in the next step (Sandra, Ronald, Thomas, Carol, Nancy). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 15 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Nancy, Laura, Mark). Keep enough wheat in reserve for the meals that are due.
Only 1 wheat will be left after step 20 (after the meals, spawning and farming in this step), but 4 villagers will have to eat in the next step (Sandra, Ronald, Thomas, Carol). Keep enough wheat in reserve for the meals that are due.
(violated 3 times in total, at steps 14, 15, 20)

Villager Nancy has not eaten for 6 steps, so they are starving (step 16). Every villager must eat at least once in every 6 consecutive steps.
Villager Laura has not eaten for 6 steps, so they are starving (step 17). Every villager must eat at least once in every 6 consecutive steps.
Villager Mark has not eaten for 6 steps, so they are starving (step 17). Every villager must eat at least once in every 6 consecutive steps.
(violated 4 times in total, at steps 16, 17)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15,seed=1] _
Only 4 wheat will be left after step 14 (after the meals, spawning and farming in this step), but 5 villagers will have to eat in the next step (Sandra, Ronald, Thomas, Carol, Nancy). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 15 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Nancy, Laura, Mark). Keep enough wheat in reserve for the meals that are due.
Only 2 wheat will be left after step 20 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Sandra, Ronald, Thomas). Keep enough wheat in reserve for the meals that are due.
(violated 4 times in total, at steps 14, 15, 20, 21)

Villager Nancy has not eaten for 6 steps, so they are starving (step 16). Every villager must eat at least once in every 6 consecutive steps.
Villager Laura has not eaten for 6 steps, so they are starving (step 17). Every villager must eat at least once in every 6 consecutive steps.
Villager Mark has not eaten for 6 steps, so they are starving (step 17). Every villager must eat at least once in every 6 consecutive steps.
(violated 6 times in total, at steps 16, 17, 22, 23)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[seed=1] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[no_initial_warriors] _
To win the game, the Dragon must be killed.
================================ Test Results =================================
TestAdaptSystem::test_no_repeated_assignments:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_no_invalid_groups:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptRequiredConstraints::test_no_required_constraints_violated_at_the_end:
 - failed for: seed=1, no_initial_warriors
 - passed for: seed=2, seed=3, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_no_invalid_assignments:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_all_assigned:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptRequiredConstraints::test_no_required_constraints_violated:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
20 failed, 19 passed, 12 skipped in 1.51s

Update your code to fix the failing tests.

We also evaluated your code in a simulation of the game. You achieved a win rate of 67%. The average number of turns (steps) to win was 23.5 (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
