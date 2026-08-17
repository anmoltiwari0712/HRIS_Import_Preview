
""" 

Employee identity validation: employee_id and email are required and must 

each be unique (after normalization). Any row that fails is excluded from 

manager lookup and hierarchy analysis, per the CSV contract. 

""" 

 

from collections import defaultdict 

from typing import Dict, List, Tuple 

 

from .parsing import RawRow, RowError 

 

 

# Validates that employee IDs and emails are present and unique, marking duplicates as invalid.
def validate_identities(rows: List[RawRow]) -> Tuple[List[RawRow], List[RowError]]: 
    errors: List[RowError] = [] 
    invalid_rows = set() 

    # Step 1: Check for missing required fields (ID and Email) on each row
    for row in rows: 
        if not row.employee_id: 
            errors.append(RowError(row.row_number, "Missing employee_id.")) 
            invalid_rows.add(row.row_number) 
        if not row.email: 
            errors.append(RowError(row.row_number, "Missing email.")) 
            invalid_rows.add(row.row_number) 

    id_rows: Dict[str, List[RawRow]] = defaultdict(list) 
    email_rows: Dict[str, List[RawRow]] = defaultdict(list) 

    # Step 2: Group rows by ID and by Email to find duplicates
    for row in rows: 
        if row.row_number in invalid_rows: 
            continue 
        id_rows[row.employee_id].append(row) 
        email_rows[row.email].append(row) 

    # Step 3: Flag duplicates for employee_id and invalidate all matching rows
    for employee_id, dupes in id_rows.items(): 
        if len(dupes) <= 1: 
            continue 
        row_numbers = sorted(r.row_number for r in dupes) 
        for row in dupes: 
            others = [n for n in row_numbers if n != row.row_number] 
            errors.append( 
                RowError( 
                    row.row_number, 
                    f"Duplicate employee_id '{employee_id}' (also on row(s) {others}).", 
                ) 
            ) 
            invalid_rows.add(row.row_number) 

    # Step 4: Flag duplicates for email and invalidate all matching rows
    for email, dupes in email_rows.items(): 
        if len(dupes) <= 1: 
            continue 
        row_numbers = sorted(r.row_number for r in dupes) 
        for row in dupes: 
            others = [n for n in row_numbers if n != row.row_number] 
            errors.append( 
                RowError( 
                    row.row_number, 
                    f"Duplicate email '{email}' (also on row(s) {others}).", 
                ) 
            ) 
            invalid_rows.add(row.row_number) 

    # Step 5: Filter out all invalid rows and return the accepted rows and error logs
    accepted_rows = [row for row in rows if row.row_number not in invalid_rows] 
    return accepted_rows, errors 

 

 