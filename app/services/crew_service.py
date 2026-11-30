import datetime
import uuid
from typing import List, Optional, Tuple
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import (
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    AppError,
)
from app.models.crew import (
    CrewPayment,
    CrewPaymentTransaction,
    EventCrewAssignment,
    EventLocation,
    EventManagementStaff,
    EventTeam,
    TeamType,
    Worker,
)
from app.models.event import Event
from app.models.user import User
from app.schemas.crew import (
    AvailabilityConfirmationRequest,
    CrewPaymentCreate,
    CrewPaymentTransactionCreate,
    CrewPaymentUpdate,
    EventCrewAssignmentCreate,
    EventCrewAssignmentRead,
    EventCrewAssignmentUpdate,
    EventLocationCreate,
    EventLocationUpdate,
    EventManagementStaffCreate,
    EventTeamCreate,
    EventTeamUpdate,
    TeamTypeCreate,
    TeamTypeUpdate,
    WorkerCreate,
    WorkerUpdate,
)
from app.services.event_service import EventService


class CrewService:
    # ------------------------------------------
    # Helper: Verify Event Manager/Organiser
    # ------------------------------------------
    @staticmethod
    async def _get_authorized_event(
        db: AsyncSession,
        event_id: uuid.UUID | str,
        current_user: User,
    ) -> Event:
        event = await EventService.get_event_by_id(db, event_id)
        if event.organiser_id != current_user.id and current_user.role != "admin":
            raise PermissionDeniedError("Only the event organiser or admin can manage this event's crew")
        return event

    # ==========================================
    # 1. Team Types (Modifiable)
    # ==========================================
    @staticmethod
    async def create_team_type(
        db: AsyncSession, data: TeamTypeCreate, current_user: User
    ) -> TeamType:
        clean_name = data.name.strip()
        existing = await db.execute(
            select(TeamType).where(func.lower(TeamType.name) == clean_name.lower())
        )
        if existing.scalar_one_or_none():
            raise ConflictError(f"Team type '{clean_name}' already exists")

        tt = TeamType(
            id=uuid.uuid4(),
            name=clean_name,
            description=data.description,
            created_by=current_user.id,
        )
        db.add(tt)
        await db.commit()
        await db.refresh(tt)
        return tt

    @staticmethod
    async def list_team_types(
        db: AsyncSession, include_inactive: bool = False
    ) -> List[TeamType]:
        stmt = select(TeamType).order_by(TeamType.name.asc())
        if not include_inactive:
            stmt = stmt.where(TeamType.is_active == True)  # noqa: E712
        return list((await db.execute(stmt)).scalars().all())

    @staticmethod
    async def update_team_type(
        db: AsyncSession, team_type_id: uuid.UUID, data: TeamTypeUpdate
    ) -> TeamType:
        stmt = select(TeamType).where(TeamType.id == team_type_id)
        tt = (await db.execute(stmt)).scalar_one_or_none()
        if not tt:
            raise NotFoundError(f"TeamType {team_type_id} not found")

        update_data = data.model_dump(exclude_unset=True)
        if "name" in update_data and update_data["name"]:
            clean_name = update_data["name"].strip()
            existing = await db.execute(
                select(TeamType).where(
                    func.lower(TeamType.name) == clean_name.lower(),
                    TeamType.id != team_type_id,
                )
            )
            if existing.scalar_one_or_none():
                raise ConflictError(f"Team type '{clean_name}' already exists")
            update_data["name"] = clean_name

        for k, v in update_data.items():
            setattr(tt, k, v)

        await db.commit()
        await db.refresh(tt)
        return tt

    @staticmethod
    async def delete_team_type(db: AsyncSession, team_type_id: uuid.UUID) -> None:
        stmt = select(TeamType).where(TeamType.id == team_type_id)
        tt = (await db.execute(stmt)).scalar_one_or_none()
        if not tt:
            raise NotFoundError(f"TeamType {team_type_id} not found")
        # Soft-deactivate if referenced by teams, or delete if unused
        in_use = (
            await db.execute(
                select(func.count(EventTeam.id)).where(EventTeam.team_type_id == team_type_id)
            )
        ).scalar_one()
        if in_use > 0:
            tt.is_active = False
            await db.commit()
        else:
            await db.delete(tt)
            await db.commit()

    # ==========================================
    # 2. Workers (Individuals)
    # ==========================================
    @staticmethod
    async def create_worker(
        db: AsyncSession, data: WorkerCreate, current_user: User
    ) -> Worker:
        clean_mobile = data.mobile.strip()
        existing = await db.execute(select(Worker).where(Worker.mobile == clean_mobile))
        if existing.scalar_one_or_none():
            raise ConflictError(f"Worker with mobile '{clean_mobile}' already exists")

        worker = Worker(
            id=uuid.uuid4(),
            full_name=data.full_name.strip(),
            mobile=clean_mobile,
            email=data.email,
            address=data.address,
            notes=data.notes,
            created_by=current_user.id,
        )
        db.add(worker)
        await db.commit()
        await db.refresh(worker)
        return worker

    @staticmethod
    async def list_workers(
        db: AsyncSession,
        search: Optional[str] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[List[Worker], int]:
        stmt = select(Worker)
        count_stmt = select(func.count(Worker.id))

        if search:
            q = f"%{search.strip()}%"
            cond = Worker.full_name.ilike(q) | Worker.mobile.ilike(q) | Worker.email.ilike(q)
            stmt = stmt.where(cond)
            count_stmt = count_stmt.where(cond)

        total = (await db.execute(count_stmt)).scalar_one()
        stmt = stmt.order_by(Worker.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        items = list((await db.execute(stmt)).scalars().all())
        return items, total

    @staticmethod
    async def get_worker(db: AsyncSession, worker_id: uuid.UUID) -> Worker:
        stmt = select(Worker).where(Worker.id == worker_id)
        worker = (await db.execute(stmt)).scalar_one_or_none()
        if not worker:
            raise NotFoundError(f"Worker {worker_id} not found")
        return worker

    @staticmethod
    async def update_worker(
        db: AsyncSession, worker_id: uuid.UUID, data: WorkerUpdate
    ) -> Worker:
        worker = await CrewService.get_worker(db, worker_id)
        update_data = data.model_dump(exclude_unset=True)
        if "mobile" in update_data and update_data["mobile"]:
            clean_mobile = update_data["mobile"].strip()
            existing = await db.execute(
                select(Worker).where(Worker.mobile == clean_mobile, Worker.id != worker_id)
            )
            if existing.scalar_one_or_none():
                raise ConflictError(f"Mobile '{clean_mobile}' is already registered to another worker")
            update_data["mobile"] = clean_mobile

        for k, v in update_data.items():
            setattr(worker, k, v)

        await db.commit()
        await db.refresh(worker)
        return worker

    @staticmethod
    async def get_worker_assignment_history(
        db: AsyncSession, worker_id: uuid.UUID
    ) -> List[EventCrewAssignmentRead]:
        await CrewService.get_worker(db, worker_id)
        stmt = (
            select(EventCrewAssignment)
            .where(EventCrewAssignment.worker_id == worker_id)
            .options(
                selectinload(EventCrewAssignment.worker),
                selectinload(EventCrewAssignment.team).selectinload(EventTeam.team_type),
                selectinload(EventCrewAssignment.event),
                selectinload(EventCrewAssignment.location),
            )
            .order_by(EventCrewAssignment.created_at.desc())
        )
        rows = (await db.execute(stmt)).scalars().all()
        return [CrewService._to_assignment_read(r) for r in rows]

    # ==========================================
    # 3. Event Locations / Sub-Events
    # ==========================================
    @staticmethod
    async def add_event_location(
        db: AsyncSession,
        event_id: uuid.UUID | str,
        data: EventLocationCreate,
        current_user: User,
    ) -> EventLocation:
        event = await CrewService._get_authorized_event(db, event_id, current_user)
        loc = EventLocation(
            id=uuid.uuid4(),
            event_id=event.id,
            **data.model_dump(),
        )
        db.add(loc)
        await db.commit()
        await db.refresh(loc)
        return loc

    @staticmethod
    async def list_event_locations(
        db: AsyncSession, event_id: uuid.UUID | str
    ) -> List[EventLocation]:
        event = await EventService.get_event_by_id(db, event_id)
        stmt = (
            select(EventLocation)
            .where(EventLocation.event_id == event.id)
            .order_by(EventLocation.created_at.asc())
        )
        return list((await db.execute(stmt)).scalars().all())

    @staticmethod
    async def update_event_location(
        db: AsyncSession,
        event_id: uuid.UUID | str,
        location_id: uuid.UUID,
        data: EventLocationUpdate,
        current_user: User,
    ) -> EventLocation:
        event = await CrewService._get_authorized_event(db, event_id, current_user)
        stmt = select(EventLocation).where(
            EventLocation.id == location_id, EventLocation.event_id == event.id
        )
        loc = (await db.execute(stmt)).scalar_one_or_none()
        if not loc:
            raise NotFoundError(f"Location {location_id} not found for event")

        for k, v in data.model_dump(exclude_unset=True).items():
            setattr(loc, k, v)

        await db.commit()
        await db.refresh(loc)
        return loc

    @staticmethod
    async def delete_event_location(
        db: AsyncSession,
        event_id: uuid.UUID | str,
        location_id: uuid.UUID,
        current_user: User,
    ) -> None:
        event = await CrewService._get_authorized_event(db, event_id, current_user)
        stmt = select(EventLocation).where(
            EventLocation.id == location_id, EventLocation.event_id == event.id
        )
        loc = (await db.execute(stmt)).scalar_one_or_none()
        if not loc:
            raise NotFoundError(f"Location {location_id} not found for event")
        await db.delete(loc)
        await db.commit()

    # ==========================================
    # 4. Event Manager & Event Coordinators
    # ==========================================
    @staticmethod
    async def assign_management_staff(
        db: AsyncSession,
        event_id: uuid.UUID | str,
        data: EventManagementStaffCreate,
        current_user: User,
    ) -> EventManagementStaff:
        event = await CrewService._get_authorized_event(db, event_id, current_user)
        await CrewService.get_worker(db, data.worker_id)

        existing = await db.execute(
            select(EventManagementStaff).where(
                EventManagementStaff.event_id == event.id,
                EventManagementStaff.worker_id == data.worker_id,
                EventManagementStaff.role == data.role,
            )
        )
        if existing.scalar_one_or_none():
            raise ConflictError(f"Worker is already assigned as {data.role} for this event")

        staff = EventManagementStaff(
            id=uuid.uuid4(),
            event_id=event.id,
            worker_id=data.worker_id,
            role=data.role,
            notes=data.notes,
        )
        db.add(staff)
        await db.commit()

        stmt = (
            select(EventManagementStaff)
            .where(EventManagementStaff.id == staff.id)
            .options(selectinload(EventManagementStaff.worker))
        )
        return (await db.execute(stmt)).scalar_one()

    @staticmethod
    async def list_management_staff(
        db: AsyncSession, event_id: uuid.UUID | str
    ) -> List[EventManagementStaff]:
        event = await EventService.get_event_by_id(db, event_id)
        stmt = (
            select(EventManagementStaff)
            .where(EventManagementStaff.event_id == event.id)
            .options(selectinload(EventManagementStaff.worker))
            .order_by(EventManagementStaff.role.asc())
        )
        return list((await db.execute(stmt)).scalars().all())

    @staticmethod
    async def remove_management_staff(
        db: AsyncSession,
        event_id: uuid.UUID | str,
        staff_id: uuid.UUID,
        current_user: User,
    ) -> None:
        event = await CrewService._get_authorized_event(db, event_id, current_user)
        stmt = select(EventManagementStaff).where(
            EventManagementStaff.id == staff_id, EventManagementStaff.event_id == event.id
        )
        staff = (await db.execute(stmt)).scalar_one_or_none()
        if not staff:
            raise NotFoundError("Management staff assignment not found")
        await db.delete(staff)
        await db.commit()

    # ==========================================
    # 5. Event Teams (with Team Coordinator)
    # ==========================================
    @staticmethod
    async def create_event_team(
        db: AsyncSession,
        event_id: uuid.UUID | str,
        data: EventTeamCreate,
        current_user: User,
    ) -> EventTeam:
        event = await CrewService._get_authorized_event(db, event_id, current_user)

        tt = (await db.execute(select(TeamType).where(TeamType.id == data.team_type_id))).scalar_one_or_none()
        if not tt:
            raise NotFoundError(f"TeamType {data.team_type_id} not found")

        if data.coordinator_id:
            await CrewService.get_worker(db, data.coordinator_id)

        team = EventTeam(
            id=uuid.uuid4(),
            event_id=event.id,
            team_type_id=tt.id,
            team_name=(data.team_name.strip() if data.team_name else tt.name),
            location_id=data.location_id,
            coordinator_id=data.coordinator_id,
            notes=data.notes,
        )
        db.add(team)
        await db.commit()

        return await CrewService.get_event_team(db, event.id, team.id)

    @staticmethod
    async def get_event_team(
        db: AsyncSession, event_id: uuid.UUID | str, team_id: uuid.UUID
    ) -> EventTeam:
        event = await EventService.get_event_by_id(db, event_id)
        stmt = (
            select(EventTeam)
            .where(EventTeam.id == team_id, EventTeam.event_id == event.id)
            .options(
                selectinload(EventTeam.team_type),
                selectinload(EventTeam.coordinator),
                selectinload(EventTeam.location),
            )
        )
        team = (await db.execute(stmt)).scalar_one_or_none()
        if not team:
            raise NotFoundError(f"Team {team_id} not found in event")
        return team

    @staticmethod
    async def list_event_teams(
        db: AsyncSession, event_id: uuid.UUID | str
    ) -> List[EventTeam]:
        event = await EventService.get_event_by_id(db, event_id)
        stmt = (
            select(EventTeam)
            .where(EventTeam.event_id == event.id)
            .options(
                selectinload(EventTeam.team_type),
                selectinload(EventTeam.coordinator),
                selectinload(EventTeam.location),
            )
            .order_by(EventTeam.created_at.asc())
        )
        return list((await db.execute(stmt)).scalars().all())

    @staticmethod
    async def update_event_team(
        db: AsyncSession,
        event_id: uuid.UUID | str,
        team_id: uuid.UUID,
        data: EventTeamUpdate,
        current_user: User,
    ) -> EventTeam:
        event = await CrewService._get_authorized_event(db, event_id, current_user)
        team = await CrewService.get_event_team(db, event.id, team_id)

        update_data = data.model_dump(exclude_unset=True)
        if "coordinator_id" in update_data and update_data["coordinator_id"]:
            await CrewService.get_worker(db, update_data["coordinator_id"])
        if "team_type_id" in update_data and update_data["team_type_id"]:
            tt = (
                await db.execute(select(TeamType).where(TeamType.id == update_data["team_type_id"]))
            ).scalar_one_or_none()
            if not tt:
                raise NotFoundError(f"TeamType {update_data['team_type_id']} not found")

        for k, v in update_data.items():
            setattr(team, k, v)

        await db.commit()
        return await CrewService.get_event_team(db, event.id, team_id)

    @staticmethod
    async def delete_event_team(
        db: AsyncSession,
        event_id: uuid.UUID | str,
        team_id: uuid.UUID,
        current_user: User,
    ) -> None:
        event = await CrewService._get_authorized_event(db, event_id, current_user)
        team = await CrewService.get_event_team(db, event.id, team_id)
        await db.delete(team)
        await db.commit()

    # ==========================================
    # 6. Crew Assignments & Availability Confirmation
    # ==========================================
    @staticmethod
    def _to_assignment_read(a: EventCrewAssignment) -> EventCrewAssignmentRead:
        read = EventCrewAssignmentRead.model_validate(a)
        if "team" in a.__dict__ and a.__dict__["team"] is not None:
            team = a.__dict__["team"]
            read.team_name = team.team_name
            if "team_type" in team.__dict__ and team.__dict__["team_type"] is not None:
                read.team_type_name = team.__dict__["team_type"].name
        if "event" in a.__dict__ and a.__dict__["event"] is not None:
            read.event_name = a.__dict__["event"].name
        return read

    @staticmethod
    async def assign_worker_to_team(
        db: AsyncSession,
        event_id: uuid.UUID | str,
        data: EventCrewAssignmentCreate,
        current_user: User,
    ) -> EventCrewAssignmentRead:
        event = await CrewService._get_authorized_event(db, event_id, current_user)
        await CrewService.get_event_team(db, event.id, data.team_id)
        await CrewService.get_worker(db, data.worker_id)

        existing = await db.execute(
            select(EventCrewAssignment).where(
                EventCrewAssignment.event_id == event.id,
                EventCrewAssignment.team_id == data.team_id,
                EventCrewAssignment.worker_id == data.worker_id,
            )
        )
        if existing.scalar_one_or_none():
            raise ConflictError("Worker is already assigned to this team in this event")

        assignment = EventCrewAssignment(
            id=uuid.uuid4(),
            event_id=event.id,
            team_id=data.team_id,
            worker_id=data.worker_id,
            location_id=data.location_id,
            role_in_team=data.role_in_team,
            notes=data.notes,
        )
        db.add(assignment)
        await db.commit()

        stmt = (
            select(EventCrewAssignment)
            .where(EventCrewAssignment.id == assignment.id)
            .options(
                selectinload(EventCrewAssignment.worker),
                selectinload(EventCrewAssignment.team).selectinload(EventTeam.team_type),
                selectinload(EventCrewAssignment.event),
                selectinload(EventCrewAssignment.location),
            )
        )
        row = (await db.execute(stmt)).scalar_one()
        return CrewService._to_assignment_read(row)

    @staticmethod
    async def list_event_assignments(
        db: AsyncSession,
        event_id: uuid.UUID | str,
        team_id: Optional[uuid.UUID] = None,
        availability_status: Optional[str] = None,
    ) -> List[EventCrewAssignmentRead]:
        event = await EventService.get_event_by_id(db, event_id)
        stmt = (
            select(EventCrewAssignment)
            .where(EventCrewAssignment.event_id == event.id)
            .options(
                selectinload(EventCrewAssignment.worker),
                selectinload(EventCrewAssignment.team).selectinload(EventTeam.team_type),
                selectinload(EventCrewAssignment.event),
                selectinload(EventCrewAssignment.location),
            )
            .order_by(EventCrewAssignment.created_at.desc())
        )
        if team_id:
            stmt = stmt.where(EventCrewAssignment.team_id == team_id)
        if availability_status:
            stmt = stmt.where(EventCrewAssignment.availability_status == availability_status)

        rows = (await db.execute(stmt)).scalars().all()
        return [CrewService._to_assignment_read(r) for r in rows]

    @staticmethod
    async def confirm_availability_by_token(
        db: AsyncSession,
        confirmation_token: str,
        data: AvailabilityConfirmationRequest,
    ) -> EventCrewAssignmentRead:
        """Worker confirms availability for an event by accepting terms & conditions.
        Stores timestamp; OTP omitted for testing phase.
        """
        stmt = (
            select(EventCrewAssignment)
            .where(EventCrewAssignment.confirmation_token == confirmation_token)
            .options(
                selectinload(EventCrewAssignment.worker),
                selectinload(EventCrewAssignment.team).selectinload(EventTeam.team_type),
                selectinload(EventCrewAssignment.event),
                selectinload(EventCrewAssignment.location),
            )
        )
        assignment = (await db.execute(stmt)).scalar_one_or_none()
        if not assignment:
            raise NotFoundError("Invalid or expired confirmation token")

        if data.availability_status == "confirmed" and not data.terms_accepted:
            raise AppError(
                status_code=400,
                detail="Terms and conditions must be accepted to confirm availability",
                code="TERMS_NOT_ACCEPTED",
            )

        assignment.availability_status = data.availability_status
        assignment.terms_accepted = data.terms_accepted
        if data.terms_accepted:
            assignment.terms_accepted_at = datetime.datetime.now(datetime.timezone.utc)
        if data.notes is not None:
            assignment.notes = data.notes

        await db.commit()
        await db.refresh(assignment)
        return CrewService._to_assignment_read(assignment)

    @staticmethod
    async def confirm_availability_by_id(
        db: AsyncSession,
        assignment_id: uuid.UUID,
        data: AvailabilityConfirmationRequest,
    ) -> EventCrewAssignmentRead:
        stmt = (
            select(EventCrewAssignment)
            .where(EventCrewAssignment.id == assignment_id)
            .options(
                selectinload(EventCrewAssignment.worker),
                selectinload(EventCrewAssignment.team).selectinload(EventTeam.team_type),
                selectinload(EventCrewAssignment.event),
                selectinload(EventCrewAssignment.location),
            )
        )
        assignment = (await db.execute(stmt)).scalar_one_or_none()
        if not assignment:
            raise NotFoundError(f"Assignment {assignment_id} not found")

        if data.availability_status == "confirmed" and not data.terms_accepted:
            raise AppError(
                status_code=400,
                detail="Terms and conditions must be accepted to confirm availability",
                code="TERMS_NOT_ACCEPTED",
            )

        assignment.availability_status = data.availability_status
        assignment.terms_accepted = data.terms_accepted
        if data.terms_accepted:
            assignment.terms_accepted_at = datetime.datetime.now(datetime.timezone.utc)
        if data.notes is not None:
            assignment.notes = data.notes

        await db.commit()
        await db.refresh(assignment)
        return CrewService._to_assignment_read(assignment)

    @staticmethod
    async def remove_assignment(
        db: AsyncSession,
        event_id: uuid.UUID | str,
        assignment_id: uuid.UUID,
        current_user: User,
    ) -> None:
        event = await CrewService._get_authorized_event(db, event_id, current_user)
        stmt = select(EventCrewAssignment).where(
            EventCrewAssignment.id == assignment_id, EventCrewAssignment.event_id == event.id
        )
        assignment = (await db.execute(stmt)).scalar_one_or_none()
        if not assignment:
            raise NotFoundError("Assignment not found")
        await db.delete(assignment)
        await db.commit()

    # ==========================================
    # 7. Payments (Individual or Team: Advance, Remaining, Refund)
    # ==========================================
    @staticmethod
    def _recalculate_payment_fields(payment: CrewPayment) -> None:
        payment.remaining_amount = max(0.0, round(payment.total_amount - payment.advance_paid, 2))
        if payment.refund_amount > 0 and payment.refund_status == "processed":
            payment.payment_status = "refunded"
        elif payment.total_amount > 0 and payment.advance_paid >= payment.total_amount:
            payment.payment_status = "paid"
        elif payment.advance_paid > 0:
            payment.payment_status = "partial"
        else:
            payment.payment_status = "pending"

    @staticmethod
    async def create_payment(
        db: AsyncSession,
        event_id: uuid.UUID | str,
        data: CrewPaymentCreate,
        current_user: User,
    ) -> CrewPayment:
        event = await CrewService._get_authorized_event(db, event_id, current_user)

        if data.payment_scope == "individual" and not data.worker_id:
            raise AppError(status_code=400, detail="worker_id is required for individual payment", code="VALIDATION_ERROR")
        if data.payment_scope == "team" and not data.team_id:
            raise AppError(status_code=400, detail="team_id is required for team payment", code="VALIDATION_ERROR")

        if data.worker_id:
            await CrewService.get_worker(db, data.worker_id)
        if data.team_id:
            await CrewService.get_event_team(db, event.id, data.team_id)

        payment = CrewPayment(
            id=uuid.uuid4(),
            event_id=event.id,
            team_id=data.team_id,
            worker_id=data.worker_id,
            payment_scope=data.payment_scope,
            total_amount=data.total_amount,
            advance_paid=data.advance_paid,
            refund_amount=data.refund_amount,
            refund_status=data.refund_status,
            refund_reason=data.refund_reason,
            notes=data.notes,
        )
        CrewService._recalculate_payment_fields(payment)
        db.add(payment)
        await db.flush()

        # Record initial advance transaction if advance_paid > 0
        if data.advance_paid > 0:
            tx = CrewPaymentTransaction(
                id=uuid.uuid4(),
                payment_id=payment.id,
                transaction_type="advance",
                amount=data.advance_paid,
                notes="Initial advance recorded",
            )
            db.add(tx)

        await db.commit()
        return await CrewService.get_payment(db, event.id, payment.id)

    @staticmethod
    async def get_payment(
        db: AsyncSession, event_id: uuid.UUID | str, payment_id: uuid.UUID
    ) -> CrewPayment:
        event = await EventService.get_event_by_id(db, event_id)
        stmt = (
            select(CrewPayment)
            .where(CrewPayment.id == payment_id, CrewPayment.event_id == event.id)
            .options(
                selectinload(CrewPayment.worker),
                selectinload(CrewPayment.team),
                selectinload(CrewPayment.transactions),
            )
            .execution_options(populate_existing=True)
        )
        payment = (await db.execute(stmt)).scalar_one_or_none()
        if not payment:
            raise NotFoundError(f"Payment {payment_id} not found in event")
        return payment

    @staticmethod
    async def list_event_payments(
        db: AsyncSession,
        event_id: uuid.UUID | str,
        payment_scope: Optional[str] = None,
        worker_id: Optional[uuid.UUID] = None,
        team_id: Optional[uuid.UUID] = None,
    ) -> List[CrewPayment]:
        event = await EventService.get_event_by_id(db, event_id)
        stmt = (
            select(CrewPayment)
            .where(CrewPayment.event_id == event.id)
            .options(
                selectinload(CrewPayment.worker),
                selectinload(CrewPayment.team),
                selectinload(CrewPayment.transactions),
            )
            .order_by(CrewPayment.created_at.desc())
        )
        if payment_scope:
            stmt = stmt.where(CrewPayment.payment_scope == payment_scope)
        if worker_id:
            stmt = stmt.where(CrewPayment.worker_id == worker_id)
        if team_id:
            stmt = stmt.where(CrewPayment.team_id == team_id)

        return list((await db.execute(stmt)).scalars().all())

    @staticmethod
    async def update_payment(
        db: AsyncSession,
        event_id: uuid.UUID | str,
        payment_id: uuid.UUID,
        data: CrewPaymentUpdate,
        current_user: User,
    ) -> CrewPayment:
        event = await CrewService._get_authorized_event(db, event_id, current_user)
        payment = await CrewService.get_payment(db, event.id, payment_id)

        for k, v in data.model_dump(exclude_unset=True).items():
            setattr(payment, k, v)

        CrewService._recalculate_payment_fields(payment)
        await db.commit()
        return await CrewService.get_payment(db, event.id, payment.id)

    @staticmethod
    async def add_payment_transaction(
        db: AsyncSession,
        event_id: uuid.UUID | str,
        payment_id: uuid.UUID,
        data: CrewPaymentTransactionCreate,
        current_user: User,
    ) -> CrewPayment:
        event = await CrewService._get_authorized_event(db, event_id, current_user)
        payment = await CrewService.get_payment(db, event.id, payment_id)

        tx = CrewPaymentTransaction(
            id=uuid.uuid4(),
            payment_id=payment.id,
            transaction_type=data.transaction_type,
            amount=data.amount,
            payment_method=data.payment_method,
            reference_no=data.reference_no,
            notes=data.notes,
        )
        db.add(tx)

        if data.transaction_type in ("advance", "balance"):
            payment.advance_paid = round(payment.advance_paid + data.amount, 2)
        elif data.transaction_type == "refund":
            payment.refund_amount = round(payment.refund_amount + data.amount, 2)
            payment.refund_status = "processed"

        CrewService._recalculate_payment_fields(payment)
        await db.commit()
        return await CrewService.get_payment(db, event.id, payment.id)
