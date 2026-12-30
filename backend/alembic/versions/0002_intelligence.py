"""Add discovery and intelligence without rewriting existing records."""
import sqlalchemy as sa
from alembic import op

revision="0002_intelligence"
down_revision="0001_studio"
TENANT_TABLES=['ai_usage', 'audit_logs', 'company_evidence', 'company_intelligence', 'company_sources', 'contact_preferences', 'crm_connections', 'crm_sync_records', 'discovery_tasks', 'lead_scores', 'opportunities', 'outreach_drafts', 'product_lead_matches', 'products', 'research_tasks', 'workflow_events', 'workflow_runs']
def upgrade():
    op.create_table('audit_logs',
    sa.Column('actor', sa.Text(), nullable=False),
    sa.Column('action', sa.Text(), nullable=False),
    sa.Column('target', sa.Text(), nullable=False),
    sa.Column('detail', sa.Text(), nullable=False),
    sa.Column('updated_at', sa.Integer(), nullable=False),
    sa.Column('tenant_id', sa.String(length=32), nullable=False),
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_audit_logs_tenant_id'), 'audit_logs', ['tenant_id'], unique=False)
    op.create_table('crm_connections',
    sa.Column('endpoint', sa.Text(), nullable=False),
    sa.Column('mapping', sa.JSON(), nullable=False),
    sa.Column('stages', sa.JSON(), nullable=False),
    sa.Column('active', sa.Boolean(), nullable=False),
    sa.Column('updated_at', sa.Integer(), nullable=False),
    sa.Column('tenant_id', sa.String(length=32), nullable=False),
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('tenant_id', 'endpoint')
    )
    op.create_index(op.f('ix_crm_connections_tenant_id'), 'crm_connections', ['tenant_id'], unique=False)
    op.create_table('discovery_tasks',
    sa.Column('goal', sa.Text(), nullable=False),
    sa.Column('country', sa.Text(), nullable=False),
    sa.Column('city', sa.Text(), nullable=False),
    sa.Column('plan', sa.JSON(), nullable=False),
    sa.Column('provider', sa.Text(), nullable=False),
    sa.Column('research', sa.Text(), nullable=False),
    sa.Column('weights', sa.JSON(), nullable=False),
    sa.Column('max_results', sa.Integer(), nullable=False),
    sa.Column('budget', sa.Integer(), nullable=False),
    sa.Column('spent', sa.Integer(), nullable=False),
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('run_key', sa.String(length=100), nullable=False),
    sa.Column('updated_at', sa.Integer(), nullable=False),
    sa.Column('tenant_id', sa.String(length=32), nullable=False),
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('tenant_id', 'run_key')
    )
    op.create_index(op.f('ix_discovery_tasks_tenant_id'), 'discovery_tasks', ['tenant_id'], unique=False)
    op.create_table('ai_usage',
    sa.Column('task_id', sa.String(length=32), nullable=True),
    sa.Column('version', sa.Text(), nullable=False),
    sa.Column('model', sa.Text(), nullable=False),
    sa.Column('ledger_id', sa.String(length=32), nullable=False),
    sa.Column('updated_at', sa.Integer(), nullable=False),
    sa.Column('tenant_id', sa.String(length=32), nullable=False),
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['ledger_id'], ['credit_ledgers.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['task_id'], ['discovery_tasks.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_ai_usage_ledger_id'), 'ai_usage', ['ledger_id'], unique=False)
    op.create_index(op.f('ix_ai_usage_task_id'), 'ai_usage', ['task_id'], unique=False)
    op.create_index(op.f('ix_ai_usage_tenant_id'), 'ai_usage', ['tenant_id'], unique=False)
    op.create_table('company_evidence',
    sa.Column('company_id', sa.String(length=32), nullable=False),
    sa.Column('task_id', sa.String(length=32), nullable=False),
    sa.Column('url', sa.Text(), nullable=False),
    sa.Column('excerpt', sa.Text(), nullable=False),
    sa.Column('confidence', sa.Numeric(precision=22, scale=8), nullable=False),
    sa.Column('category', sa.Text(), nullable=False),
    sa.Column('verified', sa.Boolean(), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('fingerprint', sa.Text(), nullable=False),
    sa.Column('updated_at', sa.Integer(), nullable=False),
    sa.Column('tenant_id', sa.String(length=32), nullable=False),
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['task_id'], ['discovery_tasks.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('tenant_id', 'task_id', 'company_id', 'fingerprint')
    )
    op.create_index(op.f('ix_company_evidence_company_id'), 'company_evidence', ['company_id'], unique=False)
    op.create_index(op.f('ix_company_evidence_task_id'), 'company_evidence', ['task_id'], unique=False)
    op.create_index(op.f('ix_company_evidence_tenant_id'), 'company_evidence', ['tenant_id'], unique=False)
    op.create_table('company_intelligence',
    sa.Column('company_id', sa.String(length=32), nullable=False),
    sa.Column('task_id', sa.String(length=32), nullable=False),
    sa.Column('facts', sa.JSON(), nullable=False),
    sa.Column('hypotheses', sa.JSON(), nullable=False),
    sa.Column('unknown', sa.JSON(), nullable=False),
    sa.Column('updated_at', sa.Integer(), nullable=False),
    sa.Column('tenant_id', sa.String(length=32), nullable=False),
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['task_id'], ['discovery_tasks.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('tenant_id', 'company_id', 'task_id')
    )
    op.create_index(op.f('ix_company_intelligence_company_id'), 'company_intelligence', ['company_id'], unique=False)
    op.create_index(op.f('ix_company_intelligence_task_id'), 'company_intelligence', ['task_id'], unique=False)
    op.create_index(op.f('ix_company_intelligence_tenant_id'), 'company_intelligence', ['tenant_id'], unique=False)
    op.create_table('company_sources',
    sa.Column('task_id', sa.String(length=32), nullable=False),
    sa.Column('company_id', sa.String(length=32), nullable=True),
    sa.Column('provider', sa.Text(), nullable=False),
    sa.Column('external_id', sa.Text(), nullable=False),
    sa.Column('url', sa.Text(), nullable=False),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('address', sa.Text(), nullable=False),
    sa.Column('telephone', sa.Text(), nullable=False),
    sa.Column('rating', sa.Text(), nullable=False),
    sa.Column('source_key', sa.Text(), nullable=False),
    sa.Column('raw', sa.JSON(), nullable=False),
    sa.Column('updated_at', sa.Integer(), nullable=False),
    sa.Column('tenant_id', sa.String(length=32), nullable=False),
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['task_id'], ['discovery_tasks.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('tenant_id', 'task_id', 'source_key')
    )
    op.create_index(op.f('ix_company_sources_company_id'), 'company_sources', ['company_id'], unique=False)
    op.create_index(op.f('ix_company_sources_task_id'), 'company_sources', ['task_id'], unique=False)
    op.create_index(op.f('ix_company_sources_tenant_id'), 'company_sources', ['tenant_id'], unique=False)
    op.create_index('ix_source_identity', 'company_sources', ['tenant_id', 'provider', 'external_id'], unique=False)
    op.create_table('contact_preferences',
    sa.Column('company_id', sa.String(length=32), nullable=False),
    sa.Column('status', sa.Text(), nullable=False),
    sa.Column('reason', sa.Text(), nullable=False),
    sa.Column('updated_at', sa.Integer(), nullable=False),
    sa.Column('tenant_id', sa.String(length=32), nullable=False),
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('tenant_id', 'company_id')
    )
    op.create_index(op.f('ix_contact_preferences_company_id'), 'contact_preferences', ['company_id'], unique=False)
    op.create_index(op.f('ix_contact_preferences_tenant_id'), 'contact_preferences', ['tenant_id'], unique=False)
    op.create_table('crm_sync_records',
    sa.Column('company_id', sa.String(length=32), nullable=False),
    sa.Column('kind', sa.Text(), nullable=False),
    sa.Column('local_id', sa.Text(), nullable=False),
    sa.Column('external_id', sa.Text(), nullable=False),
    sa.Column('remote_version', sa.Text(), nullable=False),
    sa.Column('state', sa.Text(), nullable=False),
    sa.Column('updated_at', sa.Integer(), nullable=False),
    sa.Column('tenant_id', sa.String(length=32), nullable=False),
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('tenant_id', 'kind', 'external_id'),
    sa.UniqueConstraint('tenant_id', 'kind', 'local_id')
    )
    op.create_index(op.f('ix_crm_sync_records_company_id'), 'crm_sync_records', ['company_id'], unique=False)
    op.create_index(op.f('ix_crm_sync_records_tenant_id'), 'crm_sync_records', ['tenant_id'], unique=False)
    op.create_table('lead_scores',
    sa.Column('company_id', sa.String(length=32), nullable=False),
    sa.Column('task_id', sa.String(length=32), nullable=False),
    sa.Column('value', sa.Integer(), nullable=True),
    sa.Column('grade', sa.Text(), nullable=False),
    sa.Column('reasons', sa.JSON(), nullable=False),
    sa.Column('version', sa.Text(), nullable=False),
    sa.Column('updated_at', sa.Integer(), nullable=False),
    sa.Column('tenant_id', sa.String(length=32), nullable=False),
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['task_id'], ['discovery_tasks.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_lead_scores_company_id'), 'lead_scores', ['company_id'], unique=False)
    op.create_index(op.f('ix_lead_scores_task_id'), 'lead_scores', ['task_id'], unique=False)
    op.create_index(op.f('ix_lead_scores_tenant_id'), 'lead_scores', ['tenant_id'], unique=False)
    op.create_table('opportunities',
    sa.Column('company_id', sa.String(length=32), nullable=False),
    sa.Column('task_id', sa.String(length=32), nullable=False),
    sa.Column('stage', sa.Text(), nullable=False),
    sa.Column('origin', sa.Text(), nullable=False),
    sa.Column('outcome', sa.Text(), nullable=False),
    sa.Column('proposed', sa.Text(), nullable=False),
    sa.Column('updated_at', sa.Integer(), nullable=False),
    sa.Column('tenant_id', sa.String(length=32), nullable=False),
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['task_id'], ['discovery_tasks.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('tenant_id', 'company_id')
    )
    op.create_index(op.f('ix_opportunities_company_id'), 'opportunities', ['company_id'], unique=False)
    op.create_index(op.f('ix_opportunities_task_id'), 'opportunities', ['task_id'], unique=False)
    op.create_index(op.f('ix_opportunities_tenant_id'), 'opportunities', ['tenant_id'], unique=False)
    op.create_table('products',
    sa.Column('sku_id', sa.String(length=32), nullable=True),
    sa.Column('name', sa.Text(), nullable=False),
    sa.Column('category', sa.Text(), nullable=False),
    sa.Column('image', sa.Text(), nullable=False),
    sa.Column('specs', sa.Text(), nullable=False),
    sa.Column('market', sa.Text(), nullable=False),
    sa.Column('selling_points', sa.Text(), nullable=False),
    sa.Column('restrictions', sa.Text(), nullable=False),
    sa.Column('expected_price', sa.Numeric(precision=22, scale=8), nullable=False),
    sa.Column('currency', sa.Text(), nullable=False),
    sa.Column('updated_at', sa.Integer(), nullable=False),
    sa.Column('tenant_id', sa.String(length=32), nullable=False),
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['sku_id'], ['sourcing_skus.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('tenant_id', 'name', 'market')
    )
    op.create_index(op.f('ix_products_sku_id'), 'products', ['sku_id'], unique=False)
    op.create_index(op.f('ix_products_tenant_id'), 'products', ['tenant_id'], unique=False)
    op.create_table('research_tasks',
    sa.Column('task_id', sa.String(length=32), nullable=False),
    sa.Column('company_id', sa.String(length=32), nullable=False),
    sa.Column('state', sa.Text(), nullable=False),
    sa.Column('reason', sa.Text(), nullable=False),
    sa.Column('updated_at', sa.Integer(), nullable=False),
    sa.Column('tenant_id', sa.String(length=32), nullable=False),
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['task_id'], ['discovery_tasks.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('tenant_id', 'task_id', 'company_id')
    )
    op.create_index(op.f('ix_research_tasks_company_id'), 'research_tasks', ['company_id'], unique=False)
    op.create_index(op.f('ix_research_tasks_task_id'), 'research_tasks', ['task_id'], unique=False)
    op.create_index(op.f('ix_research_tasks_tenant_id'), 'research_tasks', ['tenant_id'], unique=False)
    op.create_table('workflow_runs',
    sa.Column('task_id', sa.String(length=32), nullable=True),
    sa.Column('company_id', sa.String(length=32), nullable=True),
    sa.Column('action', sa.Text(), nullable=False),
    sa.Column('state', sa.Text(), nullable=False),
    sa.Column('attempts', sa.Integer(), nullable=False),
    sa.Column('next_run', sa.Integer(), nullable=False),
    sa.Column('lease', sa.Text(), nullable=False),
    sa.Column('result', sa.Text(), nullable=False),
    sa.Column('key', sa.Text(), nullable=False),
    sa.Column('updated_at', sa.Integer(), nullable=False),
    sa.Column('tenant_id', sa.String(length=32), nullable=False),
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['task_id'], ['discovery_tasks.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('tenant_id', 'key')
    )
    op.create_index('ix_run_ready', 'workflow_runs', ['tenant_id', 'state', 'next_run'], unique=False)
    op.create_index(op.f('ix_workflow_runs_company_id'), 'workflow_runs', ['company_id'], unique=False)
    op.create_index(op.f('ix_workflow_runs_task_id'), 'workflow_runs', ['task_id'], unique=False)
    op.create_index(op.f('ix_workflow_runs_tenant_id'), 'workflow_runs', ['tenant_id'], unique=False)
    op.create_table('outreach_drafts',
    sa.Column('company_id', sa.String(length=32), nullable=False),
    sa.Column('product_id', sa.String(length=32), nullable=True),
    sa.Column('channel', sa.Text(), nullable=False),
    sa.Column('language', sa.Text(), nullable=False),
    sa.Column('body', sa.Text(), nullable=False),
    sa.Column('state', sa.Text(), nullable=False),
    sa.Column('source', sa.Text(), nullable=False),
    sa.Column('evidence_ids', sa.JSON(), nullable=False),
    sa.Column('updated_at', sa.Integer(), nullable=False),
    sa.Column('tenant_id', sa.String(length=32), nullable=False),
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['product_id'], ['products.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_outreach_drafts_company_id'), 'outreach_drafts', ['company_id'], unique=False)
    op.create_index(op.f('ix_outreach_drafts_product_id'), 'outreach_drafts', ['product_id'], unique=False)
    op.create_index(op.f('ix_outreach_drafts_tenant_id'), 'outreach_drafts', ['tenant_id'], unique=False)
    op.create_table('product_lead_matches',
    sa.Column('task_id', sa.String(length=32), nullable=False),
    sa.Column('company_id', sa.String(length=32), nullable=False),
    sa.Column('product_id', sa.String(length=32), nullable=False),
    sa.Column('confidence', sa.Numeric(precision=22, scale=8), nullable=False),
    sa.Column('reason', sa.Text(), nullable=False),
    sa.Column('scenario', sa.Text(), nullable=False),
    sa.Column('pitch', sa.Text(), nullable=False),
    sa.Column('evidence_ids', sa.JSON(), nullable=False),
    sa.Column('updated_at', sa.Integer(), nullable=False),
    sa.Column('tenant_id', sa.String(length=32), nullable=False),
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['product_id'], ['products.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['task_id'], ['discovery_tasks.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('tenant_id', 'task_id', 'company_id', 'product_id')
    )
    op.create_index(op.f('ix_product_lead_matches_company_id'), 'product_lead_matches', ['company_id'], unique=False)
    op.create_index(op.f('ix_product_lead_matches_product_id'), 'product_lead_matches', ['product_id'], unique=False)
    op.create_index(op.f('ix_product_lead_matches_task_id'), 'product_lead_matches', ['task_id'], unique=False)
    op.create_index(op.f('ix_product_lead_matches_tenant_id'), 'product_lead_matches', ['tenant_id'], unique=False)
    op.create_table('workflow_events',
    sa.Column('run_id', sa.String(length=32), nullable=False),
    sa.Column('phase', sa.Text(), nullable=False),
    sa.Column('detail', sa.Text(), nullable=False),
    sa.Column('updated_at', sa.Integer(), nullable=False),
    sa.Column('tenant_id', sa.String(length=32), nullable=False),
    sa.Column('id', sa.String(length=32), nullable=False),
    sa.Column('created_at', sa.BigInteger(), nullable=False),
    sa.ForeignKeyConstraint(['run_id'], ['workflow_runs.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_workflow_events_run_id'), 'workflow_events', ['run_id'], unique=False)
    op.create_index(op.f('ix_workflow_events_tenant_id'), 'workflow_events', ['tenant_id'], unique=False)
    if op.get_bind().dialect.name=="postgresql":
        for name in TENANT_TABLES:
            op.execute(f"ALTER TABLE {name} ENABLE ROW LEVEL SECURITY")
            op.execute(f"ALTER TABLE {name} FORCE ROW LEVEL SECURITY")
            condition="tenant_id = current_setting('studio.tenant', true)"
            op.execute(f"CREATE POLICY tenant_scope ON {name} USING ({condition}) WITH CHECK ({condition})")
def downgrade():
    op.drop_index(op.f('ix_workflow_events_tenant_id'), table_name='workflow_events')
    op.drop_index(op.f('ix_workflow_events_run_id'), table_name='workflow_events')
    op.drop_table('workflow_events')
    op.drop_index(op.f('ix_product_lead_matches_tenant_id'), table_name='product_lead_matches')
    op.drop_index(op.f('ix_product_lead_matches_task_id'), table_name='product_lead_matches')
    op.drop_index(op.f('ix_product_lead_matches_product_id'), table_name='product_lead_matches')
    op.drop_index(op.f('ix_product_lead_matches_company_id'), table_name='product_lead_matches')
    op.drop_table('product_lead_matches')
    op.drop_index(op.f('ix_outreach_drafts_tenant_id'), table_name='outreach_drafts')
    op.drop_index(op.f('ix_outreach_drafts_product_id'), table_name='outreach_drafts')
    op.drop_index(op.f('ix_outreach_drafts_company_id'), table_name='outreach_drafts')
    op.drop_table('outreach_drafts')
    op.drop_index(op.f('ix_workflow_runs_tenant_id'), table_name='workflow_runs')
    op.drop_index(op.f('ix_workflow_runs_task_id'), table_name='workflow_runs')
    op.drop_index(op.f('ix_workflow_runs_company_id'), table_name='workflow_runs')
    op.drop_index('ix_run_ready', table_name='workflow_runs')
    op.drop_table('workflow_runs')
    op.drop_index(op.f('ix_research_tasks_tenant_id'), table_name='research_tasks')
    op.drop_index(op.f('ix_research_tasks_task_id'), table_name='research_tasks')
    op.drop_index(op.f('ix_research_tasks_company_id'), table_name='research_tasks')
    op.drop_table('research_tasks')
    op.drop_index(op.f('ix_products_tenant_id'), table_name='products')
    op.drop_index(op.f('ix_products_sku_id'), table_name='products')
    op.drop_table('products')
    op.drop_index(op.f('ix_opportunities_tenant_id'), table_name='opportunities')
    op.drop_index(op.f('ix_opportunities_task_id'), table_name='opportunities')
    op.drop_index(op.f('ix_opportunities_company_id'), table_name='opportunities')
    op.drop_table('opportunities')
    op.drop_index(op.f('ix_lead_scores_tenant_id'), table_name='lead_scores')
    op.drop_index(op.f('ix_lead_scores_task_id'), table_name='lead_scores')
    op.drop_index(op.f('ix_lead_scores_company_id'), table_name='lead_scores')
    op.drop_table('lead_scores')
    op.drop_index(op.f('ix_crm_sync_records_tenant_id'), table_name='crm_sync_records')
    op.drop_index(op.f('ix_crm_sync_records_company_id'), table_name='crm_sync_records')
    op.drop_table('crm_sync_records')
    op.drop_index(op.f('ix_contact_preferences_tenant_id'), table_name='contact_preferences')
    op.drop_index(op.f('ix_contact_preferences_company_id'), table_name='contact_preferences')
    op.drop_table('contact_preferences')
    op.drop_index('ix_source_identity', table_name='company_sources')
    op.drop_index(op.f('ix_company_sources_tenant_id'), table_name='company_sources')
    op.drop_index(op.f('ix_company_sources_task_id'), table_name='company_sources')
    op.drop_index(op.f('ix_company_sources_company_id'), table_name='company_sources')
    op.drop_table('company_sources')
    op.drop_index(op.f('ix_company_intelligence_tenant_id'), table_name='company_intelligence')
    op.drop_index(op.f('ix_company_intelligence_task_id'), table_name='company_intelligence')
    op.drop_index(op.f('ix_company_intelligence_company_id'), table_name='company_intelligence')
    op.drop_table('company_intelligence')
    op.drop_index(op.f('ix_company_evidence_tenant_id'), table_name='company_evidence')
    op.drop_index(op.f('ix_company_evidence_task_id'), table_name='company_evidence')
    op.drop_index(op.f('ix_company_evidence_company_id'), table_name='company_evidence')
    op.drop_table('company_evidence')
    op.drop_index(op.f('ix_ai_usage_tenant_id'), table_name='ai_usage')
    op.drop_index(op.f('ix_ai_usage_task_id'), table_name='ai_usage')
    op.drop_index(op.f('ix_ai_usage_ledger_id'), table_name='ai_usage')
    op.drop_table('ai_usage')
    op.drop_index(op.f('ix_discovery_tasks_tenant_id'), table_name='discovery_tasks')
    op.drop_table('discovery_tasks')
    op.drop_index(op.f('ix_crm_connections_tenant_id'), table_name='crm_connections')
    op.drop_table('crm_connections')
    op.drop_index(op.f('ix_audit_logs_tenant_id'), table_name='audit_logs')
    op.drop_table('audit_logs')
