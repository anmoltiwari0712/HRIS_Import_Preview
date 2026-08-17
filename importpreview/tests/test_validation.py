import unittest 

 

from importpreview.core.parsing import RawRow 

from importpreview.core.validation import validate_identities 

 

 

def _row(row_number, employee_id, email): 

    return RawRow( 

        row_number=row_number, 

        employee_id=employee_id, 

        employee_name=f"Person {row_number}", 

        email=email, 

        manager_id="", 

        manager_email="", 

        department="Eng", 

    ) 

 

 

class ValidateIdentitiesTests(unittest.TestCase): 

    def test_missing_employee_id_is_rejected(self): 

        rows = [_row(2, "", "a@example.com")] 

        accepted, errors = validate_identities(rows) 

        self.assertEqual(accepted, []) 

        self.assertEqual(len(errors), 1) 

        self.assertIn("employee_id", errors[0].message) 

 

    def test_missing_email_is_rejected(self): 

        rows = [_row(2, "E1", "")] 

        accepted, errors = validate_identities(rows) 

        self.assertEqual(accepted, []) 

        self.assertIn("email", errors[0].message) 

 

    def test_duplicate_employee_id_invalidates_all_matching_rows(self): 

        rows = [_row(2, "E1", "a@example.com"), _row(3, "E1", "b@example.com")] 

        accepted, errors = validate_identities(rows) 

        self.assertEqual(accepted, []) 

        self.assertEqual(len(errors), 2) 

        self.assertTrue(all("Duplicate employee_id" in e.message for e in errors)) 

 

    def test_duplicate_email_after_lowercasing_invalidates_rows(self): 

        rows = [_row(2, "E1", "ann@example.com"), _row(3, "E2", "ann@example.com")] 

        accepted, errors = validate_identities(rows) 

        self.assertEqual(accepted, []) 

        self.assertEqual(len(errors), 2) 

 

    def test_unique_rows_are_accepted(self): 

        rows = [_row(2, "E1", "a@example.com"), _row(3, "E2", "b@example.com")] 

        accepted, errors = validate_identities(rows) 

        self.assertEqual(errors, []) 

        self.assertEqual({r.row_number for r in accepted}, {2, 3}) 

 

    def test_one_bad_pair_does_not_invalidate_unrelated_rows(self): 

        rows = [ 

            _row(2, "E1", "a@example.com"), 

            _row(3, "E1", "b@example.com"),  # dup id with row 2 

            _row(4, "E3", "c@example.com"),  # unrelated, should survive 

        ] 

        accepted, _errors = validate_identities(rows) 

        self.assertEqual({r.row_number for r in accepted}, {4}) 

 

 

if __name__ == "__main__": 

    unittest.main() 

 

 