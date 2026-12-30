"""Supplier directory and links. No DDL or UPDATE on existing sourcing tables."""
import sqlalchemy as sa
from alembic import op

revision="0003_suppliers"
down_revision="0002_intelligence"

def base():
 return [sa.Column("id",sa.String(32),primary_key=True),sa.Column("created_at",sa.BigInteger(),nullable=False),sa.Column("updated_at",sa.Integer(),nullable=False),sa.Column("tenant_id",sa.String(32),sa.ForeignKey("tenants.id",ondelete="CASCADE"),nullable=False,index=True)]

def upgrade():
 op.create_table("suppliers",*base(),sa.Column("name",sa.Text(),nullable=False),sa.Column("identity",sa.Text(),nullable=False),sa.UniqueConstraint("tenant_id","identity"))
 op.create_table("supplier_skus",*base(),sa.Column("sku_id",sa.String(32),sa.ForeignKey("sourcing_skus.id",ondelete="CASCADE"),nullable=False,index=True),sa.Column("supplier_id",sa.String(32),sa.ForeignKey("suppliers.id",ondelete="CASCADE"),nullable=False,index=True),sa.UniqueConstraint("tenant_id","sku_id"))
 if op.get_bind().dialect.name=="postgresql":
  for name in ("suppliers","supplier_skus"):
   op.execute(f"ALTER TABLE {name} ENABLE ROW LEVEL SECURITY")
   op.execute(f"ALTER TABLE {name} FORCE ROW LEVEL SECURITY")
   condition="tenant_id = current_setting('studio.tenant', true)"
   op.execute(f"CREATE POLICY tenant_scope ON {name} USING ({condition}) WITH CHECK ({condition})")

def downgrade():
 op.drop_table("supplier_skus")
 op.drop_table("suppliers")
