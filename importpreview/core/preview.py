""" 

Top-level orchestration: parse -> validate identities -> build hierarchy, 

then shape the results into the summary the UI (and tests) need. 

""" 

 

from dataclasses import dataclass, field 

from typing import Dict, List 

 

from .hierarchy import AcceptedEmployee, build_hierarchy 

from .parsing import MalformedCSVError, RowError, parse_csv  # noqa: F401 (re-exported) 

from .validation import validate_identities 

 

 

@dataclass 

class ManagerSummaryEntry: 

    employee_id: str 

    employee_name: str 

    direct_report_count: int 

 

 

@dataclass 

class PreviewResult: 

    total_rows: int 

    accepted_count: int 

    errors: List[RowError] = field(default_factory=list) 

    roots: List[AcceptedEmployee] = field(default_factory=list) 

    manager_summary: List[ManagerSummaryEntry] = field(default_factory=list) 

    cyclic_employees: List[AcceptedEmployee] = field(default_factory=list) 

    employees: Dict[str, AcceptedEmployee] = field(default_factory=dict) 

 

 

# Runs the full import preview pipeline (parse -> validate -> build hierarchy) and aggregates the results.
def run_preview(file_obj) -> PreviewResult: 
    """ 
    Run the full read-only import preview pipeline against an uploaded 
    file-like object. Raises MalformedCSVError for unreadable uploads; 
    every other problem is returned as a row-level error in the result. 
    """ 
    # Step 1: Parse the file to get raw rows and structural errors
    rows, structural_errors = parse_csv(file_obj) 

    # Step 2: Validate identities to get accepted rows and missing/duplicate errors
    accepted_rows, identity_errors = validate_identities(rows) 

    # Step 3: Build the hierarchy tree, counting direct reports and detecting circular loops
    employees, manager_errors, manager_counts, _cyclic_ids = build_hierarchy(accepted_rows) 

    # Step 4: Combine all errors from parsing, identity validation, and manager resolution, sorting by row number
    all_errors = structural_errors + identity_errors + manager_errors 
    all_errors.sort(key=lambda e: e.row_number) 

    # Step 5: Gather and sort root employees (those without a manager) by name
    roots = sorted( 
        (emp for emp in employees.values() if emp.is_root), 
        key=lambda e: e.employee_name.lower(), 
    ) 

    # Step 6: Create manager summary list containing direct report counts, sorted descending by count, then name
    manager_summary = sorted( 
        ( 
            ManagerSummaryEntry( 
                employee_id=emp_id, 
                employee_name=employees[emp_id].employee_name, 
                direct_report_count=count, 
            ) 
            for emp_id, count in manager_counts.items() 
            if emp_id in employees 
        ), 
        key=lambda m: (-m.direct_report_count, m.employee_name.lower()), 
    ) 

    # Step 7: Filter and sort employees identified as part of circular loops by name
    cyclic_employees = sorted( 
        (emp for emp in employees.values() if emp.is_cyclic), 
        key=lambda e: e.employee_name.lower(), 
    ) 

    # Step 8: Return the aggregated result object containing all preview metrics
    return PreviewResult( 
        total_rows=len(rows), 
        accepted_count=len(accepted_rows), 
        errors=all_errors, 
        roots=roots, 
        manager_summary=manager_summary, 
        cyclic_employees=cyclic_employees, 
        employees=employees, 
    ) 

 

 