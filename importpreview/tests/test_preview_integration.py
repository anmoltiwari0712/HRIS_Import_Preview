""" 

End-to-end check of the full pipeline (parse -> validate -> hierarchy) 

against the exact sample data from the exercise document. Values below 

were hand-verified against that dataset: 

 

- 25 data rows total. 

- DIV-1600 (Casey Bell) references manager_id DIV-9999, which doesn't 

  exist -> 1 "manager not found" error. 

- DIV-1601 (Riley Cooper) has manager_id DIV-1100 (Priya Shah) and 

  manager_email demo.mateo.rivera@dummy.com (Mateo Rivera) - two 

  different people -> 1 "conflicting manager" error. 

- DIV-1001 (Avery Morgan) is the only row with both manager fields 

  blank -> the single root. 

- DIV-1702 (Alex Romero) -> DIV-1703 (Taylor Brooks) -> DIV-1701 

  (Morgan Ellis) -> back to DIV-1702 forms a 3-employee reporting cycle. 

""" 

 

import os 

import unittest 

 

from importpreview.core.preview import run_preview 

 

FIXTURE_PATH = os.path.join(os.path.dirname(__file__), "fixtures", "sample_from_exercise.csv") 

 

 

class PreviewIntegrationTests(unittest.TestCase): 

    def setUp(self): 

        with open(FIXTURE_PATH, "rb") as fh: 

            self.result = run_preview(fh) 

 

    def test_total_and_accepted_counts(self): 

        self.assertEqual(self.result.total_rows, 25) 

        self.assertEqual(self.result.accepted_count, 25)  # no identity errors in this sample 

 

    def test_manager_not_found_and_conflict_errors_detected(self): 

        messages = [e.message for e in self.result.errors] 

        self.assertEqual(len(self.result.errors), 2) 

        self.assertTrue(any("DIV-9999" in m for m in messages)) 

        self.assertTrue(any("identify different employees" in m for m in messages)) 

 

    def test_single_root(self): 

        self.assertEqual(len(self.result.roots), 1) 

        self.assertEqual(self.result.roots[0].employee_id, "DIV-1001") 

 

    def test_three_node_cycle_detected(self): 

        cyclic_ids = {e.employee_id for e in self.result.cyclic_employees} 

        self.assertEqual(cyclic_ids, {"DIV-1701", "DIV-1702", "DIV-1703"}) 

 

    def test_manager_summary_includes_expected_manager(self): 

        # DIV-1001 (Avery Morgan) manages several people in this sample. 

        summary_by_id = {m.employee_id: m.direct_report_count for m in self.result.manager_summary} 

        self.assertIn("DIV-1001", summary_by_id) 

        self.assertGreaterEqual(summary_by_id["DIV-1001"], 3) 

 

 

if __name__ == "__main__": 

    unittest.main() 

 

 