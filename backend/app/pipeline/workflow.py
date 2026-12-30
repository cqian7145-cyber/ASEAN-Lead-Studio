"""One bounded transition per lease. No collection or CRM write in the API request."""
import asyncio
import logging

from sqlalchemy import or_, select, update

from app.core.auth import debit, renew
from app.core.db import Session, add, bind, get, query
from app.models import Alert, Company, Tenant, now, uid

from .discovery import identify, search
from .governance import audit, suppressed
from .intelligence import research
from .models import Research, Run, Source, Task, WorkflowEvent
from .twenty import Conflict, synchronize


async def enqueue(db,action,key,task=None,company=None):
 obj=await db.scalar(query(db,Run).filter_by(key=key))
 if obj:return obj
 run=await add(db,Run,key=key,company_id=company,task_id=task,action=action)
 await add(db,WorkflowEvent,run_id=run.id,phase="queued",detail=action)
 return run

async def process(db,run):
 if run.action in ("sync","pull"):
  stage=await synchronize(db,run.company_id,run.action=="pull")
  return "done",stage
 task=await get(db,Task,run.task_id)
 if task.status in ("paused","cancelled"):return task.status,task.status
 if run.action=="discovery":
  if task.provider not in ("import","gosom"):
   if task.spent>=task.budget:raise ValueError("budget")
   await debit(db,"search",task.provider)
   task.spent+=1
   await search(db,task)
  sources=list(await db.scalars(query(db,Source).filter_by(task_id=task.id)))
  if task.provider=="google":
   task.status="needs_sources" if sources else "done"
   return "done",task.status
  for row in sources:
   c=await identify(db,task,row)
   check=await db.scalar(query(db,Research).filter_by(task_id=task.id,company_id=c.id))
   if check.state=="pending":await enqueue(db,"research",task.id+":"+c.id,task.id,c.id)
  task.status="running"
  await settle(db,task)
  return "done",str(len(sources))
 if run.action=="research":
  c=await get(db,Company,run.company_id)
  record=await db.scalar(query(db,Research).filter_by(task_id=task.id,company_id=c.id))
  if await suppressed(db,c.id):record.state="suppressed"
  if record.state=="pending":
   await research(db,task,c)
   record.state="done"
  await settle(db,task)
  return "done",record.state
 raise ValueError("Unknown transition")

async def settle(db,task):
 await db.flush()
 await db.refresh(task,["status"],with_for_update=True)
 if task.status in ("paused","cancelled"):return
 states=list(await db.scalars(query(db,Research).filter_by(task_id=task.id).with_only_columns(Research.state)))
 if "pending" not in states:
  task.status="failed" if "failed" in states else "done"
  await add(db,Alert,text=f"任务 {task.id[:8]} · {task.status} · {states.count('done')} 家完成研究")

async def claim(tid):
 async with Session.begin() as db:
  await bind(db,tid)
  ready=or_(Run.state=="queued",Run.state=="running")
  rid=await db.scalar(query(db,Run).where(ready,Run.next_run<=now()).order_by(Run.next_run,Run.created_at).with_only_columns(Run.id).limit(1))
  if not rid:return None
  lease=uid()
  result=await db.execute(update(Run).where(Run.tenant_id==tid,Run.id==rid,ready,Run.next_run<=now()).values(lease=lease,state="running",next_run=now()+600))
  if result.rowcount:return rid,lease

async def step(tid):
 job=await claim(tid)
 if not job:return False
 rid,lease=job
 try:
  async with asyncio.timeout(480),Session.begin() as db:
   await bind(db,tid)
   run=await db.scalar(query(db,Run).filter_by(id=rid,lease=lease,state="running").with_for_update())
   if not run:return True
   db.info["org"]=await db.get(Tenant,tid)
   await renew(db,db.info["org"])
   run.state,run.result=await process(db,run)
   await add(db,WorkflowEvent,run_id=rid,phase=run.state,detail=run.result)
 except Exception as error:
  async with Session.begin() as db:
   await bind(db,tid)
   run=await db.scalar(query(db,Run).filter_by(id=rid,lease=lease,state="running").with_for_update())
   if not run:return True
   run.attempts+=1
   run.result=type(error).__name__
   if isinstance(error,Conflict):run.state="conflict"
   elif isinstance(error,ValueError) or getattr(error,"status_code",0) in (402,403,409) or run.attempts>3:run.state="failed"
   else:
    run.state="queued"
    run.next_run=now()+30*2**(run.attempts-1)
   if run.state!="queued" and run.task_id:
    t=await get(db,Task,run.task_id)
    if run.action=="research":
     r=await db.scalar(query(db,Research).filter_by(task_id=t.id,company_id=run.company_id))
     r.state="failed"
     r.reason=run.result
     await settle(db,t)
    elif t.status not in ("paused","cancelled"):t.status="failed"
   await add(db,WorkflowEvent,run_id=rid,phase=run.state,detail=run.result)
   await audit(db,"workflow."+run.state,rid,run.result)
 return True

async def worker():
 while True:
  try:
   async with Session.begin() as db:tenants=list(await db.scalars(select(Tenant.id)))
   busy=False
   for tid in tenants:
    if await step(tid):busy=True
   await asyncio.sleep(.15 if busy else 2)
  except Exception as exc:
   logging.error("Workflow worker error %s",type(exc).__name__)
   await asyncio.sleep(5)
if __name__=="__main__":asyncio.run(worker())
