Here is a report from running unit tests on your implementation:

..Fssssssssssssssssssssssssssssssssssssssssssssssss                      [100%]
================================== FAILURES ===================================
_____________ TestConfiguration.test_adaptation_class_is_correct ______________
generated_adaptations\tests\test_generic.py:41: in test_adaptation_class_is_correct
    module = importlib.import_module(f"generated_adaptations.{example}.{variant}.{adaptation_name.replace('/', '.')}")
..\..\..\..\AppData\Local\Programs\Python\Python311\Lib\importlib\__init__.py:126: in import_module
    return _bootstrap._gcd_import(name[level:], package, level)
<frozen importlib._bootstrap>:1204: in _gcd_import
    ???
<frozen importlib._bootstrap>:1176: in _find_and_load
    ???
<frozen importlib._bootstrap>:1147: in _find_and_load_unlocked
    ???
<frozen importlib._bootstrap>:690: in _load_unlocked
    ???
<frozen importlib._bootstrap_external>:940: in exec_module
    ???
<frozen importlib._bootstrap>:241: in _call_with_frames_removed
    ???
generated_adaptations\dragon\some_new\qwen38flash_07\code_02.py:1: in <module>
    class SmartAdaptation(DragonHuntAdaptation):
E   NameError: name 'DragonHuntAdaptation' is not defined
================================ Test Results =================================
1 failed, 2 passed, 48 skipped in 0.28s

Update your code to fix the failing tests. Only the system and required tests need to be fixed, the optional tests are just hints for improving your solution.

We also evaluated your code in a simulation of the game. You achieved a win rate of 0%. The average number of turns (steps) to win was N/A (only the won games are counted, N/A if all games are lost).

Try to improve your code or come up with a different approach to win the game in fewer turns.
