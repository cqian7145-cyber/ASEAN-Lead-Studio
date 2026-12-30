"""Normalize supplier identities while retaining v1 display text and provenance."""
import unicodedata

from app.core.db import add, query
from app.models import SKU

from .models import Supplier, Supply


async def link(db,sku):
 existing=await db.scalar(query(db,Supply).filter_by(sku_id=sku.id))
 label=" ".join(unicodedata.normalize("NFKC",sku.supplier).split())
 if not label:
  if existing:await db.delete(existing)
  return
 key=label.casefold()
 vendor=await db.scalar(query(db,Supplier).filter_by(identity=key))
 if not vendor:vendor=await add(db,Supplier,name=label,identity=key)
 if existing:existing.supplier_id=vendor.id
 else:await add(db,Supply,supplier_id=vendor.id,sku_id=sku.id)

async def reconcile(db):
 missing=query(db,SKU).where(SKU.supplier!="",SKU.id.not_in(query(db,Supply).with_only_columns(Supply.sku_id)))
 for s in await db.scalars(missing):await link(db,s)
