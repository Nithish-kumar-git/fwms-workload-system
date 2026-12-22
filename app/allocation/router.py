"""
FastAPI router for allocation endpoints.
Spec reference: final_system_specification.md Section 2 (Category B)

Endpoints:
  POST /api/allocation/run      Allocate one semester (coordinator only)
  POST /api/allocation/run-all  Allocate every open semester (coordinator only)
"""
from pydantic import BaseModel
from fastapi import APIRouter, Depends, HTTPException
import logging

from app.auth.dependencies import get_current_coordinator_id
from app.allocation.schemas import (
    AllocationRunResponse,
    AllocationRecord,
    UnallocatedRecord,
    FacultyWorkloadSummary,
)
from app.allocation import service as allocation_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/allocation", tags=["allocation"])


class AllocationScope(BaseModel):
    academic_year: str | None = None
    semester_id: int | None = None  # NEW: semester_id (1-6)
    program_id: int | None = None  # Refused: a run always covers the whole semester
    replace_existing: bool = False  # Must be true to replace stored allocations

@router.post("/run", response_model=AllocationRunResponse)
async def run_allocation(
    coordinator_id: int = Depends(get_current_coordinator_id),
    scope: AllocationScope | None = None,
):
    """
    Run the automatic allocation engine for ALL SEMESTERS in the active cycle.
    
    UPDATED: Multi-semester allocation.
    - Accepts either semester_id OR (academic_year + semester_type)
    - If semester_id provided, allocates ONLY that semester
    - If only academic_year provided, allocates the semester of the active cycle
    
    Coordinator-only endpoint. Processes all faculty preferences,
    enforces workload/shift/multi-section constraints, and assigns
    subjects to faculty. Unallocated subjects are assigned to
    lowest-load compatible faculty in the final pass.
    
    If the semester already has allocations, the response is HTTP 409 and nothing
    changes, unless replace_existing is true. Replacing them also removes manual
    overrides. Other semesters are never changed.
    """
    if scope is None:
        scope = AllocationScope()
    
    # Resolve semester_id if not provided
    resolved_semester_ids = []
    
    if scope.semester_id:
        # Single semester allocation
        resolved_semester_ids = [scope.semester_id]
    elif scope.academic_year:
        # Allocate the semester from the active cycle
        from app.admin.cycle_service_new import get_active_cycle
        
        # Get active cycle to validate
        active_cycle = get_active_cycle()
        if active_cycle is None:
            raise HTTPException(
                status_code=400,
                detail="No active academic cycle found"
            )
        
        # Verify provided academic_year matches active cycle
        if scope.academic_year != active_cycle["academic_year"]:
            raise HTTPException(
                status_code=400,
                detail=f"Provided year ({scope.academic_year}) does not match active cycle ({active_cycle['academic_year']})"
            )
        
        # Use the semester_id from active cycle
        resolved_semester_ids = [active_cycle["semester_id"]]
        
        logger.info(f"Resolved semester {active_cycle['semester_id']} from active cycle")
    else:
        raise HTTPException(
            status_code=400,
            detail="Must provide either semester_id OR academic_year"
        )
    
    # ================================================================
    # RUN ALLOCATION FOR ALL RESOLVED SEMESTERS
    # ================================================================
    all_allocations = []
    all_unallocated = []
    total_subjects = 0
    total_assigned = 0
    total_unassigned = 0
    
    for sem_id in resolved_semester_ids:
        try:
            result = allocation_service.run_allocation(
                academic_year=scope.academic_year,
                semester_type=None,  # No longer used
                academic_cycle_id=None,  # No longer used
                program_id=scope.program_id,
                semester_id=sem_id,
                replace_existing=scope.replace_existing
            )
        except Exception as e:
            logger.error(f"Allocation engine failed for semester {sem_id}: {e}", exc_info=True)
            raise HTTPException(
                status_code=500,
                detail=f"Allocation engine error for semester {sem_id}: {str(e)}"
            )
        
        if not result["success"]:
            raise HTTPException(
                status_code=409 if result.get("existing_allocations") else 400,
                detail=result["message"],
            )
        
        # Aggregate results
        all_allocations.extend(result["allocations"])
        all_unallocated.extend(result["unallocated"])
        total_subjects += result["subjects_total"]
        total_assigned += result["subjects_assigned"]
        total_unassigned += result["subjects_unassigned"]
    
    # Get final workload summary (computed across all allocated semesters)
    # Use the last result's workload_summary since it's computed from ALL allocations
    wl_summaries = [FacultyWorkloadSummary(**w) for w in result["workload_summary"]]
    
    # Convert dicts to Pydantic models
    alloc_records = [AllocationRecord(**a) for a in all_allocations]
    unalloc_records = [UnallocatedRecord(**u) for u in all_unallocated]
    
    # Calculate faculty stats from workload summary
    overloaded = sum(1 for w in wl_summaries if w.status == "OVERLOADED")
    underloaded = sum(1 for w in wl_summaries if w.status == "UNDERLOADED")
    balanced = sum(1 for w in wl_summaries if w.status == "BALANCED")
    
    return AllocationRunResponse(
        success=True,
        message=f"Allocation complete for {len(resolved_semester_ids)} semester(s): {total_assigned} assigned, {total_unassigned} unassigned",
        semester_id=resolved_semester_ids[0] if len(resolved_semester_ids) == 1 else None,
        semester_label=None,  # Multiple semesters, no single label
        subjects_total=total_subjects,
        subjects_assigned=total_assigned,
        subjects_unassigned=total_unassigned,
        faculty_overloaded=overloaded,
        faculty_underloaded=underloaded,
        faculty_balanced=balanced,
        allocations=alloc_records,
        unallocated=unalloc_records,
        workload_summary=wl_summaries,
    )


@router.post("/run-all")
async def run_all_open_semesters(
    coordinator_id: int = Depends(get_current_coordinator_id),
):
    """
    Run allocation for every cycle with status='OPEN', one after another.

    Stored allocations are never replaced here: an open semester that already has
    some is reported as failed. Each semester is saved on its own, so one failure
    does not undo the others. success is true only when every open semester was allocated; "results" says
    what happened to each. If none could be allocated, the response is HTTP 400.
    """
    from app.db.session import get_transaction
    from sqlalchemy import text
    
    with get_transaction() as session:
        open_cycles = session.execute(
            text("""
                SELECT c.id, c.semester_id, sem.label, ay.name AS academic_year
                FROM cycle c
                JOIN academic_year ay ON ay.id = c.academic_year_id
                JOIN semester sem ON sem.id = c.semester_id
                WHERE c.status = 'OPEN'
                ORDER BY ay.name, c.semester_id
            """)
        ).fetchall()
    
    if not open_cycles:
        raise HTTPException(
            status_code=400,
            detail="No open cycles found. Please open cycles first."
        )
    
    logger.info(f"Running allocation for {len(open_cycles)} open cycles")
    
    results = []
    total_assigned = 0
    total_unassigned = 0
    
    for cycle_row in open_cycles:
        try:
            result = allocation_service.run_allocation(
                academic_year=cycle_row.academic_year,
                academic_cycle_id=cycle_row.id,
                semester_id=cycle_row.semester_id
            )
        except Exception as e:
            logger.error(f"Failed to allocate semester {cycle_row.semester_id}: {e}", exc_info=True)
            result = {
                "success": False,
                "message": "Allocation stopped because of a server error.",
                "subjects_assigned": 0,
                "subjects_unassigned": 0,
            }
        
        entry = {
            "semester_id": cycle_row.semester_id,
            "semester_label": cycle_row.label,
            "academic_year": cycle_row.academic_year,
            "status": "success" if result["success"] else "failed",
            "assigned": result["subjects_assigned"],
            "unassigned": result["subjects_unassigned"],
        }
        if not result["success"]:
            entry["error"] = result["message"]
        results.append(entry)
        
        total_assigned += result["subjects_assigned"]
        total_unassigned += result["subjects_unassigned"]
    
    failed = [r for r in results if r["status"] == "failed"]
    reasons = "; ".join(f"Semester {r['semester_label']}: {r['error']}" for r in failed)
    
    if len(failed) == len(results):
        raise HTTPException(status_code=400, detail=f"No semester was allocated. {reasons}")
    
    message = (
        f"Allocated {len(results) - len(failed)} of {len(results)} open semesters: "
        f"{total_assigned} assigned, {total_unassigned} unassigned"
    )
    if failed:
        message += f". Not allocated: {reasons}"
    
    return {
        "success": not failed,
        "message": message,
        "semesters_processed": len(results) - len(failed),
        "semesters_failed": len(failed),
        "subjects_total": total_assigned + total_unassigned,
        "subjects_assigned": total_assigned,
        "subjects_unassigned": total_unassigned,
        "faculty_overloaded": 0,  # Not computed in run-all mode
        "faculty_underloaded": 0,
        "faculty_balanced": 0,
        "allocations": [],  # Not returned in run-all mode
        "unallocated": [],
        "results": results,
    }
