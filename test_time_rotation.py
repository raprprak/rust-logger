#!/usr/bin/env python3
"""
Test script for time-based rotation.

This script demonstrates time-based rotation in both sync and async versions.
Now includes event loop monitoring to verify non-blocking behavior.
"""

import asyncio
import os
import sys
import time
from pathlib import Path

# Add src to path for local testing
sys.path.insert(0, str(Path(__file__).parent / "src"))

try:
    from aioconsole import ainput
except ImportError:
    print("Warning: aioconsole not installed. Install it with: pip install aioconsole")
    print("Falling back to blocking input (this will block the event loop)")
    async def ainput(prompt=""):
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, input, prompt)

from rotoger import Rotoger, AsyncRotoger


async def event_loop_monitor(duration: float = 20.0):
    """Monitor event loop responsiveness to detect blocking."""
    start_time = time.time()
    check_interval = 0.1  # Check every 100ms
    last_check = time.time()
    max_delay = 0.0
    delay_count = 0
    
    print("\n[Event Loop Monitor] Started - checking for blocking operations...")
    
    while (time.time() - start_time) < duration:
        await asyncio.sleep(check_interval)
        current_time = time.time()
        actual_delay = current_time - last_check - check_interval
        
        if actual_delay > 0.05:  # More than 50ms delay indicates blocking
            delay_count += 1
            if actual_delay > max_delay:
                max_delay = actual_delay
            print(f"⚠️  Event loop delay detected: {actual_delay*1000:.2f}ms")
        
        last_check = current_time
    
    print(f"\n[Event Loop Monitor] Results:")
    print(f"  - Max delay: {max_delay*1000:.2f}ms")
    print(f"  - Delay events: {delay_count}")
    if max_delay < 0.01:
        print("  ✅ Event loop is NOT blocked - logging is truly async!")
    elif max_delay < 0.1:
        print("  ⚠️  Minor delays detected - acceptable for async operations")
    else:
        print("  ❌ Significant delays detected - event loop may be blocked!")


def test_sync_time_rotation():
    """Test time-based rotation in sync version."""
    print("\n" + "=" * 70)
    print("Testing Sync Version - Time-Based Rotation")
    print("=" * 70)
    
    # Set rotation interval to 5 seconds for testing
    os.environ["ROTOGER_ROTATE_INTERVAL_SECONDS"] = "5"
    os.environ["ROTOGER_LOG_MAX_BYTES"] = "0"  # Disable size-based rotation
    
    logger = Rotoger().get_logger()
    
    print("Logging messages every second for 15 seconds...")
    print("Rotation should occur every 5 seconds.\n")
    
    for i in range(15):
        logger.info(
            "Time rotation test message",
            sequence=i,
            timestamp=time.time(),
            message="This is message number {}".format(i)
        )
        print(f"  Logged message {i+1}/15")
        time.sleep(1)
    
    print("\n✓ Sync time-based rotation test completed!")
    print("Check log files - you should see rotation every 5 seconds.")


async def test_async_time_rotation():
    """Test time-based rotation in async version with event loop monitoring."""
    print("\n" + "=" * 70)
    print("Testing Async Version - Time-Based Rotation")
    print("=" * 70)
    
    # Set rotation interval to 5 seconds for testing
    os.environ["ROTOGER_ROTATE_INTERVAL_SECONDS"] = "5"
    os.environ["ROTOGER_LOG_MAX_BYTES"] = "0"  # Disable size-based rotation
    
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        
        # Start event loop monitor
        monitor_task = asyncio.create_task(event_loop_monitor(duration=20.0))
        
        print("Logging messages every second for 15 seconds...")
        print("Rotation should occur every 5 seconds.")
        print("Event loop monitor is active - checking for blocking operations.\n")
        
        try:
            for i in range(15):
                logger.info(
                    "Async time rotation test message",
                    sequence=i,
                    timestamp=time.time(),
                    message="This is async message number {}".format(i)
                )
                print(f"  Logged message {i+1}/15")
                await asyncio.sleep(1)
        finally:
            monitor_task.cancel()
            try:
                await monitor_task
            except asyncio.CancelledError:
                pass
    
    print("\n✓ Async time-based rotation test completed!")
    print("Check log files - you should see rotation every 5 seconds.")


async def test_combined_rotation_async():
    """Test combined size and time-based rotation with async version."""
    print("\n" + "=" * 70)
    print("Testing Combined Size + Time-Based Rotation (Async)")
    print("=" * 70)
    
    # Set both size and time limits
    os.environ["ROTOGER_ROTATE_INTERVAL_SECONDS"] = "10"
    os.environ["ROTOGER_LOG_MAX_BYTES"] = "1024"  # 1 KB
    
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        
        # Start event loop monitor
        monitor_task = asyncio.create_task(event_loop_monitor(duration=15.0))
        
        print("Logging large messages - rotation should occur when:")
        print("  - File size exceeds 1 KB, OR")
        print("  - 10 seconds have elapsed")
        print("Event loop monitor is active.\n")
        
        try:
            # Send large messages to trigger size-based rotation
            large_message = "X" * 200  # 200 bytes per message
            
            for i in range(20):
                logger.info(
                    "Combined rotation test",
                    sequence=i,
                    data=large_message,
                    timestamp=time.time()
                )
                print(f"  Logged message {i+1}/20")
                await asyncio.sleep(0.5)
        finally:
            monitor_task.cancel()
            try:
                await monitor_task
            except asyncio.CancelledError:
                pass
    
    print("\n✓ Combined rotation test completed!")
    print("Check log files - rotation should have occurred based on size or time.")


def test_combined_rotation():
    """Test combined size and time-based rotation (sync version)."""
    print("\n" + "=" * 70)
    print("Testing Combined Size + Time-Based Rotation (Sync)")
    print("=" * 70)
    
    # Set both size and time limits
    os.environ["ROTOGER_ROTATE_INTERVAL_SECONDS"] = "10"
    os.environ["ROTOGER_LOG_MAX_BYTES"] = "1024"  # 1 KB
    
    logger = Rotoger().get_logger()
    
    print("Logging large messages - rotation should occur when:")
    print("  - File size exceeds 1 KB, OR")
    print("  - 10 seconds have elapsed\n")
    
    # Send large messages to trigger size-based rotation
    large_message = "X" * 200  # 200 bytes per message
    
    for i in range(20):
        logger.info(
            "Combined rotation test",
            sequence=i,
            data=large_message,
            timestamp=time.time()
        )
        print(f"  Logged message {i+1}/20")
        time.sleep(0.5)
    
    print("\n✓ Combined rotation test completed!")
    print("Check log files - rotation should have occurred based on size or time.")


async def interactive_async_test():
    """Interactive async test with user input."""
    print("\n" + "=" * 70)
    print("Interactive Async Test - Time-Based Rotation")
    print("=" * 70)
    
    # Set rotation interval to 5 seconds for testing
    os.environ["ROTOGER_ROTATE_INTERVAL_SECONDS"] = "5"
    os.environ["ROTOGER_LOG_MAX_BYTES"] = "0"  # Disable size-based rotation
    
    async with AsyncRotoger() as rotoger:
        logger = rotoger.get_logger()
        
        # Start event loop monitor
        monitor_task = asyncio.create_task(event_loop_monitor(duration=60.0))
        
        # Start background logging
        logging_task = asyncio.create_task(
            background_logging_loop(logger, duration=60.0)
        )
        
        print("Background logging is active. You can type commands while logging continues.")
        print("Event loop monitor is checking for blocking operations.\n")
        print("Commands:")
        print("  'log <message>' - Send a custom log message")
        print("  'status' - Show current status")
        print("  'quit' - Exit\n")
        
        try:
            while True:
                user_input = await ainput("> ")
                command = user_input.strip().lower()
                
                if command == "quit" or command == "exit":
                    break
                elif command.startswith("log "):
                    message = user_input[4:].strip()
                    logger.info("User log message", message=message, timestamp=time.time())
                    print(f"✓ Logged: {message}")
                elif command == "status":
                    print(f"  Background logging: {'Running' if not logging_task.done() else 'Stopped'}")
                    print(f"  Monitor: {'Running' if not monitor_task.done() else 'Stopped'}")
                else:
                    print(f"Unknown command: {command}")
        finally:
            logging_task.cancel()
            monitor_task.cancel()
            try:
                await asyncio.gather(logging_task, monitor_task, return_exceptions=True)
            except Exception:
                pass


async def background_logging_loop(logger, duration: float = 60.0):
    """Background task that continuously logs messages."""
    start_time = time.time()
    count = 0
    
    while (time.time() - start_time) < duration:
        logger.info(
            "Background logging",
            message_number=count,
            timestamp=time.time()
        )
        count += 1
        await asyncio.sleep(1.0)  # Log every second


def main():
    """Run all tests."""
    if len(sys.argv) > 1:
        test_name = sys.argv[1]
        if test_name == "sync":
            test_sync_time_rotation()
        elif test_name == "async":
            asyncio.run(test_async_time_rotation())
        elif test_name == "combined":
            test_combined_rotation()
        elif test_name == "combined-async":
            asyncio.run(test_combined_rotation_async())
        elif test_name == "interactive":
            asyncio.run(interactive_async_test())
        else:
            print(f"Unknown test: {test_name}")
            print("Usage: python test_time_rotation.py [sync|async|combined|combined-async|interactive]")
    else:
        # Run all tests
        test_sync_time_rotation()
        asyncio.run(test_async_time_rotation())
        test_combined_rotation()
        asyncio.run(test_combined_rotation_async())
        print("\n✅ All time-based rotation tests completed!")


if __name__ == "__main__":
    main()



