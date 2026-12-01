

Looking at the test failures, I identify several critical issues:

1. **Wheat not checked before eating** - assigning to "eat" when wheat=0 causes errors
2. **Unassigned components** - some villagers fall through all conditions
3. **Wheat economy broken** - no wheat production reserve for future meals
4. **Dragon never killed** - no effective attack strategy due to dragon regeneration (5 HP/step when nobody attacks)

The key strategic insight: with just 1 warrior (3 dmg with gaps vs 5 regen), the dragon actually gains HP. We need 2+ warriors attacking with minimal gaps. We also need to stagger warrior meal cycles to minimize gaps.

**Revised Strategy:**
- **Early (steps 1-5):** All farm to build wheat. Send warrior to cave starting step 2.
- **Spawn 2nd warrior** when wheat > 20 by sacrificing 2 farmers. Offset their cycles.
- **Cave rotation:** Warriors leave cave at ssm≥4 (arrive village ssm=5, eat).
- **Wheat budgeting:** Track remaining wheat, never assign eat without wheat available.
- **Late game:** When dragon HP < 20, send everyone to