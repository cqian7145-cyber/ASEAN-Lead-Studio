"""Intelligence and CRM projections. Existing companies remain the identity anchors."""
from sqlalchemy import JSON, Column, Index, String, UniqueConstraint

from app.models import Base, Owned, flag, integer, now, num, ref, txt


def doc():return Column(JSON,nullable=False,default=dict)
def unique(*columns):return UniqueConstraint("tenant_id",*columns)
class Record(Owned,Base):
 __abstract__=True
 updated_at=Column(integer().type,default=now,onupdate=now,nullable=False)

class Supplier(Record):
 __tablename__="suppliers"
 name=txt()
 identity=txt()
 __table_args__=(unique("identity"),)

class Supply(Record):
 __tablename__="supplier_skus"
 supplier_id=ref("suppliers")
 sku_id=ref("sourcing_skus")
 __table_args__=(unique("sku_id"),)

class Product(Record):
 __tablename__="products"
 sku_id=ref("sourcing_skus",True)
 name=txt()
 category=txt()
 image=txt()
 specs=txt()
 market=txt()
 selling_points=txt()
 restrictions=txt()
 expected_price=num()
 currency=txt()
 __table_args__=(unique("name","market"),)

class Task(Record):
 __tablename__="discovery_tasks"
 goal=txt()
 country=txt()
 city=txt()
 plan=doc()
 provider=txt()
 research=txt()
 weights=doc()
 max_results=integer()
 budget=integer()
 spent=integer()
 status=txt("draft")
 run_key=Column(String(100),nullable=False)
 __table_args__=(unique("run_key"),)

class Run(Record):
 __tablename__="workflow_runs"
 task_id=ref("discovery_tasks",True)
 company_id=ref("companies",True)
 action=txt()
 state=txt("queued")
 attempts=integer()
 next_run=integer(now)
 lease=txt()
 result=txt()
 key=txt()
 __table_args__=(unique("key"),Index("ix_run_ready","tenant_id","state","next_run"),)

class WorkflowEvent(Record):
 __tablename__="workflow_events"
 run_id=ref("workflow_runs")
 phase=txt()
 detail=txt()

class Source(Record):
 __tablename__="company_sources"
 task_id=ref("discovery_tasks")
 company_id=ref("companies",True)
 provider=txt()
 external_id=txt()
 url=txt()
 name=txt()
 address=txt()
 telephone=txt()
 rating=txt()
 source_key=txt()
 raw=doc()
 __table_args__=(unique("task_id","source_key"),Index("ix_source_identity","tenant_id","provider","external_id"),)

class Research(Record):
 __tablename__="research_tasks"
 task_id=ref("discovery_tasks")
 company_id=ref("companies")
 state=txt("pending")
 reason=txt()
 __table_args__=(unique("task_id","company_id"),)

class Evidence(Record):
 __tablename__="company_evidence"
 company_id=ref("companies")
 task_id=ref("discovery_tasks")
 url=txt()
 excerpt=txt()
 confidence=num()
 category=txt()
 verified=flag()
 kind=txt("extracted")
 fingerprint=txt()
 __table_args__=(unique("task_id","company_id","fingerprint"),)

class Intel(Record):
 __tablename__="company_intelligence"
 company_id=ref("companies")
 task_id=ref("discovery_tasks")
 facts=doc()
 hypotheses=doc()
 unknown=doc()
 __table_args__=(unique("company_id","task_id"),)

class Score(Record):
 __tablename__="lead_scores"
 company_id=ref("companies")
 task_id=ref("discovery_tasks")
 value=Column(integer().type,nullable=True)
 grade=txt()
 reasons=doc()
 version=txt("qualify-1.0")

class Match(Record):
 __tablename__="product_lead_matches"
 task_id=ref("discovery_tasks")
 company_id=ref("companies")
 product_id=ref("products")
 confidence=num()
 reason=txt()
 scenario=txt()
 pitch=txt()
 evidence_ids=doc()
 __table_args__=(unique("task_id","company_id","product_id"),)

class Preference(Record):
 __tablename__="contact_preferences"
 company_id=ref("companies")
 status=txt()
 reason=txt()
 __table_args__=(unique("company_id"),)

class Connection(Record):
 __tablename__="crm_connections"
 endpoint=txt()
 mapping=doc()
 stages=doc()
 active=flag()
 __table_args__=(unique("endpoint"),)

class Sync(Record):
 __tablename__="crm_sync_records"
 company_id=ref("companies")
 kind=txt()
 local_id=txt()
 external_id=txt()
 remote_version=txt()
 state=txt("pending")
 __table_args__=(unique("kind","local_id"),unique("kind","external_id"))

class Deal(Record):
 __tablename__="opportunities"
 company_id=ref("companies")
 task_id=ref("discovery_tasks")
 stage=txt("qualified")
 origin=txt("studio")
 outcome=txt()
 proposed=txt()
 __table_args__=(unique("company_id"),)

class Outreach(Record):
 __tablename__="outreach_drafts"
 company_id=ref("companies")
 product_id=ref("products",True)
 channel=txt()
 language=txt()
 body=txt()
 state=txt("draft")
 source=txt()
 evidence_ids=doc()

class Audit(Record):
 __tablename__="audit_logs"
 actor=txt()
 action=txt()
 target=txt()
 detail=txt()

class Usage(Record):
 __tablename__="ai_usage"
 task_id=ref("discovery_tasks",True)
 version=txt()
 model=txt()
 ledger_id=ref("credit_ledgers")
