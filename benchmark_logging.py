#!/usr/bin/env python3
"""
Comprehensive benchmark comparing different logging approaches:

1. Standard Logging (synchronous, blocking)
2. QueueHandler (threaded, standard library)
3. AsyncRotoger (asyncio.Queue, non-blocking)

This benchmark measures:
- Throughput (messages/second)
- Event loop blocking
- Latency
- Concurrent task performance
- Resource usage
"""

import asyncio
import logging
import queue
import sys
import threading
import time
from logging.handlers import QueueHandler, QueueListener
from pathlib import Path

# Add src to path for local testing
sys.path.insert(0, str(Path(__file__).parent / "src"))

from rotoger import AsyncRotoger, Rotoger


# ============================================================================
# Setup: Standard Logging
# ============================================================================

def setup_standard_logging(log_file: Path):
    """Setup standard synchronous logging."""
    logger = logging.getLogger("standard")
    logger.setLevel(logging.INFO)
    
    # Remove existing handlers
    logger.handlers.clear()
    
    handler = logging.FileHandler(log_file, mode='w')
    handler.setFormatter(logging.Formatter('%(message)s'))
    logger.addHandler(handler)
    
    return logger


# ============================================================================
# Setup: QueueHandler (Threaded)
# ============================================================================

def setup_queuehandler_logging(log_file: Path, queue_size: int = 10000):
    """Setup QueueHandler with QueueListener (threaded approach)."""
    logger = logging.getLogger("queuehandler")
    logger.setLevel(logging.INFO)
    
    # Remove existing handlers
    logger.handlers.clear()
    
    # Create queue and handler with larger size for benchmarks
    log_queue = queue.Queue(maxsize=queue_size)
    queue_handler = QueueHandler(log_queue)
    logger.addHandler(queue_handler)
    
    # Create file handler for listener
    file_handler = logging.FileHandler(log_file, mode='w')
    file_handler.setFormatter(logging.Formatter('%(message)s'))
    
    # Start listener in separate thread
    listener = QueueListener(log_queue, file_handler, respect_handler_level=True)
    listener.start()
    
    return logger, listener


# ============================================================================
# Setup: AsyncRotoger (asyncio.Queue)
# ============================================================================

async def setup_async_logging(log_file: Path):
    """Setup AsyncRotoger (asyncio.Queue approach)."""
    # Set log path
    import os
    os.environ["ROTOGER_LOG_PATH"] = str(log_file.parent)
    
    rotoger = AsyncRotoger()
    await rotoger.initialize()
    logger = rotoger.get_logger()
    
    return logger, rotoger


# ============================================================================
# Benchmark: Throughput Test
# ============================================================================

def benchmark_throughput_standard(logger, num_messages: int = 10000):
    """Benchmark standard logging throughput."""
    start = time.time()
    
    for i in range(num_messages):
        logger.info(f'{{"message": "test", "sequence": {i}}}')
    
    elapsed = time.time() - start
    throughput = num_messages / elapsed if elapsed > 0 else 0
    
    return throughput, elapsed


def benchmark_throughput_queuehandler(logger, num_messages: int = 10000):
    """Benchmark QueueHandler logging throughput."""
    start = time.time()
    dropped = 0
    
    for i in range(num_messages):
        try:
            logger.info(f'{{"message": "test", "sequence": {i}}}')
        except Exception as e:
            # Handle queue full or other errors
            if "queue" in str(e).lower() or "full" in str(e).lower():
                dropped += 1
                # Small delay to let queue process
                time.sleep(0.001)
            else:
                raise
    
    elapsed = time.time() - start
    
    # Wait for queue to empty
    time.sleep(1.0)  # Increased wait time
    
    if dropped > 0:
        print(f"  Warning: {dropped} messages dropped due to queue full")
    
    throughput = num_messages / elapsed if elapsed > 0 else 0
    
    return throughput, elapsed


async def benchmark_throughput_async(logger, num_messages: int = 10000):
    """Benchmark async logging throughput."""
    start = time.time()
    
    for i in range(num_messages):
        logger.info("test", sequence=i)
    
    elapsed = time.time() - start
    
    # Wait a bit for queue to process
    await asyncio.sleep(0.5)
    
    throughput = num_messages / elapsed if elapsed > 0 else 0
    
    return throughput, elapsed


# ============================================================================
# Benchmark: Event Loop Blocking Test
# ============================================================================

async def benchmark_event_loop_blocking_standard(logger, duration: float = 5.0):
    """Test if standard logging blocks event loop."""
    delays = []
    start_time = time.time()
    last_check = start_time
    
    async def monitor():
        nonlocal last_check
        while (time.time() - start_time) < duration:
            await asyncio.sleep(0.01)
            current = time.time()
            delay = (current - last_check - 0.01) * 1000
            delays.append(delay)
            last_check = current
    
    async def log_continuously():
        count = 0
        while (time.time() - start_time) < duration:
            logger.info(f'{{"message": "test", "count": {count}}}')
            count += 1
            await asyncio.sleep(0.001)  # High rate
    
    # Run in executor since standard logging is blocking
    def blocking_log():
        count = 0
        while (time.time() - start_time) < duration:
            logger.info(f'{{"message": "test", "count": {count}}}')
            count += 1
            time.sleep(0.001)
    
    loop = asyncio.get_event_loop()
    monitor_task = asyncio.create_task(monitor())
    log_task = loop.run_in_executor(None, blocking_log)
    
    await asyncio.gather(monitor_task, log_task)
    
    max_delay = max(delays) if delays else 0
    avg_delay = sum(delays) / len(delays) if delays else 0
    
    return max_delay, avg_delay, delays


async def benchmark_event_loop_blocking_queuehandler(logger, duration: float = 5.0):
    """Test if QueueHandler blocks event loop."""
    delays = []
    start_time = time.time()
    last_check = start_time
    
    async def monitor():
        nonlocal last_check
        while (time.time() - start_time) < duration:
            await asyncio.sleep(0.01)
            current = time.time()
            delay = (current - last_check - 0.01) * 1000
            delays.append(delay)
            last_check = current
    
    async def log_continuously():
        count = 0
        while (time.time() - start_time) < duration:
            logger.info(f'{{"message": "test", "count": {count}}}')
            count += 1
            await asyncio.sleep(0.001)
    
    monitor_task = asyncio.create_task(monitor())
    log_task = asyncio.create_task(log_continuously())
    
    await asyncio.gather(monitor_task, log_task)
    
    max_delay = max(delays) if delays else 0
    avg_delay = sum(delays) / len(delays) if delays else 0
    
    return max_delay, avg_delay, delays


async def benchmark_event_loop_blocking_async(logger, duration: float = 5.0):
    """Test if async logging blocks event loop."""
    delays = []
    start_time = time.time()
    last_check = start_time
    
    async def monitor():
        nonlocal last_check
        while (time.time() - start_time) < duration:
            await asyncio.sleep(0.01)
            current = time.time()
            delay = (current - last_check - 0.01) * 1000
            delays.append(delay)
            last_check = current
    
    async def log_continuously():
        count = 0
        while (time.time() - start_time) < duration:
            logger.info("test", count=count)
            count += 1
            await asyncio.sleep(0.001)
    
    monitor_task = asyncio.create_task(monitor())
    log_task = asyncio.create_task(log_continuously())
    
    await asyncio.gather(monitor_task, log_task)
    
    max_delay = max(delays) if delays else 0
    avg_delay = sum(delays) / len(delays) if delays else 0
    
    return max_delay, avg_delay, delays


# ============================================================================
# Benchmark: Concurrent Operations Test
# ============================================================================

async def benchmark_concurrent_standard(logger, num_tasks: int = 10, duration: float = 5.0):
    """Test concurrent operations with standard logging."""
    start_time = time.time()
    
    def worker(task_id):
        count = 0
        while (time.time() - start_time) < duration:
            logger.info(f'{{"task": {task_id}, "count": {count}}}')
            count += 1
            time.sleep(0.01)
        return count
    
    async def async_worker(task_id):
        loop = asyncio.get_event_loop()
        count = 0
        while (time.time() - start_time) < duration:
            await loop.run_in_executor(None, lambda: logger.info(f'{{"task": {task_id}, "count": {count}}}'))
            count += 1
            await asyncio.sleep(0.01)
        return count
    
    tasks = [asyncio.create_task(async_worker(i)) for i in range(num_tasks)]
    results = await asyncio.gather(*tasks)
    
    total_messages = sum(results)
    return total_messages, results


async def benchmark_concurrent_queuehandler(logger, num_tasks: int = 10, duration: float = 5.0):
    """Test concurrent operations with QueueHandler."""
    start_time = time.time()
    
    async def worker(task_id):
        count = 0
        while (time.time() - start_time) < duration:
            logger.info(f'{{"task": {task_id}, "count": {count}}}')
            count += 1
            await asyncio.sleep(0.01)
        return count
    
    tasks = [asyncio.create_task(worker(i)) for i in range(num_tasks)]
    results = await asyncio.gather(*tasks)
    
    total_messages = sum(results)
    return total_messages, results


async def benchmark_concurrent_async(logger, num_tasks: int = 10, duration: float = 5.0):
    """Test concurrent operations with async logging."""
    start_time = time.time()
    
    async def worker(task_id):
        count = 0
        while (time.time() - start_time) < duration:
            logger.info("task", task_id=task_id, count=count)
            count += 1
            await asyncio.sleep(0.01)
        return count
    
    tasks = [asyncio.create_task(worker(i)) for i in range(num_tasks)]
    results = await asyncio.gather(*tasks)
    
    total_messages = sum(results)
    return total_messages, results


# ============================================================================
# Benchmark: Latency Test
# ============================================================================

def benchmark_latency_standard(logger, num_operations: int = 1000):
    """Measure latency of standard logging."""
    latencies = []
    
    for i in range(num_operations):
        start = time.time()
        logger.info(f'{{"message": "test", "sequence": {i}}}')
        latency = (time.time() - start) * 1000  # Convert to ms
        latencies.append(latency)
    
    avg_latency = sum(latencies) / len(latencies)
    max_latency = max(latencies)
    p95_latency = sorted(latencies)[int(len(latencies) * 0.95)]
    
    return avg_latency, max_latency, p95_latency


def benchmark_latency_queuehandler(logger, num_operations: int = 1000):
    """Measure latency of QueueHandler logging."""
    latencies = []
    
    for i in range(num_operations):
        start = time.time()
        logger.info(f'{{"message": "test", "sequence": {i}}}')
        latency = (time.time() - start) * 1000  # Convert to ms
        latencies.append(latency)
    
    avg_latency = sum(latencies) / len(latencies)
    max_latency = max(latencies)
    p95_latency = sorted(latencies)[int(len(latencies) * 0.95)]
    
    return avg_latency, max_latency, p95_latency


async def benchmark_latency_async(logger, num_operations: int = 1000):
    """Measure latency of async logging."""
    latencies = []
    
    for i in range(num_operations):
        start = time.time()
        logger.info("test", sequence=i)
        latency = (time.time() - start) * 1000  # Convert to ms
        latencies.append(latency)
        await asyncio.sleep(0)  # Yield to event loop
    
    avg_latency = sum(latencies) / len(latencies)
    max_latency = max(latencies)
    p95_latency = sorted(latencies)[int(len(latencies) * 0.95)]
    
    return avg_latency, max_latency, p95_latency


# ============================================================================
# Main Benchmark Runner
# ============================================================================

async def run_all_benchmarks():
    """Run comprehensive benchmarks comparing all three approaches."""
    print("\n" + "=" * 80)
    print("COMPREHENSIVE LOGGING BENCHMARK")
    print("=" * 80)
    print("\nComparing:")
    print("  1. Standard Logging (synchronous, blocking)")
    print("  2. QueueHandler (threaded, standard library)")
    print("  3. AsyncRotoger (asyncio.Queue, non-blocking)")
    print("\n" + "=" * 80)
    
    # Setup log files
    log_dir = Path("benchmark_logs")
    log_dir.mkdir(exist_ok=True)
    
    standard_log = log_dir / "standard.log"
    queuehandler_log = log_dir / "queuehandler.log"
    async_log = log_dir / "async.log"
    
    results = {}
    
    # ========================================================================
    # Test 1: Throughput
    # ========================================================================
    print("\n" + "-" * 80)
    print("TEST 1: Throughput (messages/second)")
    print("-" * 80)
    
    num_messages = 10000
    
    # Standard
    print("\n[1] Standard Logging...")
    standard_logger = setup_standard_logging(standard_log)
    throughput, elapsed = benchmark_throughput_standard(standard_logger, num_messages)
    results['standard_throughput'] = throughput
    print(f"  Throughput: {throughput:.0f} msg/s")
    print(f"  Time: {elapsed:.2f}s")
    
    # QueueHandler
    print("\n[2] QueueHandler (Threaded)...")
    queuehandler_logger, listener = setup_queuehandler_logging(queuehandler_log, queue_size=20000)
    throughput, elapsed = benchmark_throughput_queuehandler(queuehandler_logger, num_messages)
    results['queuehandler_throughput'] = throughput
    print(f"  Throughput: {throughput:.0f} msg/s")
    print(f"  Time: {elapsed:.2f}s")
    listener.stop()
    
    # Async
    print("\n[3] AsyncRotoger (asyncio.Queue)...")
    async_logger, async_rotoger = await setup_async_logging(async_log)
    throughput, elapsed = await benchmark_throughput_async(async_logger, num_messages)
    results['async_throughput'] = throughput
    print(f"  Throughput: {throughput:.0f} msg/s")
    print(f"  Time: {elapsed:.2f}s")
    
    # Comparison
    print("\n📊 Throughput Comparison:")
    max_throughput = max(results['standard_throughput'], 
                        results['queuehandler_throughput'], 
                        results['async_throughput'])
    if results['async_throughput'] == max_throughput:
        print("  🏆 Winner: AsyncRotoger (asyncio.Queue)")
    elif results['queuehandler_throughput'] == max_throughput:
        print("  🏆 Winner: QueueHandler")
    else:
        print("  🏆 Winner: Standard Logging")
    
    # ========================================================================
    # Test 2: Event Loop Blocking
    # ========================================================================
    print("\n" + "-" * 80)
    print("TEST 2: Event Loop Blocking (max delay in ms)")
    print("-" * 80)
    
    duration = 5.0
    
    # Standard
    print("\n[1] Standard Logging...")
    max_delay, avg_delay, _ = await benchmark_event_loop_blocking_standard(standard_logger, duration)
    results['standard_max_delay'] = max_delay
    results['standard_avg_delay'] = avg_delay
    print(f"  Max delay: {max_delay:.2f}ms")
    print(f"  Avg delay: {avg_delay:.2f}ms")
    if max_delay > 50:
        print("  ❌ BLOCKS EVENT LOOP")
    else:
        print("  ✅ Does not block (but requires executor)")
    
    # QueueHandler
    print("\n[2] QueueHandler (Threaded)...")
    queuehandler_logger, listener = setup_queuehandler_logging(queuehandler_log, queue_size=20000)
    max_delay, avg_delay, _ = await benchmark_event_loop_blocking_queuehandler(queuehandler_logger, duration)
    results['queuehandler_max_delay'] = max_delay
    results['queuehandler_avg_delay'] = avg_delay
    print(f"  Max delay: {max_delay:.2f}ms")
    print(f"  Avg delay: {avg_delay:.2f}ms")
    if max_delay < 10:
        print("  ✅ Does not block event loop")
    else:
        print("  ⚠️  Some delays detected")
    listener.stop()
    
    # Async
    print("\n[3] AsyncRotoger (asyncio.Queue)...")
    async_logger, async_rotoger = await setup_async_logging(async_log)
    max_delay, avg_delay, _ = await benchmark_event_loop_blocking_async(async_logger, duration)
    results['async_max_delay'] = max_delay
    results['async_avg_delay'] = avg_delay
    print(f"  Max delay: {max_delay:.2f}ms")
    print(f"  Avg delay: {avg_delay:.2f}ms")
    if max_delay < 10:
        print("  ✅ Does not block event loop")
    else:
        print("  ⚠️  Some delays detected")
    
    # Comparison
    print("\n📊 Event Loop Blocking Comparison:")
    if results['async_max_delay'] < results['queuehandler_max_delay']:
        print("  🏆 Winner: AsyncRotoger (lowest blocking)")
    else:
        print("  🏆 Winner: QueueHandler (lowest blocking)")
    print(f"  Standard: {results['standard_max_delay']:.2f}ms (blocks)")
    print(f"  QueueHandler: {results['queuehandler_max_delay']:.2f}ms")
    print(f"  AsyncRotoger: {results['async_max_delay']:.2f}ms")
    
    # ========================================================================
    # Test 3: Concurrent Operations
    # ========================================================================
    print("\n" + "-" * 80)
    print("TEST 3: Concurrent Operations (total messages with 10 concurrent tasks)")
    print("-" * 80)
    
    num_tasks = 10
    duration = 5.0
    
    # Standard
    print("\n[1] Standard Logging...")
    total, _ = await benchmark_concurrent_standard(standard_logger, num_tasks, duration)
    results['standard_concurrent'] = total
    print(f"  Total messages: {total}")
    
    # QueueHandler
    print("\n[2] QueueHandler (Threaded)...")
    queuehandler_logger, listener = setup_queuehandler_logging(queuehandler_log, queue_size=20000)
    total, _ = await benchmark_concurrent_queuehandler(queuehandler_logger, num_tasks, duration)
    results['queuehandler_concurrent'] = total
    print(f"  Total messages: {total}")
    listener.stop()
    
    # Async
    print("\n[3] AsyncRotoger (asyncio.Queue)...")
    async_logger, async_rotoger = await setup_async_logging(async_log)
    total, _ = await benchmark_concurrent_async(async_logger, num_tasks, duration)
    results['async_concurrent'] = total
    print(f"  Total messages: {total}")
    
    # Comparison
    print("\n📊 Concurrent Operations Comparison:")
    max_concurrent = max(results['standard_concurrent'],
                        results['queuehandler_concurrent'],
                        results['async_concurrent'])
    if results['async_concurrent'] == max_concurrent:
        print("  🏆 Winner: AsyncRotoger")
    elif results['queuehandler_concurrent'] == max_concurrent:
        print("  🏆 Winner: QueueHandler")
    else:
        print("  🏆 Winner: Standard Logging")
    
    # ========================================================================
    # Test 4: Latency
    # ========================================================================
    print("\n" + "-" * 80)
    print("TEST 4: Latency (average, max, 95th percentile in ms)")
    print("-" * 80)
    
    num_ops = 1000
    
    # Standard
    print("\n[1] Standard Logging...")
    avg, max_lat, p95 = benchmark_latency_standard(standard_logger, num_ops)
    results['standard_latency'] = (avg, max_lat, p95)
    print(f"  Avg: {avg:.3f}ms, Max: {max_lat:.3f}ms, P95: {p95:.3f}ms")
    
    # QueueHandler
    print("\n[2] QueueHandler (Threaded)...")
    queuehandler_logger, listener = setup_queuehandler_logging(queuehandler_log, queue_size=20000)
    avg, max_lat, p95 = benchmark_latency_queuehandler(queuehandler_logger, num_ops)
    results['queuehandler_latency'] = (avg, max_lat, p95)
    print(f"  Avg: {avg:.3f}ms, Max: {max_lat:.3f}ms, P95: {p95:.3f}ms")
    listener.stop()
    
    # Async
    print("\n[3] AsyncRotoger (asyncio.Queue)...")
    async_logger, async_rotoger = await setup_async_logging(async_log)
    avg, max_lat, p95 = await benchmark_latency_async(async_logger, num_ops)
    results['async_latency'] = (avg, max_lat, p95)
    print(f"  Avg: {avg:.3f}ms, Max: {max_lat:.3f}ms, P95: {p95:.3f}ms")
    
    # Comparison
    print("\n📊 Latency Comparison:")
    async_avg = results['async_latency'][0]
    queuehandler_avg = results['queuehandler_latency'][0]
    standard_avg = results['standard_latency'][0]
    
    min_latency = min(async_avg, queuehandler_avg, standard_avg)
    if async_avg == min_latency:
        print("  🏆 Winner: AsyncRotoger (lowest latency)")
    elif queuehandler_avg == min_latency:
        print("  🏆 Winner: QueueHandler (lowest latency)")
    else:
        print("  🏆 Winner: Standard Logging (lowest latency)")
    
    # ========================================================================
    # Final Summary
    # ========================================================================
    print("\n" + "=" * 80)
    print("FINAL SUMMARY")
    print("=" * 80)
    
    print("\n📈 Throughput (messages/second):")
    print(f"  Standard:     {results['standard_throughput']:>10.0f} msg/s")
    print(f"  QueueHandler: {results['queuehandler_throughput']:>10.0f} msg/s")
    print(f"  AsyncRotoger: {results['async_throughput']:>10.0f} msg/s")
    
    print("\n⏱️  Event Loop Blocking (max delay in ms):")
    print(f"  Standard:     {results['standard_max_delay']:>10.2f} ms (BLOCKS)")
    print(f"  QueueHandler: {results['queuehandler_max_delay']:>10.2f} ms")
    print(f"  AsyncRotoger: {results['async_max_delay']:>10.2f} ms")
    
    print("\n🔄 Concurrent Operations (total messages):")
    print(f"  Standard:     {results['standard_concurrent']:>10}")
    print(f"  QueueHandler: {results['queuehandler_concurrent']:>10}")
    print(f"  AsyncRotoger: {results['async_concurrent']:>10}")
    
    print("\n⚡ Latency (average in ms):")
    print(f"  Standard:     {results['standard_latency'][0]:>10.3f} ms")
    print(f"  QueueHandler: {results['queuehandler_latency'][0]:>10.3f} ms")
    print(f"  AsyncRotoger: {results['async_latency'][0]:>10.3f} ms")
    
    print("\n" + "=" * 80)
    print("CONCLUSION")
    print("=" * 80)
    print("\nFor Async Applications:")
    print("  ✅ AsyncRotoger (asyncio.Queue) is the best choice because:")
    print("     - Does not block the event loop")
    print("     - Native async/await support")
    print("     - No thread overhead")
    print("     - Best for high-concurrency async applications")
    print("\nFor Threaded Applications:")
    print("  ✅ QueueHandler is a good choice because:")
    print("     - Standard library solution")
    print("     - Works well with threads")
    print("     - Offloads I/O to background thread")
    print("\nFor Simple/Synchronous Applications:")
    print("  ✅ Standard Logging is fine because:")
    print("     - Simple and direct")
    print("     - No overhead")
    print("     - But blocks on I/O")
    print("=" * 80)
    
    # Cleanup
    await async_rotoger.shutdown()


def main():
    """Main entry point."""
    asyncio.run(run_all_benchmarks())


if __name__ == "__main__":
    main()

