"""initial_schema

Revision ID: cc67a5871855
Revises:
Create Date: 2026-11-09 15:19:47.440718

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'cc67a5871855'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'users',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('display_name', sa.String(length=100), nullable=False),
        sa.Column('role', sa.String(length=50), nullable=False),
        sa.Column('account_status', sa.String(length=50), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_users_email'), 'users', ['email'], unique=True)

    op.create_table(
        'assets',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('owner_id', sa.String(length=36), nullable=False),
        sa.Column('asset_uuid', sa.String(length=64), nullable=False),
        sa.Column('filename', sa.String(length=255), nullable=False),
        sa.Column('mime_type', sa.String(length=100), nullable=False),
        sa.Column('file_size', sa.BigInteger(), nullable=False),
        sa.Column('original_sha256', sa.String(length=64), nullable=False),
        sa.Column('storage_key', sa.String(length=500), nullable=False),
        sa.Column('registration_status', sa.String(length=50), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['owner_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_assets_asset_uuid'), 'assets', ['asset_uuid'], unique=True)
    op.create_index(op.f('ix_assets_original_sha256'), 'assets', ['original_sha256'], unique=False)
    op.create_index(op.f('ix_assets_owner_id'), 'assets', ['owner_id'], unique=False)

    op.create_table(
        'asset_versions',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('asset_id', sa.String(length=36), nullable=False),
        sa.Column('version_number', sa.Integer(), nullable=False),
        sa.Column('sha256', sa.String(length=64), nullable=False),
        sa.Column('parent_version_id', sa.String(length=36), nullable=True),
        sa.Column('storage_key', sa.String(length=500), nullable=False),
        sa.Column('change_summary', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['asset_id'], ['assets.id']),
        sa.ForeignKeyConstraint(['parent_version_id'], ['asset_versions.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_asset_versions_asset_id'), 'asset_versions', ['asset_id'], unique=False)
    op.create_index(op.f('ix_asset_versions_sha256'), 'asset_versions', ['sha256'], unique=False)

    op.create_table(
        'authorship_claims',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('asset_id', sa.String(length=36), nullable=False),
        sa.Column('user_id', sa.String(length=36), nullable=False),
        sa.Column('claim_type', sa.String(length=50), nullable=False),
        sa.Column('claim_statement', sa.Text(), nullable=False),
        sa.Column('signature', sa.Text(), nullable=False),
        sa.Column('public_key', sa.String(length=255), nullable=False),
        sa.Column('claim_timestamp', sa.DateTime(), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.ForeignKeyConstraint(['asset_id'], ['assets.id']),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_authorship_claims_asset_id'), 'authorship_claims', ['asset_id'], unique=False)
    op.create_index(op.f('ix_authorship_claims_user_id'), 'authorship_claims', ['user_id'], unique=False)

    op.create_table(
        'watermarks',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('asset_version_id', sa.String(length=36), nullable=False),
        sa.Column('watermark_id', sa.String(length=64), nullable=False),
        sa.Column('algorithm', sa.String(length=50), nullable=False),
        sa.Column('algorithm_version', sa.String(length=20), nullable=False),
        sa.Column('payload_hash', sa.String(length=64), nullable=False),
        sa.Column('payload_data', sa.Text(), nullable=False),
        sa.Column('storage_key', sa.String(length=500), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['asset_version_id'], ['asset_versions.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_watermarks_asset_version_id'), 'watermarks', ['asset_version_id'], unique=False)
    op.create_index(op.f('ix_watermarks_watermark_id'), 'watermarks', ['watermark_id'], unique=True)

    op.create_table(
        'analysis_jobs',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('user_id', sa.String(length=36), nullable=True),
        sa.Column('asset_id', sa.String(length=36), nullable=True),
        sa.Column('filename', sa.String(length=255), nullable=True),
        sa.Column('job_type', sa.String(length=50), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('result', sa.Text(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('model_version', sa.String(length=50), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['asset_id'], ['assets.id']),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_analysis_jobs_asset_id'), 'analysis_jobs', ['asset_id'], unique=False)
    op.create_index(op.f('ix_analysis_jobs_user_id'), 'analysis_jobs', ['user_id'], unique=False)

    op.create_table(
        'file_fingerprints',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('asset_version_id', sa.String(length=36), nullable=False),
        sa.Column('fingerprint_type', sa.String(length=50), nullable=False),
        sa.Column('fingerprint_value', sa.Text(), nullable=False),
        sa.Column('algorithm_version', sa.String(length=20), nullable=False),
        sa.ForeignKeyConstraint(['asset_version_id'], ['asset_versions.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_file_fingerprints_asset_version_id'), 'file_fingerprints', ['asset_version_id'], unique=False)
    op.create_index(op.f('ix_file_fingerprints_fingerprint_type'), 'file_fingerprints', ['fingerprint_type'], unique=False)

    op.create_table(
        'match_events',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('asset_id', sa.String(length=36), nullable=False),
        sa.Column('candidate_asset_id', sa.String(length=36), nullable=True),
        sa.Column('match_type', sa.String(length=50), nullable=False),
        sa.Column('similarity_score', sa.Float(), nullable=False),
        sa.Column('evidence', sa.Text(), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['asset_id'], ['assets.id']),
        sa.ForeignKeyConstraint(['candidate_asset_id'], ['assets.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_match_events_asset_id'), 'match_events', ['asset_id'], unique=False)
    op.create_index(op.f('ix_match_events_candidate_asset_id'), 'match_events', ['candidate_asset_id'], unique=False)

    op.create_table(
        'monitoring_sources',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('user_id', sa.String(length=36), nullable=False),
        sa.Column('source_type', sa.String(length=50), nullable=False),
        sa.Column('source_configuration', sa.Text(), nullable=False),
        sa.Column('enabled', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_monitoring_sources_user_id'), 'monitoring_sources', ['user_id'], unique=False)

    op.create_table(
        'discovery_events',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('user_id', sa.String(length=36), nullable=True),
        sa.Column('source_id', sa.String(length=36), nullable=True),
        sa.Column('source_url', sa.String(length=1000), nullable=False),
        sa.Column('content_hash', sa.String(length=64), nullable=True),
        sa.Column('retrieval_status', sa.String(length=50), nullable=False),
        sa.Column('raw_evidence', sa.Text(), nullable=True),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('discovered_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['source_id'], ['monitoring_sources.id']),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_discovery_events_content_hash'), 'discovery_events', ['content_hash'], unique=False)
    op.create_index(op.f('ix_discovery_events_source_id'), 'discovery_events', ['source_id'], unique=False)
    op.create_index(op.f('ix_discovery_events_user_id'), 'discovery_events', ['user_id'], unique=False)

    op.create_table(
        'blockchain_records',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('asset_version_id', sa.String(length=36), nullable=False),
        sa.Column('network', sa.String(length=50), nullable=False),
        sa.Column('contract_address', sa.String(length=64), nullable=False),
        sa.Column('transaction_hash', sa.String(length=66), nullable=False),
        sa.Column('commitment', sa.String(length=66), nullable=False),
        sa.Column('block_number', sa.BigInteger(), nullable=True),
        sa.Column('confirmation_status', sa.String(length=50), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['asset_version_id'], ['asset_versions.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_blockchain_records_asset_version_id'), 'blockchain_records', ['asset_version_id'], unique=False)
    op.create_index(op.f('ix_blockchain_records_commitment'), 'blockchain_records', ['commitment'], unique=False)
    op.create_index(op.f('ix_blockchain_records_transaction_hash'), 'blockchain_records', ['transaction_hash'], unique=True)

    op.create_table(
        'audit_logs',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('user_id', sa.String(length=36), nullable=True),
        sa.Column('event_type', sa.String(length=100), nullable=False),
        sa.Column('entity_type', sa.String(length=50), nullable=False),
        sa.Column('entity_id', sa.String(length=36), nullable=False),
        sa.Column('event_metadata', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_audit_logs_event_type'), 'audit_logs', ['event_type'], unique=False)
    op.create_index(op.f('ix_audit_logs_user_id'), 'audit_logs', ['user_id'], unique=False)

    op.create_table(
        'notifications',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('user_id', sa.String(length=36), nullable=False),
        sa.Column('type', sa.String(length=50), nullable=False),
        sa.Column('title', sa.String(length=200), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('read_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_notifications_user_id'), 'notifications', ['user_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_notifications_user_id'), table_name='notifications')
    op.drop_table('notifications')
    op.drop_index(op.f('ix_audit_logs_user_id'), table_name='audit_logs')
    op.drop_index(op.f('ix_audit_logs_event_type'), table_name='audit_logs')
    op.drop_table('audit_logs')
    op.drop_index(op.f('ix_blockchain_records_transaction_hash'), table_name='blockchain_records')
    op.drop_index(op.f('ix_blockchain_records_commitment'), table_name='blockchain_records')
    op.drop_index(op.f('ix_blockchain_records_asset_version_id'), table_name='blockchain_records')
    op.drop_table('blockchain_records')
    op.drop_index(op.f('ix_discovery_events_user_id'), table_name='discovery_events')
    op.drop_index(op.f('ix_discovery_events_source_id'), table_name='discovery_events')
    op.drop_index(op.f('ix_discovery_events_content_hash'), table_name='discovery_events')
    op.drop_table('discovery_events')
    op.drop_index(op.f('ix_monitoring_sources_user_id'), table_name='monitoring_sources')
    op.drop_table('monitoring_sources')
    op.drop_index(op.f('ix_match_events_candidate_asset_id'), table_name='match_events')
    op.drop_index(op.f('ix_match_events_asset_id'), table_name='match_events')
    op.drop_table('match_events')
    op.drop_index(op.f('ix_file_fingerprints_fingerprint_type'), table_name='file_fingerprints')
    op.drop_index(op.f('ix_file_fingerprints_asset_version_id'), table_name='file_fingerprints')
    op.drop_table('file_fingerprints')
    op.drop_index(op.f('ix_analysis_jobs_user_id'), table_name='analysis_jobs')
    op.drop_index(op.f('ix_analysis_jobs_asset_id'), table_name='analysis_jobs')
    op.drop_table('analysis_jobs')
    op.drop_index(op.f('ix_watermarks_watermark_id'), table_name='watermarks')
    op.drop_index(op.f('ix_watermarks_asset_version_id'), table_name='watermarks')
    op.drop_table('watermarks')
    op.drop_index(op.f('ix_authorship_claims_user_id'), table_name='authorship_claims')
    op.drop_index(op.f('ix_authorship_claims_asset_id'), table_name='authorship_claims')
    op.drop_table('authorship_claims')
    op.drop_index(op.f('ix_asset_versions_sha256'), table_name='asset_versions')
    op.drop_index(op.f('ix_asset_versions_asset_id'), table_name='asset_versions')
    op.drop_table('asset_versions')
    op.drop_index(op.f('ix_assets_owner_id'), table_name='assets')
    op.drop_index(op.f('ix_assets_original_sha256'), table_name='assets')
    op.drop_index(op.f('ix_assets_asset_uuid'), table_name='assets')
    op.drop_table('assets')
    op.drop_index(op.f('ix_users_email'), table_name='users')
    op.drop_table('users')
