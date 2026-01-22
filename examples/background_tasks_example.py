#!/usr/bin/env python3
"""
Example: Using Rotoger with background tasks.
"""

import asyncio
from rotoger import AsyncRotoger
import structlog


async def process_queue(queue_name, items):
    """Process a queue of items with logging."""
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        
        # Set queue context
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(queue_name=queue_name)
        
        logger.info("Queue processing started", item_count=len(items))
        
        for i, item in enumerate(items):
            try:
                # Process item
                result = await process_item(item)
                
                logger.info(
                    "Item processed",
                    item_id=item.get("id"),
                    sequence=i,
                    status="success"
                )
            except Exception as e:
                logger.error(
                    "Item processing failed",
                    item_id=item.get("id"),
                    sequence=i,
                    error=str(e),
                    exc_info=True
                )
        
        logger.info("Queue processing completed", total=len(items))


async def process_item(item):
    """Process a single item."""
    # Simulate processing
    await asyncio.sleep(0.01)
    return {"processed": True, "item_id": item.get("id")}


async def main():
    """Main function."""
    # Simulate queue items
    items = [{"id": i, "data": f"item_{i}"} for i in range(100)]
    
    # Process queue
    await process_queue("main_queue", items)


if __name__ == "__main__":
    asyncio.run(main())
