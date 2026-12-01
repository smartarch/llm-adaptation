Here is a report from running unit tests on your implementation:

...............F.FFFFF.FFFFFFFFFFF.FF..............                      [100%]
================================== FAILURES ===================================
_____________ TestAdaptSystem.test_no_invalid_assignments[seed=1] _____________
In 'assign_in_village': Not enough wheat to spawn new villager. Cannot assign "Lisa" to "spawn warrior".
_____________ TestAdaptSystem.test_no_invalid_assignments[seed=3] _____________
In 'assign_in_village': Not enough wheat to spawn new villager. Cannot assign "Nancy" to "spawn warrior".
______ TestAdaptSystem.test_no_invalid_assignments[no_initial_warriors] _______
In 'assign_in_village': Not enough wheat to spawn new villager. Cannot assign "Lisa" to "spawn warrior".
________ TestAdaptSystem.test_no_invalid_assignments[initial_wheat=15] ________
In 'assign_in_village': Not enough wheat for a meal. Cannot assign "Thomas" to "eat".
____ TestAdaptSystem.test_no_invalid_assignments[initial_wheat=15,seed=1] _____
In 'assign_in_village': Not enough wheat to spawn new villager. Cannot assign "Sandra" to "spawn warrior".
__________________ TestAdaptSystem.test_all_assigned[seed=1] __________________
The following components have not been assigned to a group:
- in 'assign_in_village': Lisa (Warrior)
Each component must be assigned exactly once.
__________________ TestAdaptSystem.test_all_assigned[seed=3] __________________
The following components have not been assigned to a group:
- in 'assign_in_village': Nancy (Warrior)
Each component must be assigned exactly once.
___________ TestAdaptSystem.test_all_assigned[no_initial_warriors] ____________
The following components have not been assigned to a group:
- in 'assign_in_village': Lisa (Warrior)
Each component must be assigned exactly once.
_____________ TestAdaptSystem.test_all_assigned[initial_wheat=15] _____________
The following components have not been assigned to a group:
- in 'assign_in_village': Thomas (Warrior)
Each component must be assigned exactly once.
_________ TestAdaptSystem.test_all_assigned[initial_wheat=15,seed=1] __________
The following components have not been assigned to a group:
- in 'assign_in_village': Sandra (Warrior)
Each component must be assigned exactly once.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=1] __
Villager Thomas has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Betty has not eaten for 4 steps and is still in the Cave (step 7). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Kenneth has not eaten for 4 steps and is still in the Cave (step 13). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 7 times in total, at steps 5, 7, 13, 16, 22, 23, 26)

Villager Thomas has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Lisa has not eaten for 6 steps, so they are starving (step 18). Every villager must eat at least once in every 6 consecutive steps.
Villager Lisa has not eaten for 6 steps, so they are starving (step 25). Every villager must eat at least once in every 6 consecutive steps.
(violated 4 times in total, at steps 7, 18, 25, 28)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=2] __
Villager Thomas has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Betty has not eaten for 4 steps and is still in the Cave (step 7). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Ronald has not eaten for 4 steps and is still in the Cave (step 9). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 7 times in total, at steps 5, 7, 9, 12, 13, 16, 17)

Villager Thomas has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Betty has not eaten for 6 steps, so they are starving (step 9). Every villager must eat at least once in every 6 consecutive steps.
Villager Ronald has not eaten for 6 steps, so they are starving (step 11). Every villager must eat at least once in every 6 consecutive steps.
(violated 6 times in total, at steps 7, 9, 11, 14, 15, 18)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=3] __
Villager Thomas has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Kenneth has not eaten for 4 steps and is still in the Cave (step 13). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Nancy has not eaten for 4 steps and is still in the Cave (step 18). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 6 times in total, at steps 5, 13, 18, 22, 24, 28)

Villager Kenneth has not eaten for 6 steps, so they are starving (step 15). Every villager must eat at least once in every 6 consecutive steps.
Villager Nancy has not eaten for 6 steps, so they are starving (step 20). Every villager must eat at least once in every 6 consecutive steps.
Villager Joseph has not eaten for 6 steps, so they are starving (step 24). Every villager must eat at least once in every 6 consecutive steps.
(violated 5 times in total, at steps 15, 20, 24, 26, 30)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[no_initial_warriors] _
Villager Betty has not eaten for 4 steps and is still in the Cave (step 7). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Ronald has not eaten for 4 steps and is still in the Cave (step 9). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Kenneth has not eaten for 4 steps and is still in the Cave (step 13). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 7 times in total, at steps 7, 9, 13, 16, 23, 26, 29)

Villager Betty has not eaten for 6 steps, so they are starving (step 9). Every villager must eat at least once in every 6 consecutive steps.
Villager Ronald has not eaten for 6 steps, so they are starving (step 11). Every villager must eat at least once in every 6 consecutive steps.
Villager Kenneth has not eaten for 6 steps, so they are starving (step 15). Every villager must eat at least once in every 6 consecutive steps.
(violated 6 times in total, at steps 9, 11, 15, 18, 25, 28)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15] _
Villager Thomas has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Ronald has not eaten for 4 steps and is still in the Cave (step 8). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Lisa has not eaten for 4 steps and is still in the Cave (step 13). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 5 times in total, at steps 5, 8, 13, 16)

Villager Thomas has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Ronald has not eaten for 6 steps, so they are starving (step 10). Every villager must eat at least once in every 6 consecutive steps.
Villager Lisa has not eaten for 6 steps, so they are starving (step 15). Every villager must eat at least once in every 6 consecutive steps.
(violated 5 times in total, at steps 7, 10, 15, 18)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15,seed=1] _
Villager Thomas has not eaten for 4 steps and is still in the Cave (step 5). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Thomas has not eaten for 4 steps and is still in the Cave (step 12). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
Villager Lisa has not eaten for 4 steps and is still in the Cave (step 13). Moving to the Village takes one step, so they should go to the Village now to be able to eat in time.
(violated 7 times in total, at steps 5, 12, 13, 18, 19, 20)

Villager Thomas has not eaten for 6 steps, so they are starving (step 7). Every villager must eat at least once in every 6 consecutive steps.
Villager Lisa has not eaten for 6 steps, so they are starving (step 15). Every villager must eat at least once in every 6 consecutive steps.
Villager Nancy has not eaten for 6 steps, so they are starving (step 15). Every villager must eat at least once in every 6 consecutive steps.
(violated 6 times in total, at steps 7, 15, 20, 21, 22)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[seed=1] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[seed=3] _
To win the game, the Dragon must be killed.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated_at_the_end[no_initial_warriors] _
To win the game, the Dragon must be killed.
================================ Test Results =================================
TestAdaptSystem::test_no_repeated_assignments:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_no_invalid_groups:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_no_invalid_assignments:
 - failed for: seed=1, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
 - passed for: seed=2
TestAdaptSystem::test_all_assigned:
 - failed for: seed=1, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
 - passed for: seed=2
TestAdaptRequiredConstraints::test_no_required_constraints_violated_at_the_end:
 - failed for: seed=1, seed=3, no_initial_warriors
 - passed for: seed=2, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptOptionalConstraints::test_no_optional_constraints_violated:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptOptionalConstraints::test_no_optional_constraints_violated_at_the_end:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptRequiredConstraints::test_no_required_constraints_violated:
 - failed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
19 failed, 32 passed in 2.44s

Update your code to fix the failing tests.

We also evaluated your code in a simulation of the game. You achieved a win rate of 33%. The average number of turns (steps) to win was 18.0 (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
