import datetime
import uuid
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.event import EventRead
from app.schemas.token import TokenResponse


# ==========================================
# 1. Team Types (Modifiable Categories)
# ==========================================
class TeamTypeCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=100, description="e.g. Candid Photography, Catering, Dance-2")
    description: Optional[str] = Field(None, max_length=1000)


class TeamTypeUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=100)
    description: Optional[str] = Field(None, max_length=1000)
    is_active: Optional[bool] = None


class TeamTypeRead(BaseModel):
    id: uuid.UUID
    name: str
    description: Optional[str] = None
    is_active: bool
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 2. Workers (Individual Crew Profiles)
# ==========================================
class WorkerCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=255)
    mobile: str = Field(..., min_length=7, max_length=30)
    email: Optional[EmailStr] = None
    address: Optional[str] = Field(None, max_length=2000)
    notes: Optional[str] = Field(None, max_length=2000)


class WorkerUpdate(BaseModel):
    full_name: Optional[str] = Field(None, min_length=2, max_length=255)
    mobile: Optional[str] = Field(None, min_length=7, max_length=30)
    email: Optional[EmailStr] = None
    address: Optional[str] = Field(None, max_length=2000)
    notes: Optional[str] = Field(None, max_length=2000)
    is_active: Optional[bool] = None
    user_id: Optional[uuid.UUID] = None


class WorkerRead(BaseModel):
    id: uuid.UUID
    user_id: Optional[uuid.UUID] = None
    full_name: str
    mobile: str
    email: Optional[str] = None
    address: Optional[str] = None
    notes: Optional[str] = None
    is_active: bool
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


class WorkerRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=255)
    mobile: str = Field(..., min_length=7, max_length=30)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    address: Optional[str] = Field(None, max_length=2000)


class WorkerRegisterResponse(BaseModel):
    worker: WorkerRead
    token: TokenResponse


# ==========================================
# 3. Event Locations / Sub-Events
# ==========================================
class EventLocationCreate(BaseModel):
    event_type: str = Field(..., min_length=2, max_length=100, description="e.g. Engagement, Haldi, Marriage, Reception")
    event_date: Optional[datetime.datetime] = None
    event_time: str = Field(..., min_length=2, max_length=100, description="e.g. 9 AM to 1 PM")
    assemble_time: Optional[str] = Field(None, max_length=100, description="e.g. 8:30 AM")
    venue_name: str = Field(..., min_length=2, max_length=255, description="e.g. Kurinji Mahal")
    location: str = Field(..., min_length=2, max_length=500, description="e.g. Kurinji Mahal, Namakkal")
    notes: Optional[str] = Field(None, max_length=2000)


class EventLocationUpdate(BaseModel):
    event_type: Optional[str] = Field(None, min_length=2, max_length=100)
    event_date: Optional[datetime.datetime] = None
    event_time: Optional[str] = Field(None, min_length=2, max_length=100)
    assemble_time: Optional[str] = Field(None, max_length=100)
    venue_name: Optional[str] = Field(None, min_length=2, max_length=255)
    location: Optional[str] = Field(None, min_length=2, max_length=500)
    notes: Optional[str] = Field(None, max_length=2000)


class EventLocationRead(BaseModel):
    id: uuid.UUID
    event_id: uuid.UUID
    event_type: str
    event_date: Optional[datetime.datetime] = None
    event_time: str
    assemble_time: Optional[str] = None
    venue_name: str
    location: str
    notes: Optional[str] = None
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 4. Event Management Staff (Manager / Coordinators)
# ==========================================
class EventManagementStaffCreate(BaseModel):
    worker_id: uuid.UUID
    role: str = Field(..., pattern="^(event_manager|event_coordinator)$")
    notes: Optional[str] = Field(None, max_length=1000)


class EventManagementStaffRead(BaseModel):
    id: uuid.UUID
    event_id: uuid.UUID
    worker_id: uuid.UUID
    role: str
    notes: Optional[str] = None
    worker: Optional[WorkerRead] = None
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 5. Event Teams
# ==========================================
class EventTeamCreate(BaseModel):
    team_type_id: uuid.UUID
    team_name: Optional[str] = Field(None, min_length=2, max_length=150, description="Optional override e.g. Dance-2")
    location_id: Optional[uuid.UUID] = None
    coordinator_id: Optional[uuid.UUID] = Field(None, description="Worker ID of the Team Coordinator")
    notes: Optional[str] = Field(None, max_length=2000)


class EventTeamUpdate(BaseModel):
    team_type_id: Optional[uuid.UUID] = None
    team_name: Optional[str] = Field(None, min_length=2, max_length=150)
    location_id: Optional[uuid.UUID] = None
    coordinator_id: Optional[uuid.UUID] = None
    notes: Optional[str] = Field(None, max_length=2000)


class EventTeamRead(BaseModel):
    id: uuid.UUID
    event_id: uuid.UUID
    team_type_id: uuid.UUID
    team_name: str
    location_id: Optional[uuid.UUID] = None
    coordinator_id: Optional[uuid.UUID] = None
    notes: Optional[str] = None
    team_type: Optional[TeamTypeRead] = None
    coordinator: Optional[WorkerRead] = None
    location: Optional[EventLocationRead] = None
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 6. Crew Assignments & Availability Confirmation
# ==========================================
class EventCrewAssignmentCreate(BaseModel):
    team_id: uuid.UUID
    worker_id: uuid.UUID
    location_id: Optional[uuid.UUID] = None
    role_in_team: Optional[str] = Field(None, max_length=100, description="e.g. Lead Photographer, Catering Staff")
    notes: Optional[str] = Field(None, max_length=1000)


class EventCrewAssignmentUpdate(BaseModel):
    team_id: Optional[uuid.UUID] = None
    location_id: Optional[uuid.UUID] = None
    role_in_team: Optional[str] = Field(None, max_length=100)
    availability_status: Optional[str] = Field(None, pattern="^(pending|confirmed|declined)$")
    notes: Optional[str] = Field(None, max_length=1000)


class AvailabilityConfirmationRequest(BaseModel):
    availability_status: str = Field(..., pattern="^(confirmed|declined)$")
    terms_accepted: bool = Field(..., description="Worker must explicitly accept terms and conditions to confirm")
    notes: Optional[str] = Field(None, max_length=1000)


class EventCrewAssignmentRead(BaseModel):
    id: uuid.UUID
    event_id: uuid.UUID
    team_id: uuid.UUID
    worker_id: uuid.UUID
    location_id: Optional[uuid.UUID] = None
    role_in_team: Optional[str] = None
    availability_status: str
    terms_accepted: bool
    terms_accepted_at: Optional[datetime.datetime] = None
    otp_verified: bool
    confirmation_token: str
    notes: Optional[str] = None
    worker: Optional[WorkerRead] = None
    team_name: Optional[str] = None
    team_type_name: Optional[str] = None
    event_name: Optional[str] = None
    location: Optional[EventLocationRead] = None
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 7. Crew & Team Payments (Advance, Remaining, Refund)
# ==========================================
class CrewPaymentTransactionCreate(BaseModel):
    transaction_type: str = Field(..., pattern="^(advance|balance|refund)$")
    amount: float = Field(..., gt=0)
    payment_method: Optional[str] = Field(None, max_length=50, description="cash, upi, bank_transfer, other")
    reference_no: Optional[str] = Field(None, max_length=100)
    notes: Optional[str] = Field(None, max_length=1000)


class CrewPaymentTransactionRead(BaseModel):
    id: uuid.UUID
    payment_id: uuid.UUID
    transaction_type: str
    amount: float
    payment_method: Optional[str] = None
    reference_no: Optional[str] = None
    notes: Optional[str] = None
    paid_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


class CrewPaymentCreate(BaseModel):
    payment_scope: str = Field(..., pattern="^(individual|team)$")
    team_id: Optional[uuid.UUID] = None
    worker_id: Optional[uuid.UUID] = None
    total_amount: float = Field(..., ge=0)
    advance_paid: float = Field(default=0.0, ge=0)
    refund_amount: float = Field(default=0.0, ge=0)
    refund_status: str = Field(default="none", pattern="^(none|pending|processed)$")
    refund_reason: Optional[str] = Field(None, max_length=1000)
    notes: Optional[str] = Field(None, max_length=2000)


class CrewPaymentUpdate(BaseModel):
    total_amount: Optional[float] = Field(None, ge=0)
    advance_paid: Optional[float] = Field(None, ge=0)
    refund_amount: Optional[float] = Field(None, ge=0)
    refund_status: Optional[str] = Field(None, pattern="^(none|pending|processed)$")
    refund_reason: Optional[str] = Field(None, max_length=1000)
    notes: Optional[str] = Field(None, max_length=2000)


class CrewPaymentRead(BaseModel):
    id: uuid.UUID
    event_id: uuid.UUID
    team_id: Optional[uuid.UUID] = None
    worker_id: Optional[uuid.UUID] = None
    payment_scope: str
    total_amount: float
    advance_paid: float
    remaining_amount: float
    refund_amount: float
    refund_status: str
    refund_reason: Optional[str] = None
    payment_status: str
    notes: Optional[str] = None
    worker: Optional[WorkerRead] = None
    team_name: Optional[str] = None
    transactions: List[CrewPaymentTransactionRead] = []
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


# ==========================================
# 8. Registered Worker Assigned Event Details
# ==========================================
class WorkerAssignedEventSummary(BaseModel):
    event: EventRead
    roles_in_event: List[str] = []
    locations: List[EventLocationRead] = []
    my_assignments: List[EventCrewAssignmentRead] = []


class WorkerEventDetailRead(BaseModel):
    event: EventRead
    locations: List[EventLocationRead] = []
    management_staff: List[EventManagementStaffRead] = []
    my_teams: List[EventTeamRead] = []
    my_assignments: List[EventCrewAssignmentRead] = []
    my_payments: List[CrewPaymentRead] = []

