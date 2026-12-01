import uuid
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_async_db, get_current_user, require_organiser
from app.core.exceptions import PermissionDeniedError
from app.models.crew import CrewPayment
from app.models.user import User
from app.schemas.crew import (
    AvailabilityConfirmationRequest,
    CrewPaymentCreate,
    CrewPaymentRead,
    CrewPaymentTransactionCreate,
    CrewPaymentUpdate,
    EventCrewAssignmentCreate,
    EventCrewAssignmentRead,
    EventLocationCreate,
    EventLocationRead,
    EventLocationUpdate,
    EventManagementStaffCreate,
    EventManagementStaffRead,
    EventTeamCreate,
    EventTeamRead,
    EventTeamUpdate,
    TeamTypeCreate,
    TeamTypeRead,
    TeamTypeUpdate,
    WorkerAssignedEventSummary,
    WorkerCreate,
    WorkerEventDetailRead,
    WorkerRead,
    WorkerRegisterRequest,
    WorkerRegisterResponse,
    WorkerUpdate,
)
from app.schemas.response import APIResponse, PaginatedResponse
from app.services.crew_service import CrewService

router = APIRouter(tags=["Crew, Teams, Locations & Payments"])


def _to_payment_read(p: CrewPayment) -> CrewPaymentRead:
    read = CrewPaymentRead.model_validate(p)
    if "team" in p.__dict__ and p.__dict__["team"] is not None:
        read.team_name = p.__dict__["team"].team_name
    return read


# ==========================================
# 1. Team Types (Modifiable)
# ==========================================
@router.post(
    "/team-types",
    response_model=APIResponse[TeamTypeRead],
    status_code=status.HTTP_201_CREATED,
    summary="Create a modifiable team/event category (e.g. Candid Photography, Catering, Dance-2)",
)
async def create_team_type(
    payload: TeamTypeCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(require_organiser),
):
    tt = await CrewService.create_team_type(db, payload, current_user)
    return APIResponse(
        success=True,
        message="Team type created successfully",
        data=TeamTypeRead.model_validate(tt),
    )


@router.get(
    "/team-types",
    response_model=APIResponse[List[TeamTypeRead]],
    summary="List all team types",
)
async def list_team_types(
    include_inactive: bool = Query(False),
    db: AsyncSession = Depends(get_async_db),
):
    items = await CrewService.list_team_types(db, include_inactive=include_inactive)
    return APIResponse(
        success=True,
        message=f"Retrieved {len(items)} team type(s)",
        data=[TeamTypeRead.model_validate(i) for i in items],
    )


@router.patch(
    "/team-types/{team_type_id}",
    response_model=APIResponse[TeamTypeRead],
    summary="Modify an existing team type",
)
async def update_team_type(
    team_type_id: uuid.UUID,
    payload: TeamTypeUpdate,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(require_organiser),
):
    tt = await CrewService.update_team_type(db, team_type_id, payload)
    return APIResponse(
        success=True,
        message="Team type updated successfully",
        data=TeamTypeRead.model_validate(tt),
    )


@router.delete(
    "/team-types/{team_type_id}",
    response_model=APIResponse[None],
    summary="Delete or deactivate a team type",
)
async def delete_team_type(
    team_type_id: uuid.UUID,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(require_organiser),
):
    await CrewService.delete_team_type(db, team_type_id)
    return APIResponse(
        success=True,
        message="Team type removed successfully",
        data=None,
    )


# ==========================================
# 2. Workers (Individuals with mobile, email, address)
# ==========================================
@router.post(
    "/workers",
    response_model=APIResponse[WorkerRead],
    status_code=status.HTTP_201_CREATED,
    summary="Create an individual worker profile",
)
async def create_worker(
    payload: WorkerCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(require_organiser),
):
    worker = await CrewService.create_worker(db, payload, current_user)
    return APIResponse(
        success=True,
        message="Worker created successfully",
        data=WorkerRead.model_validate(worker),
    )


@router.get(
    "/workers",
    response_model=PaginatedResponse[WorkerRead],
    summary="List all workers with search and pagination (Organiser/Admin only)",
)
async def list_workers(
    search: Optional[str] = Query(None, description="Search by name, mobile, or email"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(require_organiser),
):
    items, total = await CrewService.list_workers(db, search=search, page=page, page_size=page_size)
    total_pages = (total + page_size - 1) // page_size if total > 0 else 1
    return PaginatedResponse(
        success=True,
        items=[WorkerRead.model_validate(w) for w in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        has_next=page < total_pages,
        has_prev=page > 1,
    )


@router.post(
    "/workers/register",
    response_model=APIResponse[WorkerRegisterResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Register as a worker and obtain access tokens",
)
async def register_worker(
    payload: WorkerRegisterRequest,
    db: AsyncSession = Depends(get_async_db),
):
    res = await CrewService.register_worker(db, payload)
    return APIResponse(
        success=True,
        message="Worker registered successfully",
        data=res,
    )


@router.get(
    "/workers/me",
    response_model=APIResponse[WorkerRead],
    summary="Get profile of the currently logged-in registered worker",
)
async def get_my_worker_profile(
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    worker = await CrewService.get_worker_for_user(db, current_user)
    return APIResponse(
        success=True,
        message="Worker profile retrieved",
        data=WorkerRead.model_validate(worker),
    )


@router.get(
    "/workers/me/events",
    response_model=PaginatedResponse[WorkerAssignedEventSummary],
    summary="List ONLY events assigned to the logged-in registered worker",
)
async def list_my_assigned_events(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    items, total = await CrewService.list_my_assigned_events(
        db, current_user, page=page, page_size=page_size
    )
    total_pages = (total + page_size - 1) // page_size if total > 0 else 1
    return PaginatedResponse(
        success=True,
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
        has_next=page < total_pages,
        has_prev=page > 1,
    )


@router.get(
    "/workers/me/events/{event_id}",
    response_model=APIResponse[WorkerEventDetailRead],
    summary="Get event details for an assigned event (registered workers only; 403 if not assigned)",
)
async def get_my_assigned_event_detail(
    event_id: str,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    detail = await CrewService.get_my_assigned_event_detail(db, event_id, current_user)
    return APIResponse(
        success=True,
        message="Assigned event details retrieved",
        data=detail,
    )


@router.get(
    "/workers/{worker_id}",
    response_model=APIResponse[WorkerRead],
    summary="Get individual worker details",
)
async def get_worker(
    worker_id: uuid.UUID,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    worker = await CrewService.get_worker(db, worker_id)
    return APIResponse(
        success=True,
        message="Worker details retrieved",
        data=WorkerRead.model_validate(worker),
    )


@router.patch(
    "/workers/{worker_id}",
    response_model=APIResponse[WorkerRead],
    summary="Update individual worker details",
)
async def update_worker(
    worker_id: uuid.UUID,
    payload: WorkerUpdate,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(require_organiser),
):
    worker = await CrewService.update_worker(db, worker_id, payload)
    return APIResponse(
        success=True,
        message="Worker updated successfully",
        data=WorkerRead.model_validate(worker),
    )


@router.get(
    "/workers/{worker_id}/history",
    response_model=APIResponse[List[EventCrewAssignmentRead]],
    summary="Get cross-event work history for an individual (e.g. photography in one event, catering in another)",
)
async def get_worker_history(
    worker_id: uuid.UUID,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in ("admin", "organiser"):
        me_worker = await CrewService.get_worker_for_user(db, current_user)
        if me_worker.id != worker_id:
            raise PermissionDeniedError("You can only view your own work history")
    history = await CrewService.get_worker_assignment_history(db, worker_id)
    return APIResponse(
        success=True,
        message=f"Retrieved {len(history)} assignment(s) across events",
        data=history,
    )


# ==========================================
# 3. Event Locations / Sub-Events
# ==========================================
@router.post(
    "/events/{event_id}/locations",
    response_model=APIResponse[EventLocationRead],
    status_code=status.HTTP_201_CREATED,
    summary="Add a sub-event location & schedule (e.g. Engagement, Haldi, Marriage, Reception)",
)
async def add_event_location(
    event_id: str,
    payload: EventLocationCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(require_organiser),
):
    loc = await CrewService.add_event_location(db, event_id, payload, current_user)
    return APIResponse(
        success=True,
        message="Event location added successfully",
        data=EventLocationRead.model_validate(loc),
    )


@router.get(
    "/events/{event_id}/locations",
    response_model=APIResponse[List[EventLocationRead]],
    summary="List all locations & schedules for an event (organisers & assigned workers only)",
)
async def list_event_locations(
    event_id: str,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    await CrewService.verify_event_crew_access(db, event_id, current_user)
    items = await CrewService.list_event_locations(db, event_id)
    return APIResponse(
        success=True,
        message=f"Retrieved {len(items)} location(s)",
        data=[EventLocationRead.model_validate(i) for i in items],
    )


@router.patch(
    "/events/{event_id}/locations/{location_id}",
    response_model=APIResponse[EventLocationRead],
    summary="Update an event location",
)
async def update_event_location(
    event_id: str,
    location_id: uuid.UUID,
    payload: EventLocationUpdate,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(require_organiser),
):
    loc = await CrewService.update_event_location(db, event_id, location_id, payload, current_user)
    return APIResponse(
        success=True,
        message="Event location updated successfully",
        data=EventLocationRead.model_validate(loc),
    )


@router.delete(
    "/events/{event_id}/locations/{location_id}",
    response_model=APIResponse[None],
    summary="Delete an event location",
)
async def delete_event_location(
    event_id: str,
    location_id: uuid.UUID,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(require_organiser),
):
    await CrewService.delete_event_location(db, event_id, location_id, current_user)
    return APIResponse(
        success=True,
        message="Event location deleted successfully",
        data=None,
    )


# ==========================================
# 4. Event Manager & Event Coordinators
# ==========================================
@router.post(
    "/events/{event_id}/management-staff",
    response_model=APIResponse[EventManagementStaffRead],
    status_code=status.HTTP_201_CREATED,
    summary="Assign an Event Manager or Event Coordinator to an event",
)
async def assign_management_staff(
    event_id: str,
    payload: EventManagementStaffCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(require_organiser),
):
    staff = await CrewService.assign_management_staff(db, event_id, payload, current_user)
    return APIResponse(
        success=True,
        message=f"Assigned {payload.role} to event",
        data=EventManagementStaffRead.model_validate(staff),
    )


@router.get(
    "/events/{event_id}/management-staff",
    response_model=APIResponse[List[EventManagementStaffRead]],
    summary="List Event Manager and Event Coordinators for an event (organisers & assigned workers only)",
)
async def list_management_staff(
    event_id: str,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    await CrewService.verify_event_crew_access(db, event_id, current_user)
    items = await CrewService.list_management_staff(db, event_id)
    return APIResponse(
        success=True,
        message=f"Retrieved {len(items)} management staff member(s)",
        data=[EventManagementStaffRead.model_validate(i) for i in items],
    )


@router.delete(
    "/events/{event_id}/management-staff/{staff_id}",
    response_model=APIResponse[None],
    summary="Remove Event Manager or Coordinator from event",
)
async def remove_management_staff(
    event_id: str,
    staff_id: uuid.UUID,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(require_organiser),
):
    await CrewService.remove_management_staff(db, event_id, staff_id, current_user)
    return APIResponse(
        success=True,
        message="Management staff removed successfully",
        data=None,
    )


# ==========================================
# 5. Event Teams (with Team Coordinator)
# ==========================================
@router.post(
    "/events/{event_id}/teams",
    response_model=APIResponse[EventTeamRead],
    status_code=status.HTTP_201_CREATED,
    summary="Create a team for an event with optional Team Coordinator",
)
async def create_event_team(
    event_id: str,
    payload: EventTeamCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(require_organiser),
):
    team = await CrewService.create_event_team(db, event_id, payload, current_user)
    return APIResponse(
        success=True,
        message="Event team created successfully",
        data=EventTeamRead.model_validate(team),
    )


@router.get(
    "/events/{event_id}/teams",
    response_model=APIResponse[List[EventTeamRead]],
    summary="List all teams for an event (organisers & assigned workers only)",
)
async def list_event_teams(
    event_id: str,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    await CrewService.verify_event_crew_access(db, event_id, current_user)
    teams = await CrewService.list_event_teams(db, event_id)
    return APIResponse(
        success=True,
        message=f"Retrieved {len(teams)} team(s)",
        data=[EventTeamRead.model_validate(t) for t in teams],
    )


@router.patch(
    "/events/{event_id}/teams/{team_id}",
    response_model=APIResponse[EventTeamRead],
    summary="Update event team or change Team Coordinator",
)
async def update_event_team(
    event_id: str,
    team_id: uuid.UUID,
    payload: EventTeamUpdate,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(require_organiser),
):
    team = await CrewService.update_event_team(db, event_id, team_id, payload, current_user)
    return APIResponse(
        success=True,
        message="Event team updated successfully",
        data=EventTeamRead.model_validate(team),
    )


@router.delete(
    "/events/{event_id}/teams/{team_id}",
    response_model=APIResponse[None],
    summary="Delete an event team",
)
async def delete_event_team(
    event_id: str,
    team_id: uuid.UUID,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(require_organiser),
):
    await CrewService.delete_event_team(db, event_id, team_id, current_user)
    return APIResponse(
        success=True,
        message="Event team deleted successfully",
        data=None,
    )


# ==========================================
# 6. Crew Assignments & Availability Confirmation
# ==========================================
@router.post(
    "/events/{event_id}/crew",
    response_model=APIResponse[EventCrewAssignmentRead],
    status_code=status.HTTP_201_CREATED,
    summary="Assign an individual worker to a team in an event",
)
async def assign_worker_to_team(
    event_id: str,
    payload: EventCrewAssignmentCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(require_organiser),
):
    assignment = await CrewService.assign_worker_to_team(db, event_id, payload, current_user)
    return APIResponse(
        success=True,
        message="Worker assigned to event team",
        data=assignment,
    )


@router.get(
    "/events/{event_id}/crew",
    response_model=APIResponse[List[EventCrewAssignmentRead]],
    summary="List all crew assignments and availability statuses for an event (organisers & assigned workers only)",
)
async def list_event_assignments(
    event_id: str,
    team_id: Optional[uuid.UUID] = Query(None),
    availability_status: Optional[str] = Query(None, pattern="^(pending|confirmed|declined)$"),
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    await CrewService.verify_event_crew_access(db, event_id, current_user)
    items = await CrewService.list_event_assignments(
        db, event_id, team_id=team_id, availability_status=availability_status
    )
    return APIResponse(
        success=True,
        message=f"Retrieved {len(items)} crew assignment(s)",
        data=items,
    )


@router.delete(
    "/events/{event_id}/crew/{assignment_id}",
    response_model=APIResponse[None],
    summary="Remove a worker assignment from an event",
)
async def remove_assignment(
    event_id: str,
    assignment_id: uuid.UUID,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(require_organiser),
):
    await CrewService.remove_assignment(db, event_id, assignment_id, current_user)
    return APIResponse(
        success=True,
        message="Crew assignment removed successfully",
        data=None,
    )


@router.post(
    "/crew/confirm/{confirmation_token}",
    response_model=APIResponse[EventCrewAssignmentRead],
    summary="Confirm availability by accepting terms and conditions (public token endpoint, OTP omitted for testing)",
)
async def confirm_availability_by_token(
    confirmation_token: str,
    payload: AvailabilityConfirmationRequest,
    db: AsyncSession = Depends(get_async_db),
):
    assignment = await CrewService.confirm_availability_by_token(db, confirmation_token, payload)
    return APIResponse(
        success=True,
        message=f"Availability marked as {assignment.availability_status}",
        data=assignment,
    )


@router.post(
    "/events/{event_id}/crew/{assignment_id}/confirm",
    response_model=APIResponse[EventCrewAssignmentRead],
    summary="Confirm availability by assignment ID with terms acceptance & timestamp",
)
async def confirm_availability_by_id(
    event_id: str,
    assignment_id: uuid.UUID,
    payload: AvailabilityConfirmationRequest,
    db: AsyncSession = Depends(get_async_db),
):
    assignment = await CrewService.confirm_availability_by_id(db, assignment_id, payload)
    return APIResponse(
        success=True,
        message=f"Availability marked as {assignment.availability_status}",
        data=assignment,
    )


# ==========================================
# 7. Crew & Team Payments (Advance, Remaining, Refund)
# ==========================================
@router.post(
    "/events/{event_id}/payments",
    response_model=APIResponse[CrewPaymentRead],
    status_code=status.HTTP_201_CREATED,
    summary="Create payment details for an individual or a team (total, advance, remaining, refund)",
)
async def create_payment(
    event_id: str,
    payload: CrewPaymentCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(require_organiser),
):
    payment = await CrewService.create_payment(db, event_id, payload, current_user)
    return APIResponse(
        success=True,
        message="Payment record created successfully",
        data=_to_payment_read(payment),
    )


@router.get(
    "/events/{event_id}/payments",
    response_model=APIResponse[List[CrewPaymentRead]],
    summary="List payment records for an event (organisers see all; assigned workers see their own)",
)
async def list_event_payments(
    event_id: str,
    payment_scope: Optional[str] = Query(None, pattern="^(individual|team)$"),
    worker_id: Optional[uuid.UUID] = Query(None),
    team_id: Optional[uuid.UUID] = Query(None),
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    _, worker = await CrewService.verify_event_crew_access(db, event_id, current_user)
    if worker is not None:
        worker_id = worker.id
    items = await CrewService.list_event_payments(
        db, event_id, payment_scope=payment_scope, worker_id=worker_id, team_id=team_id
    )
    return APIResponse(
        success=True,
        message=f"Retrieved {len(items)} payment record(s)",
        data=[_to_payment_read(p) for p in items],
    )


@router.get(
    "/events/{event_id}/payments/{payment_id}",
    response_model=APIResponse[CrewPaymentRead],
    summary="Get payment details and transaction history",
)
async def get_payment(
    event_id: str,
    payment_id: uuid.UUID,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(get_current_user),
):
    _, worker = await CrewService.verify_event_crew_access(db, event_id, current_user)
    payment = await CrewService.get_payment(db, event_id, payment_id)
    if worker is not None and payment.worker_id != worker.id:
        raise PermissionDeniedError("You can only view your own payment details")
    return APIResponse(
        success=True,
        message="Payment details retrieved",
        data=_to_payment_read(payment),
    )


@router.patch(
    "/events/{event_id}/payments/{payment_id}",
    response_model=APIResponse[CrewPaymentRead],
    summary="Update payment totals, advance, or refund details",
)
async def update_payment(
    event_id: str,
    payment_id: uuid.UUID,
    payload: CrewPaymentUpdate,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(require_organiser),
):
    payment = await CrewService.update_payment(db, event_id, payment_id, payload, current_user)
    return APIResponse(
        success=True,
        message="Payment updated successfully",
        data=_to_payment_read(payment),
    )


@router.post(
    "/events/{event_id}/payments/{payment_id}/transactions",
    response_model=APIResponse[CrewPaymentRead],
    status_code=status.HTTP_201_CREATED,
    summary="Record an advance, balance, or refund transaction",
)
async def add_payment_transaction(
    event_id: str,
    payment_id: uuid.UUID,
    payload: CrewPaymentTransactionCreate,
    db: AsyncSession = Depends(get_async_db),
    current_user: User = Depends(require_organiser),
):
    payment = await CrewService.add_payment_transaction(db, event_id, payment_id, payload, current_user)
    return APIResponse(
        success=True,
        message=f"Recorded {payload.transaction_type} transaction of {payload.amount}",
        data=_to_payment_read(payment),
    )

