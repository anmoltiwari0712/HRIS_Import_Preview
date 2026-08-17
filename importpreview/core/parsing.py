""" 

CSV reading and value normalization. 

 

Deliberately has no Django imports, so it can be unit tested directly 

against plain file-like objects without going through a view or a browser. 

""" 

 

import csv 

import io 

from dataclasses import dataclass 

from typing import Dict, List, Optional, Tuple 

 

REQUIRED_HEADERS = { 

    "employee_id", 

    "employee_name", 

    "email", 

    "manager_id", 

    "manager_email", 

    "department", 

} 

 

 

class MalformedCSVError(Exception): 

    """Raised when the upload can't be read as the expected CSV at all.""" 

 

 

@dataclass 

class RowError: 

    row_number: int 

    message: str 

 

 

@dataclass 

class RawRow: 

    """A single data row after trimming/case normalization, before any 

    identity or manager validation has been applied.""" 

 

    row_number: int 

    employee_id: str 

    employee_name: str 

    email: str 

    manager_id: str 

    manager_email: str 

    department: str 

 

 

# Normalizes cell values by stripping surrounding whitespace.
def _norm(value: Optional[str]) -> str:
    return (value or "").strip()


# Decodes the uploaded file content, handling UTF-8 with or without a byte-order mark (BOM).
def _decode(raw) -> str:
    if isinstance(raw, bytes):
        try:
            return raw.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise MalformedCSVError(f"File is not valid UTF-8 text: {exc}") from exc
    # Already text (e.g. tests passing a str / io.StringIO)
    return raw.lstrip("\ufeff") if raw else raw


# Reads the CSV file, normalizes fields (lowercase email, strip spacing), and ignores empty lines.
def parse_csv(file_obj) -> Tuple[List[RawRow], List[RowError]]:
    """
    Parse an uploaded CSV file-like object into normalized RawRow records. 

 

    Returns (rows, errors). Errors returned here are row-level read 

    failures. Structural problems (missing headers, unreadable/empty file, 

    bad encoding) are raised as MalformedCSVError instead, since there's no 

    useful partial result to show in those cases. 

    """ 
    # Step 1: Read the raw file content from the upload stream
    try: 
        raw = file_obj.read() 
    except Exception as exc: 
        raise MalformedCSVError(f"Could not read the uploaded file: {exc}") from exc 

    # Step 2: Decode bytes to text (handles UTF-8 and Excel BOM)
    text = _decode(raw) 

    # Step 3: Validate that the file is not completely blank
    if not text or not text.strip(): 
        raise MalformedCSVError("The uploaded file is empty.") 

    # Step 4: Parse the text data using the standard CSV dictionary reader
    try: 
        reader = csv.DictReader(io.StringIO(text)) 
        fieldnames = reader.fieldnames 
    except csv.Error as exc: 
        raise MalformedCSVError(f"Could not parse the file as CSV: {exc}") from exc 

    # Step 5: Check that the file actually contains header columns
    if not fieldnames: 
        raise MalformedCSVError("The file has no header row.") 

    # Step 6: Map headers to lowercased keys so lookup is case-insensitive
    header_map: Dict[str, str] = {} 
    for name in fieldnames: 
        if name is None: 
            continue 
        header_map[name.strip().lower()] = name 

    # Step 7: Verify all required columns exist in the uploaded file
    missing = REQUIRED_HEADERS - set(header_map.keys()) 
    if missing: 
        raise MalformedCSVError( 
            "Missing required column(s): " + ", ".join(sorted(missing)) 
        ) 

    rows: List[RawRow] = [] 
    errors: List[RowError] = [] 
    row_number = 1  # the header itself is row 1; first data row is row 2 

    # Step 8: Loop through and extract values row-by-row
    try: 
        for record in reader: 
            row_number += 1 
            if record is None: 
                continue 
            
            # Extract and normalize values from each column
            try: 
                employee_id = _norm(record.get(header_map["employee_id"])) 
                employee_name = _norm(record.get(header_map["employee_name"])) 
                email = _norm(record.get(header_map["email"])).lower() 
                manager_id = _norm(record.get(header_map["manager_id"])) 
                manager_email = _norm(record.get(header_map["manager_email"])).lower() 
                department = _norm(record.get(header_map["department"])) 
            except Exception as exc:  # pragma: no cover - defensive 
                errors.append(RowError(row_number, f"Could not read row: {exc}")) 
                continue 

 

            # BUG RESOLVED: Skip row if all parsed fields are completely empty.
            # This handles blank lines in the CSV file (such as at the end of the file)
            # so they aren't processed as invalid records with missing names/emails.
            if not any([employee_id, employee_name, email, manager_id, manager_email, department]):
                continue 

 

            rows.append( 

                RawRow( 

                    row_number=row_number, 

                    employee_id=employee_id, 

                    employee_name=employee_name, 

                    email=email, 

                    manager_id=manager_id, 

                    manager_email=manager_email, 

                    department=department, 

                ) 

            ) 

    except csv.Error as exc: 

        raise MalformedCSVError(f"Could not parse the file as CSV: {exc}") from exc 

 

    return rows, errors 

 

 