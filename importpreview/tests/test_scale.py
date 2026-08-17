""" 

Sanity check that the pipeline stays linear-time in practice for files 

approaching the ~100,000 row scale mentioned in the exercise. This is a 

smoke test for correctness at scale, not a strict benchmark/CI gate. 

""" 

 

import io 

import time 

import unittest 

 

from importpreview.core.preview import run_preview 

 

 

def _build_large_csv(n_employees: int) -> bytes: 

    lines = ["employee_id,employee_name,email,manager_id,manager_email,department"] 

    lines.append("E0,Root Person,e0@example.com,,,Exec") 

    for i in range(1, n_employees): 

        manager_id = f"E{(i - 1) // 5}"  # shallow-ish tree, ~5 reports per manager 

        lines.append(f"E{i},Person {i},e{i}@example.com,{manager_id},,Eng") 

    return ("\n".join(lines) + "\n").encode("utf-8") 

 

 

class ScaleTests(unittest.TestCase): 

    def test_100k_rows_completes_quickly_and_is_consistent(self): 

        n = 100_000 

        csv_bytes = _build_large_csv(n) 

 

        start = time.perf_counter() 

        result = run_preview(io.BytesIO(csv_bytes)) 

        elapsed = time.perf_counter() - start 

 

        self.assertEqual(result.total_rows, n) 

        self.assertEqual(result.accepted_count, n) 

        self.assertEqual(result.errors, []) 

        self.assertEqual(len(result.roots), 1) 

        self.assertEqual(result.cyclic_employees, []) 

        # Generous ceiling for a sandboxed test environment; the point is 

        # confirming near-linear behavior, not pinning an exact number. 

        self.assertLess(elapsed, 15.0, f"took {elapsed:.2f}s, expected roughly-linear performance") 

 

 

if __name__ == "__main__": 

    unittest.main() 

 

 