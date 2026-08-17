import io 

import unittest 

 

from importpreview.core.parsing import MalformedCSVError, parse_csv 

 

HEADER = "employee_id,employee_name,email,manager_id,manager_email,department\n" 

 

 

def _file(text: str, encoding="utf-8"): 

    return io.BytesIO(text.encode(encoding)) 

 

 

class ParseCsvTests(unittest.TestCase): 

    def test_trims_whitespace_and_lowercases_emails(self): 

        text = HEADER + "  E1 , Ann Lee ,  ANN@Example.com ,,  MGR@Example.com ,  Eng \n" 

        rows, errors = parse_csv(_file(text)) 

        self.assertEqual(errors, []) 

        self.assertEqual(len(rows), 1) 

        row = rows[0] 

        self.assertEqual(row.employee_id, "E1")  # case preserved 

        self.assertEqual(row.employee_name, "Ann Lee") 

        self.assertEqual(row.email, "ann@example.com") 

        self.assertEqual(row.manager_email, "mgr@example.com") 

        self.assertEqual(row.department, "Eng") 

 

    def test_handles_utf8_bom(self): 

        text = "\ufeff" + HEADER + "E1,Ann,ann@example.com,,,Eng\n" 

        rows, errors = parse_csv(_file(text)) 

        self.assertEqual(errors, []) 

        self.assertEqual(len(rows), 1) 

        self.assertEqual(rows[0].employee_id, "E1") 

 

    def test_quoted_name_with_comma_is_parsed_correctly(self): 

        text = HEADER + '"E1","Lee, Ann",ann@example.com,,,Eng\n' 

        rows, _errors = parse_csv(_file(text)) 

        self.assertEqual(rows[0].employee_name, "Lee, Ann") 

 

    def test_row_numbers_account_for_header(self): 

        text = HEADER + "E1,Ann,ann@example.com,,,Eng\nE2,Bo,bo@example.com,,,Eng\n" 

        rows, _errors = parse_csv(_file(text)) 

        self.assertEqual(rows[0].row_number, 2) 

        self.assertEqual(rows[1].row_number, 3) 

 

    def test_missing_required_header_raises(self): 

        text = "employee_id,employee_name,email,manager_id,department\nE1,Ann,a@x.com,,Eng\n" 

        with self.assertRaises(MalformedCSVError): 

            parse_csv(_file(text)) 

 

    def test_empty_file_raises(self): 

        with self.assertRaises(MalformedCSVError): 

            parse_csv(io.BytesIO(b"")) 

 

    def test_headers_in_any_order_are_accepted(self): 

        text = ( 

            "department,email,employee_id,manager_email,manager_id,employee_name\n" 

            "Eng,ann@example.com,E1,,,Ann\n" 

        ) 

        rows, errors = parse_csv(_file(text)) 

        self.assertEqual(errors, []) 

        self.assertEqual(rows[0].employee_id, "E1") 

        self.assertEqual(rows[0].employee_name, "Ann") 

 

 

if __name__ == "__main__": 

    unittest.main() 

 

 