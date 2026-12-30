"""Initial normalized schema and PostgreSQL isolation for business rows."""

import sqlalchemy as sa
from alembic import op

revision = "0001_studio"
down_revision = None
TENANT_TABLES = [
    "alerts",
    "companies",
    "contacts",
    "credit_ledgers",
    "events",
    "import_batches",
    "messages",
    "monitors",
    "original_fields",
    "price_tiers",
    "quote_items",
    "quotes",
    "secrets",
    "snapshots",
    "sourcing_skus",
    "visits",
]


def upgrade():
    op.create_table(
        "accounts",
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_table(
        "tenants",
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("brand", sa.Text(), nullable=False),
        sa.Column("logo", sa.Text(), nullable=False),
        sa.Column("plan", sa.Text(), nullable=False),
        sa.Column("period", sa.Text(), nullable=False),
        sa.Column("search", sa.Integer(), nullable=False),
        sa.Column("enrich", sa.Integer(), nullable=False),
        sa.Column("ai", sa.Integer(), nullable=False),
        sa.Column("demo", sa.Boolean(), nullable=False),
        sa.Column("budget", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("customer", sa.Text(), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.CheckConstraint("search>=0 and enrich>=0 and ai>=0"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "billing_events",
        sa.Column("external_id", sa.String(length=255), nullable=False),
        sa.Column("tenant_id", sa.String(length=32), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("external_id"),
    )
    op.create_index(
        op.f("ix_billing_events_tenant_id"),
        "billing_events",
        ["tenant_id"],
        unique=False,
    )
    op.create_table(
        "companies",
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("domain", sa.String(length=255), nullable=True),
        sa.Column("country_code", sa.Text(), nullable=False),
        sa.Column("shipping_zone", sa.Text(), nullable=False),
        sa.Column("city", sa.Text(), nullable=False),
        sa.Column("industry", sa.Text(), nullable=False),
        sa.Column("type", sa.Text(), nullable=False),
        sa.Column("uen_or_ssm", sa.Text(), nullable=False),
        sa.Column("tags", sa.Text(), nullable=False),
        sa.Column("stores", sa.Integer(), nullable=False),
        sa.Column("website", sa.Text(), nullable=False),
        sa.Column("form", sa.Text(), nullable=False),
        sa.Column("signal", sa.Text(), nullable=False),
        sa.Column("eventDate", sa.Text(), nullable=False),
        sa.Column("fact", sa.Text(), nullable=False),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("via", sa.Text(), nullable=False),
        sa.Column("product", sa.Text(), nullable=False),
        sa.Column("due", sa.Text(), nullable=False),
        sa.Column("stage", sa.Text(), nullable=False),
        sa.Column("verified", sa.Boolean(), nullable=False),
        sa.Column("star", sa.Boolean(), nullable=False),
        sa.Column("created", sa.Text(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("tenant_id", sa.String(length=32), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "domain"),
    )
    op.create_index(
        op.f("ix_companies_tenant_id"), "companies", ["tenant_id"], unique=False
    )
    op.create_table(
        "credit_ledgers",
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("delta", sa.Integer(), nullable=False),
        sa.Column("balance", sa.Integer(), nullable=False),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("prompt_tokens", sa.Integer(), nullable=False),
        sa.Column("completion_tokens", sa.Integer(), nullable=False),
        sa.Column("cost_usd", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("tenant_id", sa.String(length=32), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_credit_ledgers_tenant_id"),
        "credit_ledgers",
        ["tenant_id"],
        unique=False,
    )
    op.create_table(
        "handles",
        sa.Column("token", sa.String(length=96), nullable=False),
        sa.Column("tenant_id", sa.String(length=32), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("target", sa.Text(), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("token"),
    )
    op.create_index(
        op.f("ix_handles_tenant_id"), "handles", ["tenant_id"], unique=False
    )
    op.create_table(
        "import_batches",
        sa.Column("digest", sa.Text(), nullable=False),
        sa.Column("space", sa.Text(), nullable=False),
        sa.Column("tenant_id", sa.String(length=32), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "digest"),
    )
    op.create_index(
        op.f("ix_import_batches_tenant_id"),
        "import_batches",
        ["tenant_id"],
        unique=False,
    )
    op.create_table(
        "members",
        sa.Column("tenant_id", sa.String(length=32), nullable=False),
        sa.Column("account_id", sa.String(length=32), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["accounts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "account_id"),
    )
    op.create_index(
        op.f("ix_members_account_id"), "members", ["account_id"], unique=False
    )
    op.create_index(
        op.f("ix_members_tenant_id"), "members", ["tenant_id"], unique=False
    )
    op.create_table(
        "monitors",
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("keyword", sa.Text(), nullable=False),
        sa.Column("provider", sa.Text(), nullable=False),
        sa.Column("hours", sa.Integer(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("next_run", sa.Integer(), nullable=False),
        sa.Column("last", sa.Integer(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("previous", sa.Text(), nullable=False),
        sa.Column("digest", sa.Text(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("tenant_id", sa.String(length=32), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_monitors_tenant_id"), "monitors", ["tenant_id"], unique=False
    )
    op.create_table(
        "secrets",
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("ciphertext", sa.Text(), nullable=False),
        sa.Column("tenant_id", sa.String(length=32), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("tenant_id", "name"),
    )
    op.create_index(
        op.f("ix_secrets_tenant_id"), "secrets", ["tenant_id"], unique=False
    )
    op.create_table(
        "sourcing_skus",
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("supplier", sa.Text(), nullable=False),
        sa.Column("material", sa.Text(), nullable=False),
        sa.Column("image", sa.Text(), nullable=False),
        sa.Column("unit_cost", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("factory_source_url", sa.Text(), nullable=False),
        sa.Column("moq", sa.Integer(), nullable=False),
        sa.Column("weight_kg", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("length", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("width", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("height", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("carton", sa.Integer(), nullable=False),
        sa.Column("inbound", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("custom", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("setup", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("market", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("days", sa.Integer(), nullable=False),
        sa.Column("note", sa.Text(), nullable=False),
        sa.Column("tenant_id", sa.String(length=32), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_sourcing_skus_tenant_id"), "sourcing_skus", ["tenant_id"], unique=False
    )
    op.create_table(
        "alerts",
        sa.Column("monitor_id", sa.String(length=32), nullable=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("tenant_id", sa.String(length=32), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["monitor_id"], ["monitors.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_alerts_monitor_id"), "alerts", ["monitor_id"], unique=False
    )
    op.create_index(op.f("ix_alerts_tenant_id"), "alerts", ["tenant_id"], unique=False)
    op.create_table(
        "contacts",
        sa.Column("company_id", sa.String(length=32), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("role", sa.Text(), nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("phone", sa.Text(), nullable=False),
        sa.Column("whatsapp_e164", sa.Text(), nullable=False),
        sa.Column("wa_link", sa.Text(), nullable=False),
        sa.Column("language", sa.Text(), nullable=False),
        sa.Column("verify_status", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("tenant_id", sa.String(length=32), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_contacts_company_id"), "contacts", ["company_id"], unique=False
    )
    op.create_index(
        op.f("ix_contacts_tenant_id"), "contacts", ["tenant_id"], unique=False
    )
    op.create_table(
        "events",
        sa.Column("company_id", sa.String(length=32), nullable=True),
        sa.Column("date", sa.Text(), nullable=False),
        sa.Column("stage", sa.Text(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("template", sa.Text(), nullable=False),
        sa.Column("product", sa.Text(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("tenant_id", sa.String(length=32), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_events_company_id"), "events", ["company_id"], unique=False
    )
    op.create_index(op.f("ix_events_tenant_id"), "events", ["tenant_id"], unique=False)
    op.create_table(
        "original_fields",
        sa.Column("batch_id", sa.String(length=32), nullable=False),
        sa.Column("path", sa.Text(), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column("tenant_id", sa.String(length=32), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(
            ["batch_id"], ["import_batches.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_original_fields_batch_id"),
        "original_fields",
        ["batch_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_original_fields_tenant_id"),
        "original_fields",
        ["tenant_id"],
        unique=False,
    )
    op.create_table(
        "price_tiers",
        sa.Column("sku_id", sa.String(length=32), nullable=False),
        sa.Column("qty", sa.Integer(), nullable=False),
        sa.Column("unit_cost", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("tenant_id", sa.String(length=32), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["sku_id"], ["sourcing_skus.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("sku_id", "qty"),
    )
    op.create_index(
        op.f("ix_price_tiers_sku_id"), "price_tiers", ["sku_id"], unique=False
    )
    op.create_index(
        op.f("ix_price_tiers_tenant_id"), "price_tiers", ["tenant_id"], unique=False
    )
    op.create_table(
        "quotes",
        sa.Column("company_id", sa.String(length=32), nullable=True),
        sa.Column("buyer", sa.Text(), nullable=False),
        sa.Column("brand", sa.Text(), nullable=False),
        sa.Column("logo", sa.Text(), nullable=False),
        sa.Column("number", sa.Text(), nullable=False),
        sa.Column("date", sa.Text(), nullable=False),
        sa.Column("zone", sa.Text(), nullable=False),
        sa.Column("mode", sa.Text(), nullable=False),
        sa.Column("currency", sa.Text(), nullable=False),
        sa.Column("fx", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("terms", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("total", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("revenue", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("actual", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("volume", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("volumetric", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("air", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("sea", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("freight", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("procurement", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("tax", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("clearance", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("losses", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("profit", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("floor_price", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("health", sa.Text(), nullable=False),
        sa.Column("received", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("paid", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("share_token", sa.Text(), nullable=False),
        sa.Column("first_read", sa.Integer(), nullable=False),
        sa.Column("last_read", sa.Integer(), nullable=False),
        sa.Column("seconds", sa.Integer(), nullable=False),
        sa.Column("tenant_id", sa.String(length=32), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_quotes_company_id"), "quotes", ["company_id"], unique=False
    )
    op.create_index(op.f("ix_quotes_tenant_id"), "quotes", ["tenant_id"], unique=False)
    op.create_table(
        "snapshots",
        sa.Column("company_id", sa.String(length=32), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("tenant_id", sa.String(length=32), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_snapshots_company_id"), "snapshots", ["company_id"], unique=False
    )
    op.create_index(
        op.f("ix_snapshots_tenant_id"), "snapshots", ["tenant_id"], unique=False
    )
    op.create_table(
        "messages",
        sa.Column("company_id", sa.String(length=32), nullable=False),
        sa.Column("contact_id", sa.String(length=32), nullable=False),
        sa.Column("channel", sa.Text(), nullable=False),
        sa.Column("draft", sa.Text(), nullable=False),
        sa.Column("due", sa.Integer(), nullable=False),
        sa.Column("step", sa.Integer(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("opened", sa.Integer(), nullable=False),
        sa.Column("token", sa.Text(), nullable=False),
        sa.Column("tenant_id", sa.String(length=32), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["company_id"], ["companies.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["contact_id"], ["contacts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_messages_company_id"), "messages", ["company_id"], unique=False
    )
    op.create_index(
        op.f("ix_messages_contact_id"), "messages", ["contact_id"], unique=False
    )
    op.create_index(
        op.f("ix_messages_tenant_id"), "messages", ["tenant_id"], unique=False
    )
    op.create_table(
        "quote_items",
        sa.Column("quote_id", sa.String(length=32), nullable=False),
        sa.Column("sku_id", sa.String(length=32), nullable=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("image", sa.Text(), nullable=False),
        sa.Column("material", sa.Text(), nullable=False),
        sa.Column("qty", sa.Integer(), nullable=False),
        sa.Column("price", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("unit_cost", sa.Numeric(precision=22, scale=8), nullable=False),
        sa.Column("tenant_id", sa.String(length=32), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["quote_id"], ["quotes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["sku_id"], ["sourcing_skus.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_quote_items_quote_id"), "quote_items", ["quote_id"], unique=False
    )
    op.create_index(
        op.f("ix_quote_items_sku_id"), "quote_items", ["sku_id"], unique=False
    )
    op.create_index(
        op.f("ix_quote_items_tenant_id"), "quote_items", ["tenant_id"], unique=False
    )
    op.create_table(
        "visits",
        sa.Column("quote_id", sa.String(length=32), nullable=False),
        sa.Column("seconds", sa.Integer(), nullable=False),
        sa.Column("notified", sa.Boolean(), nullable=False),
        sa.Column("tenant_id", sa.String(length=32), nullable=False),
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(["quote_id"], ["quotes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_visits_quote_id"), "visits", ["quote_id"], unique=False)
    op.create_index(op.f("ix_visits_tenant_id"), "visits", ["tenant_id"], unique=False)
    if op.get_bind().dialect.name == "postgresql":
        for name in TENANT_TABLES:
            op.execute(f"ALTER TABLE {name} ENABLE ROW LEVEL SECURITY")
            op.execute(f"ALTER TABLE {name} FORCE ROW LEVEL SECURITY")
            condition = "tenant_id = current_setting('studio.tenant', true)"
            op.execute(
                f"CREATE POLICY tenant_scope ON {name} USING ({condition}) WITH CHECK ({condition})"
            )


def downgrade():
    op.drop_index(op.f("ix_visits_tenant_id"), table_name="visits")
    op.drop_index(op.f("ix_visits_quote_id"), table_name="visits")
    op.drop_table("visits")
    op.drop_index(op.f("ix_quote_items_tenant_id"), table_name="quote_items")
    op.drop_index(op.f("ix_quote_items_sku_id"), table_name="quote_items")
    op.drop_index(op.f("ix_quote_items_quote_id"), table_name="quote_items")
    op.drop_table("quote_items")
    op.drop_index(op.f("ix_messages_tenant_id"), table_name="messages")
    op.drop_index(op.f("ix_messages_contact_id"), table_name="messages")
    op.drop_index(op.f("ix_messages_company_id"), table_name="messages")
    op.drop_table("messages")
    op.drop_index(op.f("ix_snapshots_tenant_id"), table_name="snapshots")
    op.drop_index(op.f("ix_snapshots_company_id"), table_name="snapshots")
    op.drop_table("snapshots")
    op.drop_index(op.f("ix_quotes_tenant_id"), table_name="quotes")
    op.drop_index(op.f("ix_quotes_company_id"), table_name="quotes")
    op.drop_table("quotes")
    op.drop_index(op.f("ix_price_tiers_tenant_id"), table_name="price_tiers")
    op.drop_index(op.f("ix_price_tiers_sku_id"), table_name="price_tiers")
    op.drop_table("price_tiers")
    op.drop_index(op.f("ix_original_fields_tenant_id"), table_name="original_fields")
    op.drop_index(op.f("ix_original_fields_batch_id"), table_name="original_fields")
    op.drop_table("original_fields")
    op.drop_index(op.f("ix_events_tenant_id"), table_name="events")
    op.drop_index(op.f("ix_events_company_id"), table_name="events")
    op.drop_table("events")
    op.drop_index(op.f("ix_contacts_tenant_id"), table_name="contacts")
    op.drop_index(op.f("ix_contacts_company_id"), table_name="contacts")
    op.drop_table("contacts")
    op.drop_index(op.f("ix_alerts_tenant_id"), table_name="alerts")
    op.drop_index(op.f("ix_alerts_monitor_id"), table_name="alerts")
    op.drop_table("alerts")
    op.drop_index(op.f("ix_sourcing_skus_tenant_id"), table_name="sourcing_skus")
    op.drop_table("sourcing_skus")
    op.drop_index(op.f("ix_secrets_tenant_id"), table_name="secrets")
    op.drop_table("secrets")
    op.drop_index(op.f("ix_monitors_tenant_id"), table_name="monitors")
    op.drop_table("monitors")
    op.drop_index(op.f("ix_members_tenant_id"), table_name="members")
    op.drop_index(op.f("ix_members_account_id"), table_name="members")
    op.drop_table("members")
    op.drop_index(op.f("ix_import_batches_tenant_id"), table_name="import_batches")
    op.drop_table("import_batches")
    op.drop_index(op.f("ix_handles_tenant_id"), table_name="handles")
    op.drop_table("handles")
    op.drop_index(op.f("ix_credit_ledgers_tenant_id"), table_name="credit_ledgers")
    op.drop_table("credit_ledgers")
    op.drop_index(op.f("ix_companies_tenant_id"), table_name="companies")
    op.drop_table("companies")
    op.drop_index(op.f("ix_billing_events_tenant_id"), table_name="billing_events")
    op.drop_table("billing_events")
    op.drop_table("tenants")
    op.drop_table("accounts")
