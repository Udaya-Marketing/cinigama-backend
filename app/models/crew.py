import datetime
import secrets
import uuid
from typing import TYPE_CHECKING, List, Optional
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, GUID, TimestampMixin

if TYPE_CHECKING:
    from app.models.event import Event
    from app.models.user import User


class TeamType(Base, TimestampMixin):
    """Modifiable team / service categories (e.g., Candid Photography, Catering, DJ, Dance-2)."""
    __tablename__ = "team_types"

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    teams: Mapped[List["EventTeam"]] = relationship("EventTeam", back_populates="team_type")


class Worker(Base, TimestampMixin):
    """Individual worker / crew member profile (reusable across multiple events and team types)."""
    __tablename__ = "workers"

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID, ForeignKey("users.id", ondelete="SET NULL"), unique=True, nullable=True, index=True
    )
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    mobile: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    user: Mapped[Optional["User"]] = relationship("User", foreign_keys=[user_id])

    assignments: Mapped[List["EventCrewAssignment"]] = relationship(
        "EventCrewAssignment", back_populates="worker", cascade="all, delete-orphan"
    )
    management_roles: Mapped[List["EventManagementStaff"]] = relationship(
        "EventManagementStaff", back_populates="worker", cascade="all, delete-orphan"
    )
    payments: Mapped[List["CrewPayment"]] = relationship(
        "CrewPayment", back_populates="worker"
    )


class EventLocation(Base, TimestampMixin):
    """Sub-events / locations for an event (e.g. Engagement, Haldi, Marriage, Reception)."""
    __tablename__ = "event_locations"

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(100), nullable=False)
    event_date: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    event_time: Mapped[str] = mapped_column(String(100), nullable=False)
    assemble_time: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    venue_name: Mapped[str] = mapped_column(String(255), nullable=False)
    location: Mapped[str] = mapped_column(String(500), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    event: Mapped["Event"] = relationship("Event", back_populates="locations")
    teams: Mapped[List["EventTeam"]] = relationship("EventTeam", back_populates="location")


class EventManagementStaff(Base, TimestampMixin):
    """Event Manager and Event Coordinators assigned to oversee an event."""
    __tablename__ = "event_management_staff"

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    worker_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("workers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(50), nullable=False)  # 'event_manager' or 'event_coordinator'
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    event: Mapped["Event"] = relationship("Event", back_populates="management_staff")
    worker: Mapped["Worker"] = relationship("Worker", back_populates="management_roles")


class EventTeam(Base, TimestampMixin):
    """A team assigned to an event (with a Team Type and optional Team Coordinator)."""
    __tablename__ = "event_teams"

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    team_type_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("team_types.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    team_name: Mapped[str] = mapped_column(String(150), nullable=False)
    location_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID, ForeignKey("event_locations.id", ondelete="SET NULL"), nullable=True, index=True
    )
    coordinator_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID, ForeignKey("workers.id", ondelete="SET NULL"), nullable=True, index=True
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    event: Mapped["Event"] = relationship("Event", back_populates="teams")
    team_type: Mapped["TeamType"] = relationship("TeamType", back_populates="teams")
    location: Mapped[Optional["EventLocation"]] = relationship("EventLocation", back_populates="teams")
    coordinator: Mapped[Optional["Worker"]] = relationship("Worker", foreign_keys=[coordinator_id])
    assignments: Mapped[List["EventCrewAssignment"]] = relationship(
        "EventCrewAssignment", back_populates="team", cascade="all, delete-orphan"
    )
    payments: Mapped[List["CrewPayment"]] = relationship("CrewPayment", back_populates="team")


class EventCrewAssignment(Base, TimestampMixin):
    """Assignment of a worker to an event team, tracking availability and terms acceptance."""
    __tablename__ = "event_crew_assignments"

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    team_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("event_teams.id", ondelete="CASCADE"), nullable=False, index=True
    )
    worker_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("workers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    location_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID, ForeignKey("event_locations.id", ondelete="SET NULL"), nullable=True
    )
    role_in_team: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    # Availability & Terms Confirmation (OTP omitted for testing, ready for future use)
    availability_status: Mapped[str] = mapped_column(
        String(30), default="pending", nullable=False
    )  # 'pending', 'confirmed', 'declined'
    terms_accepted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    terms_accepted_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    otp_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    confirmation_token: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, nullable=False, default=lambda: secrets.token_urlsafe(24)
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    event: Mapped["Event"] = relationship("Event")
    team: Mapped["EventTeam"] = relationship("EventTeam", back_populates="assignments")
    worker: Mapped["Worker"] = relationship("Worker", back_populates="assignments")
    location: Mapped[Optional["EventLocation"]] = relationship("EventLocation")


class CrewPayment(Base, TimestampMixin):
    """Payment record for an individual worker or an entire team for an event."""
    __tablename__ = "crew_payments"

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    event_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("events.id", ondelete="CASCADE"), nullable=False, index=True
    )
    team_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID, ForeignKey("event_teams.id", ondelete="SET NULL"), nullable=True, index=True
    )
    worker_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID, ForeignKey("workers.id", ondelete="SET NULL"), nullable=True, index=True
    )
    payment_scope: Mapped[str] = mapped_column(String(30), nullable=False)  # 'individual' or 'team'
    total_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    advance_paid: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    remaining_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    refund_amount: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    refund_status: Mapped[str] = mapped_column(
        String(30), default="none", nullable=False
    )  # 'none', 'pending', 'processed'
    refund_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    payment_status: Mapped[str] = mapped_column(
        String(30), default="pending", nullable=False
    )  # 'pending', 'partial', 'paid', 'refunded'
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    event: Mapped["Event"] = relationship("Event")
    team: Mapped[Optional["EventTeam"]] = relationship("EventTeam", back_populates="payments")
    worker: Mapped[Optional["Worker"]] = relationship("Worker", back_populates="payments")
    transactions: Mapped[List["CrewPaymentTransaction"]] = relationship(
        "CrewPaymentTransaction", back_populates="payment", cascade="all, delete-orphan"
    )


class CrewPaymentTransaction(Base):
    """Individual payment or refund transaction entry with timestamp."""
    __tablename__ = "crew_payment_transactions"

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    payment_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("crew_payments.id", ondelete="CASCADE"), nullable=False, index=True
    )
    transaction_type: Mapped[str] = mapped_column(String(30), nullable=False)  # 'advance', 'balance', 'refund'
    amount: Mapped[float] = mapped_column(Float, nullable=False)
    payment_method: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    reference_no: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    paid_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    payment: Mapped["CrewPayment"] = relationship("CrewPayment", back_populates="transactions")


Index("idx_event_crew_event_worker", EventCrewAssignment.event_id, EventCrewAssignment.worker_id)
Index("idx_crew_payments_event_scope", CrewPayment.event_id, CrewPayment.payment_scope)

