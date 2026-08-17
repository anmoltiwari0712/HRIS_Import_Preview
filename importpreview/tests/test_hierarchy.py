import unittest 

 

from importpreview.core.hierarchy import build_hierarchy 

from importpreview.core.parsing import RawRow 

 

 

def _row(row_number, employee_id, email, manager_id="", manager_email="", name=None): 

    return RawRow( 

        row_number=row_number, 

        employee_id=employee_id, 

        employee_name=name or f"Person {employee_id}", 

        email=email, 

        manager_id=manager_id, 

        manager_email=manager_email, 

        department="Eng", 

    ) 

 

 

class BuildHierarchyTests(unittest.TestCase): 

    def test_employee_with_no_manager_fields_is_root(self): 

        rows = [_row(2, "E1", "e1@example.com")] 

        employees, errors, _counts, _cyclic = build_hierarchy(rows) 

        self.assertEqual(errors, []) 

        self.assertTrue(employees["E1"].is_root) 

 

    def test_manager_resolved_by_id_only(self): 

        rows = [ 

            _row(2, "M1", "m1@example.com"), 

            _row(3, "E1", "e1@example.com", manager_id="M1"), 

        ] 

        employees, errors, counts, _cyclic = build_hierarchy(rows) 

        self.assertEqual(errors, []) 

        self.assertEqual(employees["E1"].resolved_manager_id, "M1") 

        self.assertEqual(counts["M1"], 1) 

 

    def test_manager_resolved_by_email_only(self): 

        rows = [ 

            _row(2, "M1", "m1@example.com"), 

            _row(3, "E1", "e1@example.com", manager_email="m1@example.com"), 

        ] 

        employees, errors, _counts, _cyclic = build_hierarchy(rows) 

        self.assertEqual(errors, []) 

        self.assertEqual(employees["E1"].resolved_manager_id, "M1") 

 

    def test_both_manager_fields_consistent_is_fine(self): 

        rows = [ 

            _row(2, "M1", "m1@example.com"), 

            _row(3, "E1", "e1@example.com", manager_id="M1", manager_email="m1@example.com"), 

        ] 

        employees, errors, _counts, _cyclic = build_hierarchy(rows) 

        self.assertEqual(errors, []) 

        self.assertEqual(employees["E1"].resolved_manager_id, "M1") 

 

    def test_conflicting_manager_references_produce_error(self): 

        rows = [ 

            _row(2, "M1", "m1@example.com"), 

            _row(3, "M2", "m2@example.com"), 

            _row(4, "E1", "e1@example.com", manager_id="M1", manager_email="m2@example.com"), 

        ] 

        employees, errors, _counts, _cyclic = build_hierarchy(rows) 

        self.assertEqual(len(errors), 1) 

        self.assertIn("identify different employees", errors[0].message) 

        self.assertIsNone(employees["E1"].resolved_manager_id) 

        self.assertFalse(employees["E1"].is_root) 

 

    def test_manager_not_found_produces_error(self): 

        rows = [_row(2, "E1", "e1@example.com", manager_id="GHOST")] 

        employees, errors, _counts, _cyclic = build_hierarchy(rows) 

        self.assertEqual(len(errors), 1) 

        self.assertIn("does not match", errors[0].message) 

        self.assertFalse(employees["E1"].is_root) 

 

    def test_self_management_produces_error(self): 

        rows = [_row(2, "E1", "e1@example.com", manager_id="E1")] 

        employees, errors, _counts, _cyclic = build_hierarchy(rows) 

        self.assertEqual(len(errors), 1) 

        self.assertIn("own manager", errors[0].message) 

 

    def test_employee_with_manager_error_is_not_root_and_has_no_relationship(self): 

        rows = [_row(2, "E1", "e1@example.com", manager_id="GHOST")] 

        employees, _errors, counts, _cyclic = build_hierarchy(rows) 

        emp = employees["E1"] 

        self.assertFalse(emp.is_root) 

        self.assertIsNone(emp.resolved_manager_id) 

        self.assertEqual(counts, {}) 

 

    def test_simple_three_node_cycle_is_detected(self): 

        rows = [ 

            _row(2, "A", "a@example.com", manager_id="B"), 

            _row(3, "B", "b@example.com", manager_id="C"), 

            _row(4, "C", "c@example.com", manager_id="A"), 

        ] 

        _employees, _errors, _counts, cyclic = build_hierarchy(rows) 

        self.assertEqual(cyclic, {"A", "B", "C"}) 

 

    def test_employee_reporting_into_a_cycle_is_not_itself_cyclic(self): 

        # D reports to A, but A/B/C form a cycle. D should NOT be marked cyclic. 

        rows = [ 

            _row(2, "A", "a@example.com", manager_id="B"), 

            _row(3, "B", "b@example.com", manager_id="C"), 

            _row(4, "C", "c@example.com", manager_id="A"), 

            _row(5, "D", "d@example.com", manager_id="A"), 

        ] 

        employees, _errors, _counts, cyclic = build_hierarchy(rows) 

        self.assertEqual(cyclic, {"A", "B", "C"}) 

        self.assertFalse(employees["D"].is_cyclic) 

 

    def test_long_chain_is_not_mistaken_for_a_cycle(self): 

        rows = [ 

            _row(2, "A", "a@example.com"),  # root 

            _row(3, "B", "b@example.com", manager_id="A"), 

            _row(4, "C", "c@example.com", manager_id="B"), 

            _row(5, "D", "d@example.com", manager_id="C"), 

        ] 

        _employees, _errors, _counts, cyclic = build_hierarchy(rows) 

        self.assertEqual(cyclic, set()) 

 

    def test_manager_error_edge_does_not_participate_in_cycle_detection(self): 

        # E1 -> GHOST (missing manager, so no edge is created at all) 

        rows = [_row(2, "E1", "e1@example.com", manager_id="GHOST")] 

        _employees, _errors, _counts, cyclic = build_hierarchy(rows) 

        self.assertEqual(cyclic, set()) 

 

 

if __name__ == "__main__": 

    unittest.main() 

 

 