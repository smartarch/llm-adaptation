Here is a report from running unit tests on your implementation:

................FF.FF.FF.FF.FF...FFFFFFssssssssssss                      [100%]
================================== FAILURES ===================================
_____________ TestAdaptSystem.test_no_invalid_assignments[seed=2] _____________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Jason" to "eat".
_____________ TestAdaptSystem.test_no_invalid_assignments[seed=3] _____________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Sharon" to "eat".
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "David" to "eat".
________ TestAdaptSystem.test_no_invalid_assignments[initial_wheat=15] ________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Patricia" to "eat".
____ TestAdaptSystem.test_no_invalid_assignments[initial_wheat=15,seed=1] _____
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Patricia" to "eat".
__________________ TestAdaptSystem.test_all_assigned[seed=2] __________________
The following components have not been assigned to a group:
- in 'assign_in_village': Jason (Warrior)
Each component must be assigned exactly once.
__________________ TestAdaptSystem.test_all_assigned[seed=3] __________________
The following components have not been assigned to a group:
- in 'assign_in_village': Sharon (Farmer), David (Farmer)
Each component must be assigned exactly once.
_____________ TestAdaptSystem.test_all_assigned[initial_wheat=15] _____________
The following components have not been assigned to a group:
- in 'assign_in_village': Patricia (Warrior)
Each component must be assigned exactly once.
_________ TestAdaptSystem.test_all_assigned[initial_wheat=15,seed=1] __________
The following components have not been assigned to a group:
- in 'assign_in_village': Patricia (Warrior)
Each component must be assigned exactly once.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=2] __
Only 0 wheat will be left after step 25 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Patricia, William). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 26 (after the meals, spawning and farming in this step), but 5 villagers will have to eat in the next step (Sharon, David, Patricia, William, Deborah). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 27 (after the meals, spawning and farming in this step), but 5 villagers will have to eat in the next step (Sharon, David, Patricia, William, Deborah). Keep enough wheat in reserve for the meals that are due.
(violated 6 times in total, at steps 25, 26, 27, 28, 29, 30)

Villager Patricia has not eaten for 6 steps, so they are starving (step 27). Every villager must eat at least once in every 6 consecutive steps.
Villager William has not eaten for 6 steps, so they are starving (step 27). Every villager must eat at least once in every 6 consecutive steps.
Villager Sharon has not eaten for 6 steps, so they are starving (step 28). Every villager must eat at least once in every 6 consecutive steps.
(violated 18 times in total, at steps 27, 28, 29, 30)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=3] __
Only 0 wheat will be left after step 23 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Sharon, David). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 24 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Sharon, David). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 25 (after the meals, spawning and farming in this step), but 5 villagers will have to eat in the next step (Sharon, David, Patricia, William, Deborah). Keep enough wheat in reserve for the meals that are due.
(violated 8 times in total, at steps 23, 24, 25, 26, 27, 28, 29, 30)

Villager Sharon has not eaten for 6 steps, so they are starving (step 25). Every villager must eat at least once in every 6 consecutive steps.
Villager David has not eaten for 6 steps, so they are starving (step 25). Every villager must eat at least once in every 6 consecutive steps.
Villager Sharon has not eaten for 7 steps, so they are starving (step 26). Every villager must eat at least once in every 6 consecutive steps.
(violated 16 times in total, at steps 25, 26, 27, 28, 29, 30)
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
 - failed for: seed=2, seed=3, initial_wheat=15, initial_wheat=15,seed=1
 - passed for: seed=1, no_initial_warriors
TestAdaptSystem::test_all_assigned:
 - failed for: seed=2, seed=3, initial_wheat=15, initial_wheat=15,seed=1
 - passed for: seed=1, no_initial_warriors
TestAdaptRequiredConstraints::test_no_required_constraints_violated:
 - failed for: seed=2, seed=3
 - passed for: seed=1, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptRequiredConstraints::test_no_required_constraints_violated_at_the_end:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
16 failed, 23 passed, 12 skipped in 1.53s

Update your code to fix the failing tests.

We also evaluated your code in a simulation of the game. You achieved a win rate of 0%. The average number of turns (steps) to win was N/A (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
