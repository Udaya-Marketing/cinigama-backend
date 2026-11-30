"""Add crew, team types, event locations, management staff, availability confirmation, and payment tables.

Revision ID: 003_add_crew_management
Revises: 002_add_restricted_faces
Create Date: 2026-11-30 11:15:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from app.models.base import GUID

revision: str = '003_add_crew_management'
down_revision: Union[str, None] = '002_add_restricted_faces'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. team_types
    op.create_table(
        'team_types',
        sa.Column('id', GUID(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('created_by', GUID(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_team_types_name', 'team_types', ['name'], unique=True)

    # 2. workers
    op.create_table(
        'workers',
        sa.Column('id', GUID(), nullable=False),
        sa.Column('full_name', sa.String(length=255), nullable=False),
        sa.Column('mobile', sa.String(length=30), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=True),
        sa.Column('address', sa.Text(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('created_by', GUID(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_workers_mobile', 'workers', ['mobile'], unique=True)
    op.create_index('ix_workers_email', 'workers', ['email'], unique=False)

    # 3. event_locations
    op.create_table(
        'event_locations',
        sa.Column('id', GUID(), nullable=False),
        sa.Column('event_id', GUID(), nullable=False),
        sa.Column('event_type', sa.String(length=100), nullable=False),
        sa.Column('event_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('event_time', sa.String(length=100), nullable=False),
        sa.Column('assemble_time', sa.String(length=100), nullable=True),
        sa.Column('venue_name', sa.String(length=255), nullable=False),
        sa.Column('location', sa.String(length=500), nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['event_id'], ['events.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_event_locations_event_id', 'event_locations', ['event_id'], unique=False)

    # 4. event_management_staff
    op.create_table(
        'event_management_staff',
        sa.Column('id', GUID(), nullable=False),
        sa.Column('event_id', GUID(), nullable=False),
        sa.Column('worker_id', GUID(), nullable=False),
        sa.Column('role', sa.String(length=50), nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['event_id'], ['events.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['worker_id'], ['workers.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_event_management_staff_event_id', 'event_management_staff', ['event_id'], unique=False)
    op.create_index('ix_event_management_staff_worker_id', 'event_management_staff', ['worker_id'], unique=False)

    # 5. event_teams
    op.create_table(
        'event_teams',
        sa.Column('id', GUID(), nullable=False),
        sa.Column('event_id', GUID(), nullable=False),
        sa.Column('team_type_id', GUID(), nullable=False),
        sa.Column('team_name', sa.String(length=150), nullable=False),
        sa.Column('location_id', GUID(), nullable=True),
        sa.Column('coordinator_id', GUID(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['event_id'], ['events.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['team_type_id'], ['team_types.id'], ondelete='RESTRICT'),
        sa.ForeignKeyConstraint(['location_id'], ['event_locations.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['coordinator_id'], ['workers.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_event_teams_event_id', 'event_teams', ['event_id'], unique=False)
    op.create_index('ix_event_teams_team_type_id', 'event_teams', ['team_type_id'], unique=False)
    op.create_index('ix_event_teams_location_id', 'event_teams', ['location_id'], unique=False)
    op.create_index('ix_event_teams_coordinator_id', 'event_teams', ['coordinator_id'], unique=False)

    # 6. event_crew_assignments
    op.create_table(
        'event_crew_assignments',
        sa.Column('id', GUID(), nullable=False),
        sa.Column('event_id', GUID(), nullable=False),
        sa.Column('team_id', GUID(), nullable=False),
        sa.Column('worker_id', GUID(), nullable=False),
        sa.Column('location_id', GUID(), nullable=True),
        sa.Column('role_in_team', sa.String(length=100), nullable=True),
        sa.Column('availability_status', sa.String(length=30), nullable=False, server_default='pending'),
        sa.Column('terms_accepted', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('terms_accepted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('otp_verified', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('confirmation_token', sa.String(length=64), nullable=False),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['event_id'], ['events.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['team_id'], ['event_teams.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['worker_id'], ['workers.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['location_id'], ['event_locations.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_event_crew_assignments_event_id', 'event_crew_assignments', ['event_id'], unique=False)
    op.create_index('ix_event_crew_assignments_team_id', 'event_crew_assignments', ['team_id'], unique=False)
    op.create_index('ix_event_crew_assignments_worker_id', 'event_crew_assignments', ['worker_id'], unique=False)
    op.create_index('ix_event_crew_assignments_confirmation_token', 'event_crew_assignments', ['confirmation_token'], unique=True)
    op.create_index('idx_event_crew_event_worker', 'event_crew_assignments', ['event_id', 'worker_id'], unique=False)

    # 7. crew_payments
    op.create_table(
        'crew_payments',
        sa.Column('id', GUID(), nullable=False),
        sa.Column('event_id', GUID(), nullable=False),
        sa.Column('team_id', GUID(), nullable=True),
        sa.Column('worker_id', GUID(), nullable=True),
        sa.Column('payment_scope', sa.String(length=30), nullable=False),
        sa.Column('total_amount', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('advance_paid', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('remaining_amount', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('refund_amount', sa.Float(), nullable=False, server_default='0.0'),
        sa.Column('refund_status', sa.String(length=30), nullable=False, server_default='none'),
        sa.Column('refund_reason', sa.Text(), nullable=True),
        sa.Column('payment_status', sa.String(length=30), nullable=False, server_default='pending'),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['event_id'], ['events.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['team_id'], ['event_teams.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['worker_id'], ['workers.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_crew_payments_event_id', 'crew_payments', ['event_id'], unique=False)
    op.create_index('ix_crew_payments_team_id', 'crew_payments', ['team_id'], unique=False)
    op.create_index('ix_crew_payments_worker_id', 'crew_payments', ['worker_id'], unique=False)
    op.create_index('idx_crew_payments_event_scope', 'crew_payments', ['event_id', 'payment_scope'], unique=False)

    # 8. crew_payment_transactions
    op.create_table(
        'crew_payment_transactions',
        sa.Column('id', GUID(), nullable=False),
        sa.Column('payment_id', GUID(), nullable=False),
        sa.Column('transaction_type', sa.String(length=30), nullable=False),
        sa.Column('amount', sa.Float(), nullable=False),
        sa.Column('payment_method', sa.String(length=50), nullable=True),
        sa.Column('reference_no', sa.String(length=100), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('paid_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['payment_id'], ['crew_payments.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_crew_payment_transactions_payment_id', 'crew_payment_transactions', ['payment_id'], unique=False)


def downgrade() -> None:
    op.drop_table('crew_payment_transactions')
    op.drop_table('crew_payments')
    op.drop_table('event_crew_assignments')
    op.drop_table('event_teams')
    op.drop_table('event_management_staff')
    op.drop_table('event_locations')
    op.drop_table('workers')
    op.drop_table('team_types')
