import re
from typing import Literal

from pydantic import Field, model_validator

from app.models import uid
from app.schemas import Country, Input, Money

WEIGHTS={"fit":30,"demand":25,"value":15,"reach":15,"trust":15}
STAGES=["candidate","researched","qualified","contacted","replied","needs","quoted","negotiation","won","lost"]
class Plan(Input):
 city:str
 industry:str
 persona:str
 keywords:list[str]=Field(min_length=1,max_length=8)
 local_keywords:list[str]=Field(min_length=1,max_length=8)
 categories:list[str]
 filters:list[str]
 area:str
class RequestPlan(Input):
 goal:str=Field(min_length=3,max_length=1600)
 country:Country|None=None
 city:str=""
 industry:str=""
 area:str=""
 business_type:str=""
 provider:Literal["import","gosom","directory","google","serper","tavily","searxng"]="import"
 research:Literal["provided","direct","crawl4ai"]="provided"
 weights:dict[str,int]=Field(default_factory=lambda:WEIGHTS.copy())
 max_results:int=Field(20,ge=1,le=100)
 budget:int=Field(25,ge=0,le=500)
 model:bool=False
 run_key:str=Field(default_factory=uid,min_length=5,max_length=100)
 @model_validator(mode="after")
 def weights_valid(self):
  if set(self.weights)!=set(WEIGHTS) or sum(self.weights.values())!=100 or min(self.weights.values())<0:raise ValueError("五项权重之和必须为 100")
  return self
class Catalog(Input):
 name:str=Field(min_length=1,max_length=180)
 market:Country
 sku_id:str|None=None
 category:str=""
 image:str=""
 specs:str=""
 selling_points:str=""
 restrictions:str=""
 expected_price:Money=0
 currency:str=Field("USD",pattern="^[A-Z]{3}$")
class Review(Input):
 companies:list[str]=Field(min_length=1,max_length=100)
 task_id:str
 sync:bool=False
class ContactRule(Input):
 status:Literal["allowed","unsubscribed","refused","blocked"]
 reason:str=Field(min_length=2,max_length=500)
class Stage(Input):
 stage:Literal["qualified","contacted","replied","needs","quoted","negotiation","won","lost"]
 note:str=Field("",max_length=2000)
class Compose(Input):
 product_id:str|None=None
 channel:Literal["email","whatsapp","linkedin","recommendation","quote","followup","translate"]
 language:str=Field("English",max_length=40)
 context:str=Field("",max_length=3000)
 model:bool=False
class DraftEdit(Input):
 body:str=Field(min_length=1,max_length=10000)
 approve:bool=False
class TwentySetup(Input):
 token:str=Field(min_length=8,max_length=2048)
 mapping:dict[str,str]=Field(default_factory=dict)
 stages:dict[str,str]
 @model_validator(mode="after")
 def valid_mapping(self):
  if set(self.stages)!=set(STAGES[2:]) or len(set(self.stages.values()))!=8 or not all(re.fullmatch('[A-Za-z0-9_]+',v) for v in self.stages.values()):raise ValueError("请为 8 个阶段配置不同的 Twenty 枚举值")
  if not set(self.mapping).issubset({"country","city","score","studioId","industry"}) or any(not re.fullmatch(r"[a-z][A-Za-z0-9]{1,60}",v) or v in {"id","name","domainName","address","createdBy","updatedBy"} for v in self.mapping.values()):raise ValueError("无效的自定义字段映射")
  return self
class SemanticMatch(Input):
 product_id:str
 evidence_ids:list[str]=Field(min_length=1,max_length=6)
 reason:str=Field(min_length=1,max_length=500)
class Inference(Input):
 matches:list[SemanticMatch]=Field(max_length=12)
 relevant_evidence:list[str]=Field(max_length=8)
 procurement_scenario:str
 recommendation:str
 uncertainty:str
 evidence_ids:list[str]=Field(min_length=1,max_length=10)
class Reply(Input):
 body:str=Field(min_length=1,max_length=5000)
class Independent(Input):
 name:str=Field(min_length=1)
 website:str=Field(min_length=1)
 source_url:str=Field(min_length=1)
 evidence:str=Field(min_length=1)
 authorized:bool
