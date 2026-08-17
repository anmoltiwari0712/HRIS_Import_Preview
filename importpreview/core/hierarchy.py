""" 

Manager resolution, root detection, direct-report counts, and reporting- 

cycle detection. 

 

Cycle detection note: every employee has at most one outgoing edge (to 

their resolved manager), so the manager graph is a "functional graph" 

rather than a general directed graph. That lets us find all cycles with a 

single linear walk per unvisited node using a three-color scheme, in O(n) 

time and O(n) space overall, with no recursion - safe for ~100k rows. 

""" 

 

from dataclasses import dataclass 

from typing import Dict, Iterable, List, Optional, Set, Tuple 

 

from .parsing import RawRow, RowError 

 

 

@dataclass 

class AcceptedEmployee: 

    row_number: int 

    employee_id: str 

    employee_name: str 

    email: str 

    manager_id: str 

    manager_email: str 

    department: str 

    resolved_manager_id: Optional[str] = None 

    is_root: bool = False 

    is_cyclic: bool = False 

 

 

# Resolves managers, flags roots, counts direct reports, and detects cycles.
def build_hierarchy( 
    accepted_rows: List[RawRow], 
) -> Tuple[Dict[str, AcceptedEmployee], List[RowError], Dict[str, int], Set[str]]: 
    # Step 1: Create lookup dicts by ID and by Email for O(1) manager resolution
    by_id: Dict[str, RawRow] = {row.employee_id: row for row in accepted_rows} 
    by_email: Dict[str, RawRow] = {row.email: row for row in accepted_rows} 

    # Step 2: Initialize employee dataclasses for all accepted rows
    employees: Dict[str, AcceptedEmployee] = { 
        row.employee_id: AcceptedEmployee( 
            row_number=row.row_number, 
            employee_id=row.employee_id, 
            employee_name=row.employee_name, 
            email=row.email, 
            manager_id=row.manager_id, 
            manager_email=row.manager_email, 
            department=row.department, 
        ) 
        for row in accepted_rows 
    } 

    errors: List[RowError] = [] 
    manager_edge: Dict[str, str] = {} 

    # Step 3: Loop through each row to resolve manager relationships
    for row in accepted_rows: 
        emp = employees[row.employee_id] 
        has_id = bool(row.manager_id) 
        has_email = bool(row.manager_email) 

        # A. If both manager fields are empty, this employee is a root
        if not has_id and not has_email: 
            emp.is_root = True 
            continue 

        # B. Perform lookups in our ID and Email maps
        manager_by_id = by_id.get(row.manager_id) if has_id else None 
        manager_by_email = by_email.get(row.manager_email) if has_email else None 

        # C. Handle lookup errors where specified manager does not exist
        if has_id and manager_by_id is None: 
            errors.append( 
                RowError( 
                    row.row_number, 
                    f"manager_id '{row.manager_id}' does not match any accepted employee.", 
                ) 
            ) 
            continue 
        if has_email and manager_by_email is None: 
            errors.append( 
                RowError( 
                    row.row_number, 
                    f"manager_email '{row.manager_email}' does not match any accepted employee.", 
                ) 
            ) 
            continue 

        # D. Resolve and check consistency if both ID and email were provided
        if has_id and has_email: 
            if manager_by_id.employee_id != manager_by_email.employee_id: 
                errors.append( 
                    RowError( 
                        row.row_number, 
                        f"manager_id '{row.manager_id}' and manager_email " 
                        f"'{row.manager_email}' identify different employees.", 
                    ) 
                ) 
                continue 
            resolved_manager = manager_by_id 
        elif has_id: 
            resolved_manager = manager_by_id 
        else: 
            resolved_manager = manager_by_email 

        # E. Verify that employees cannot manage themselves
        if resolved_manager.employee_id == emp.employee_id: 
            errors.append(RowError(row.row_number, "Employee is listed as their own manager.")) 
            continue 

        # F. Link the employee to the manager
        emp.resolved_manager_id = resolved_manager.employee_id 
        manager_edge[emp.employee_id] = resolved_manager.employee_id 

    # Step 4: Count direct reports for each resolved manager
    manager_counts: Dict[str, int] = {} 
    for manager_id in manager_edge.values(): 
        manager_counts[manager_id] = manager_counts.get(manager_id, 0) + 1 

    # Step 5: Run cycle detection and flag cyclic employees
    cyclic_ids = _find_cycles(employees.keys(), manager_edge) 
    for emp_id in cyclic_ids: 
        employees[emp_id].is_cyclic = True 

    return employees, errors, manager_counts, cyclic_ids 

 

 

def _find_cycles(all_ids: Iterable[str], manager_edge: Dict[str, str]) -> Set[str]:
    # Three-color graph traversal (DFS) cycle detection:
    # - WHITE (0): Unvisited node.
    # - GRAY (1): Active in current path (being visited).
    # - BLACK (2): Fully evaluated (known to have no cycles).
    WHITE, GRAY, BLACK = 0, 1, 2
    color: Dict[str, int] = {}
    cyclic: Set[str] = set()

    for start in all_ids:
        # If this employee was already visited, skip to save work - O(N) linear time overall
        if color.get(start, WHITE) != WHITE:
            continue

        path: List[str] = []
        position: Dict[str, int] = {}
        node = start

        # Walk up the chain of managers as long as they are unvisited
        while node is not None and color.get(node, WHITE) == WHITE:
            color[node] = GRAY  # Mark active in current path
            position[node] = len(path)
            path.append(node)
            node = manager_edge.get(node)

        # If we hit a node that is currently GRAY, we found a reporting loop!
        if node is not None and color.get(node) == GRAY:
            # Extract only the actual loop members (from where the loop starts to the end of the path)
            for cycle_member in path[position[node]:]:
                cyclic.add(cycle_member)

        # Mark all visited nodes in this path as BLACK (fully processed) so we don't process them again
        for visited_node in path:
            color[visited_node] = BLACK

    return cyclic 

 

 