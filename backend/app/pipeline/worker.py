import asyncio
import contextlib
import sys

from app.pipeline.workflow import worker
from app.services import monitors


async def main():
 if "--child" in sys.argv:
  job=asyncio.create_task(worker())
  await asyncio.to_thread(sys.stdin.buffer.read,1)
  job.cancel()
  with contextlib.suppress(asyncio.CancelledError):await job
 else:await asyncio.gather(worker(),monitors.worker())
if __name__=="__main__":asyncio.run(main())
