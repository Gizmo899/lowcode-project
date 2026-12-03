# Week 7 - Bugs found by checking and testing

## Bug 1
- **Found by:** Ruff
- **Where:** lint_practice.py
- **What the specification says should happen:**
- **What actually happened:**  B006 Do not use mutable data structures for argument defaults
- **How I fixed it:**  Change tags=[] to tags=None, then add  if tags is None: tags = [] inside
- **The test or rule that now catches it:** Passed

## Bug 2
- **Found by:** Ruff
- **Where:** lint_practice.py
- **What the specification says should happen:**
- **What actually happened:**  S608 Possible SQL injection vector through string-based query construction
- **How I fixed it:**   Use a ? placeholder:  "… WHERE name = ?"  and  conn.execute(query, (name,))
- **The test or rule that now catches it:** Passed

## Bug 3
- **Found by:** Ruff
- **Where:** lint_practice.py
- **What the specification says should happen:**
- **What actually happened:**  F841 Local variable `total` is assigned to but never used & F821 Undefined name `totl`
- **How I fixed it:**   Fix the typo: totl → total
- **The test or rule that now catches it:** Passed

## Bug 4
- **Found by:** Ruff
- **Where:** lint_practice.py
- **What the specification says should happen:**
- **What actually happened:**  E722 Do not use bare `except`
- **How I fixed it:**   Remove try/except. Check  'if not scores: return 0'  at the top instead.
- **The test or rule that now catches it:** Passed

## Bug 5
- **Found by:** pytest
- **Where:** validators.py
- **What the specification says should happen:**  The title must not be empty or only spaces and can be up to 200 characters long. 200 is allowed.
- **What actually happened:**  The title did not include the lenght of 200, maximum size accepted was 199 (because < MAX_TITLE_LENGHT)
- **How I fixed it:**   Added '=' to this line:  return 0 < len(title) <= MAX_TITLE_LENGTH
- **The test or rule that now catches it:** Passed

## Bug 6
- **Found by:** pytest
- **Where:** test_from_spec.py
- **What the specification says should happen:**  Empty title should be considered invalid.
- **What actually happened:**  test_empty_title_is_invalid FAILED
- **How I fixed it:**   Changed the last line in 'test_validators.py': put 'False' instead of 'True'
- **The test or rule that now catches it:** Passed

## Bug 7
- **Found by:** pytest
- **Where:** test_from_spec.py
- **What the specification says should happen:**  Title made by only spaces should be considered invalid.
- **What actually happened:**  test_title_of_only_spaces_is_invalid FAILED
- **How I fixed it:**   Changed the last line in 'test_validators.py': put 'False' instead of 'True'
- **The test or rule that now catches it:** Passed