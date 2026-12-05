# Week 7 - Bugs found by checking and testing

## Bug 1
- **Found by:** Ruff
- **Where:** test_constraints.py
- **What the specification says should happen:**
- **What actually happened:**  RUF059 Unpacked variable `seeker` is never used
 def test_delete_rule_3_set_null_deleting_an_adviser_keeps_the_cvs_they_decided(self):
          adviser, seeker, cv = self.family()
- **How I fixed it:**  Prefix 'seeker' with an underscore = _seeker
- **The test or rule that now catches it:** Passed

## Bug 2
- **Found by:** Ruff
- **Where:** migrate.py
- **What the specification says should happen:**  
- **What actually happened:**  found the bug BLE001 Do not catch blind exception: `Exception`
- **How I fixed it:**   Changed code in order to catch only the errors apply_migrations can actually raise: OSError, UnicodeDecodeError, sqlite3.Error
- **The test or rule that now catches it:** Passed

## Bug 3
- **Found by:** pytest
- **Where:** test_constraints.py
- **What the specification says should happen:**  
- **What actually happened:**  test_delete_rule_2_set_null_deleting_an_adviser_keeps_their_jobseekers_and_empties_the_link. 
The helper family() returns three values (adviser, jobseeker, CV), but line 310 of tests/test_constraints.py only expects two.
- **How I fixed it:**   Changed the line 310 into: adviser, jobseeker, _ = self.family()
- **The test or rule that now catches it:** Passed