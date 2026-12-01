Here is a report from running unit tests on your implementation:

...........................F.FF.F..FF..ssssssssssss                      [100%]
================================== FAILURES ===================================
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=1] __
Only 0 wheat will be left after step 22 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Patricia, Charles). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 24 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Betty). Keep enough wheat in reserve for the meals that are due.
(violated 2 times in total, at steps 22, 24)

Villager Patricia has not eaten for 6 steps, so they are starving (step 24). Every villager must eat at least once in every 6 consecutive steps.
Villager Charles has not eaten for 6 steps, so they are starving (step 24). Every villager must eat at least once in every 6 consecutive steps.
Villager Betty has not eaten for 6 steps, so they are starving (step 26). Every villager must eat at least once in every 6 consecutive steps.
(violated 3 times in total, at steps 24, 26)
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[seed=3] __
Only 0 wheat will be left after step 16 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (Patricia). Keep enough wheat in reserve for the meals that are due.
Only 0 wheat will be left after step 30 (after the meals, spawning and farming in this step), but 1 villagers will have to eat in the next step (William). Keep enough wheat in reserve for the meals that are due.
(violated 2 times in total, at steps 16, 30)

Villager Patricia has not eaten for 6 steps, so they are starving (step 18). Every villager must eat at least once in every 6 consecutive steps.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[no_initial_warriors] _
Only 1 wheat will be left after step 28 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Patricia, Charles). Keep enough wheat in reserve for the meals that are due.

Villager Charles has not eaten for 6 steps, so they are starving (step 30). Every villager must eat at least once in every 6 consecutive steps.
_ TestAdaptRequiredConstraints.test_no_required_constraints_violated[initial_wheat=15,seed=1] _
Only 0 wheat will be left after step 18 (after the meals, spawning and farming in this step), but 2 villagers will have to eat in the next step (Donald, Betty). Keep enough wheat in reserve for the meals that are due.

Villager Donald has not eaten for 6 steps, so they are starving (step 20). Every villager must eat at least once in every 6 consecutive steps.
Villager Betty has not eaten for 6 steps, so they are starving (step 20). Every villager must eat at least once in every 6 consecutive steps.
(violated 2 times in total, at steps 20)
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
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptSystem::test_all_assigned:
 - passed for: seed=1, seed=2, seed=3, no_initial_warriors, initial_wheat=15, initial_wheat=15,seed=1
TestAdaptRequiredConstraints::test_no_required_constraints_violated:
 - failed for: seed=1, seed=3, no_initial_warriors, initial_wheat=15,seed=1
 - passed for: seed=2, initial_wheat=15
TestAdaptRequiredConstraints::test_no_required_constraints_violated_at_the_end:
 - failed for: seed=3, no_initial_warriors
 - passed for: seed=1, seed=2, initial_wheat=15, initial_wheat=15,seed=1
6 failed, 33 passed, 12 skipped in 1.43s

Update your code to fix the failing tests.

We also evaluated your code in a simulation of the game. You achieved a win rate of 67%. The average number of turns (steps) to win was 22.0 (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
