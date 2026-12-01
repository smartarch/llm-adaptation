Here is a report from running unit tests on your implementation:

...FFFFFF............FFFFFFF.FF....F...............                      [100%]
================================== FAILURES ===================================
____________ TestAdaptSystem.test_no_repeated_assignments[seed=1] _____________
In 'assign_in_village', 1 components were assigned more than once. Each component must be assigned exactly once.
____________ TestAdaptSystem.test_no_repeated_assignments[seed=2] _____________
In 'assign_in_village', 1 components were assigned more than once. Each component must be assigned exactly once.
____________ TestAdaptSystem.test_no_repeated_assignments[seed=3] _____________
In 'assign_in_village', 1 components were assigned more than once. Each component must be assigned exactly once.
______ TestAdaptSystem.test_no_repeated_assignments[no_initial_warriors] ______
In 'assign_in_village', 1 components were assigned more than once. Each component must be assigned exactly once.
_______ TestAdaptSystem.test_no_repeated_assignments[initial_wheat=15] ________
In 'assign_in_village', 1 components were assigned more than once. Each component must be assigned exactly once.
____ TestAdaptSystem.test_no_repeated_assignments[initial_wheat=15,seed=1] ____
In 'assign_in_village', 1 components were assigned more than once. Each component must be assigned exactly once.
__________________ TestAdaptSystem.test_all_assigned[seed=1] __________________
The following components have not been assigned to a group:
- in 'assign_in_village': Carol (Warrior), William (Warrior)
Each component must be assigned exactly once.
__________________ TestAdaptSystem.test_all_assigned[seed=2] __________________
The following components have not been assigned to a group:
- in 'assign_in_village': Carol (Warrior)
Each component must be assigned exactly once.
__________________ TestAdaptSystem.test_all_assigned[seed=3] __________________
The following components have not been assigned to a group:
- in 'assign_in_village': Thomas (Warrior), William (Warrior)
Each component must be assigned exactly once.
___________ TestAdaptSystem.test_all_assigned[no_initial_warriors] ____________
The following components have not been assigned to a group:
- in 'assign_in_village': Carol (Warrior), William (Warrior)
Each component must be assigned exactly once.
_____________ TestAdaptSystem.test_all_assigned[initial_wheat=15] _____________
The following components have not been assigned to a group:
- in 'assign_in_village': Betty (Warrior), Carol (Warrior)
Each component must be assigned exactly once.
_________ TestAdaptSystem.test_all_assigned[initial_wheat=15,seed=1] __________
The following components have not been assigned to a group:
- in 'assign_in_village': Betty (Warrior), Carol (Warrior)
Each component must be assigned exactly once.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=1] __
Only 0 wheat will be left after step 23 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Steven, Karen). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 25 (after the meals, spawning and farming in this step), but 4 villagers will have to eat in the next step (Michelle, Maria, Steven, Karen). Keep enough wheat in reserve for the meals that are due.
(violated 2 times in total, at steps 23, 25)

Villager Steven has not eaten for 6 steps, so they are starving (step 25). Every villager must eat at least once in every 6 consecutive steps.
Villager Karen has not eaten for 6 steps, so they are starving (step 25). Every villager must eat at least once in every 6 consecutive steps.
(violated 2 times in total, at steps 25)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=3] __
Only 0 wheat will be left after step 15 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Donna). Keep enough wheat in reserve for the meals that are due.

Villager William has not eaten for 6 steps, so they are starving (step 16). Every villager must eat at least once in every 6 consecutive steps.
Villager Donna has not eaten for 6 steps, so they are starving (step 17). Every villager must eat at least once in every 6 consecutive steps.
Villager William has not eaten for 7 steps, so they are starving (step 17). Every villager must eat at least once in every 6 consecutive steps.
(violated 5 times in total, at steps 16, 17, 18)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[no_initial_warriors] _
Only 1 wheat will be left after step 25 (after the meals, spawning and farming in this step), but 3 villagers will have to eat in the next step (Michelle, Maria, Thomas). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 27 (after the meals, spawning and farming in this step), but 4 villagers will have to eat in the next step (Maria, Thomas, William, Brian). Keep enough wheat in reserve for the meals that are due.
(violated 2 times in total, at steps 25, 27)

Villager Maria has not eaten for 6 steps, so they are starving (step 27). Every villager must eat at least once in every 6 consecutive steps.
Villager Thomas has not eaten for 6 steps, so they are starving (step 27). Every villager must eat at least once in every 6 consecutive steps.
(violated 2 times in total, at steps 27)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[seed=3] _
To win the game, the Dragon must be killed.
================================ Test Results =================================
TestAdaptSystem::test_no_invalid_groups:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_no_invalid_assignments:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptRequiredConstraints::test_no_required_constraints_violated:
 - failed for: seed=1, seed=3, no_initial_warriors
 - passed for: seed=2, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptRequiredConstraints::test_no_required_constraints_violated_at_the_end:
 - failed for: seed=3
 - passed for: seed=1, seed=2, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptOptionalConstraints::test_no_optional_constraints_violated:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptOptionalConstraints::test_no_optional_constraints_violated_at_the_end:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_no_repeated_assignments:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_all_assigned:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
16 failed, 35 passed in 1.85s

Update your code to fix the failing tests.

We also evaluated your code in a simulation of the game. You achieved a win rate of 67%. The average number of turns (steps) to win was 23.0 (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
