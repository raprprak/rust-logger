#!/usr/bin/env python3
"""
Comprehensive test suite for Rust logger to verify non-blocking behavior.

Tests:
1. Event Loop Latency Monitoring
2. Concurrent Task Execution
3. Throughput Testing
4. Response Time Testing
5. Stress Testing
6. Comparison with Python Implementation
"""

import asyncio
import sys
import time
from pathlib import Path
from typing import List, Tuple

# Add src to path for local testing
sys.path.insert(0, str(Path(__file__).parent / "src"))

try:
    from rotoger_rs import PyAsyncRotatingLogger
    RUST_AVAILABLE = True
except ImportError:
    RUST_AVAILABLE = False
    print("Warning: Rust logger not available. Install with: cd rust-logger && ./build_python313.sh")
    sys.exit(1)

from rotoger import AsyncRotoger

try:
    from aioconsole import ainput
except ImportError:
    async def ainput(prompt=""):
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, input, prompt)


# ============================================================================
# Method 1: Event Loop Latency Monitoring
# ============================================================================

async def event_loop_latency_monitor_rust(logger, duration: float = 30.0, interval: float = 0.01):
    """
    Monitor event loop latency while using Rust logger.
    
    This is the most direct way to detect blocking - if the event loop
    is blocked, scheduled tasks will be delayed.
    """
    print("\n[Method 1] Event Loop Latency Monitoring (Rust Logger)")
    print("=" * 70)
    
    latencies = []
    start_time = time.time()
    last_check = time.time()
    
    print(f"Monitoring for {duration}s with {interval*1000:.1f}ms intervals...")
    
    async def log_continuously():
        count = 0
        while (time.time() - start_time) < duration:
            logger.log(20, f"Latency test message {count}", {"count": str(count)})
            count += 1
            await asyncio.sleep(0.001)  # High rate
    
    log_task = asyncio.create_task(log_continuously())
    
    while (time.time() - start_time) < duration:
        await asyncio.sleep(interval)
        current_time = time.time()
        actual_interval = current_time - last_check
        latency = (actual_interval - interval) * 1000  # Convert to ms
        
        latencies.append(latency)
        
        if latency > 5.0:  # More than 5ms delay
            print(f"  ⚠️  Latency spike: {latency:.2f}ms")
        
        last_check = current_time
    
    log_task.cancel()
    try:
        await log_task
    except asyncio.CancelledError:
        pass
    
    if latencies:
        avg_latency = sum(latencies) / len(latencies)
        max_latency = max(latencies)
        p95_latency = sorted(latencies)[int(len(latencies) * 0.95)]
        p99_latency = sorted(latencies)[int(len(latencies) * 0.99)]
        
        print(f"\nResults:")
        print(f"  Average latency: {avg_latency:.2f}ms")
        print(f"  Max latency: {max_latency:.2f}ms")
        print(f"  95th percentile: {p95_latency:.2f}ms")
        print(f"  99th percentile: {p99_latency:.2f}ms")
        
        if max_latency < 10:
            print("  ✅ Excellent - Event loop is not blocked")
        elif max_latency < 50:
            print("  ✅ Good - Minor delays acceptable")
        else:
            print("  ❌ Poor - Event loop is being blocked")
    
    return latencies


# ============================================================================
# Method 2: Concurrent Task Execution Test
# ============================================================================

async def concurrent_task_test_rust(logger, num_tasks: int = 10, duration: float = 10.0):
    """
    Test that multiple concurrent tasks can run while logging with Rust logger.
    
    If logging blocks, other tasks will be delayed.
    """
    print("\n[Method 2] Concurrent Task Execution Test (Rust Logger)")
    print("=" * 70)
    
    async def worker_task(task_id: int):
        """Worker that does work and logs."""
        start = time.time()
        iterations = 0
        
        while (time.time() - start) < duration:
            # Simulate some work
            await asyncio.sleep(0.01)
            iterations += 1
            
            # Log periodically
            if iterations % 10 == 0:
                logger.log(20, f"Worker task {task_id}", {"iterations": str(iterations)})
        
        return iterations
    
    # Start all tasks
    tasks = [asyncio.create_task(worker_task(i)) for i in range(num_tasks)]
    
    # Also start a monitoring task that should run smoothly
    async def monitor():
        checks = 0
        start = time.time()
        while (time.time() - start) < duration:
            await asyncio.sleep(0.1)
            checks += 1
        return checks
    
    monitor_task = asyncio.create_task(monitor())
    
    # Wait for all tasks
    results = await asyncio.gather(*tasks, monitor_task)
    worker_results = results[:-1]
    monitor_checks = results[-1]
    
    expected_checks = int(duration / 0.1)
    check_ratio = monitor_checks / expected_checks if expected_checks > 0 else 0
    
    print(f"Started {num_tasks} worker tasks + 1 monitor task")
    print(f"Monitor task completed {monitor_checks}/{expected_checks} checks ({check_ratio*100:.1f}%)")
    print(f"Worker iterations: {sum(worker_results)}")
    
    if check_ratio > 0.95:
        print("  ✅ Excellent - All tasks ran concurrently without blocking")
    elif check_ratio > 0.80:
        print("  ⚠️  Good - Some delays but mostly concurrent")
    else:
        print("  ❌ Poor - Tasks are being blocked")
    
    return check_ratio


# ============================================================================
# Method 3: Throughput Testing
# ============================================================================

async def throughput_test_rust(logger, message_count: int = 10000):
    """
    Test logging throughput - high message rates should not block.
    
    Measures how many messages can be logged per second.
    """
    print("\n[Method 3] Throughput Testing (Rust Logger)")
    print("=" * 70)
    
    async def send_messages():
        """Send messages as fast as possible."""
        for i in range(message_count):
            logger.log(20, "Throughput test", {"sequence": str(i)})
            # Small yield to allow event loop to process
            if i % 100 == 0:
                await asyncio.sleep(0)
    
    # Monitor event loop during high throughput
    async def monitor_during_throughput():
        delays = []
        start = time.time()
        last = start
        
        while (time.time() - start) < 30:  # Max 30 seconds
            await asyncio.sleep(0.01)
            current = time.time()
            delay = (current - last - 0.01) * 1000
            delays.append(delay)
            last = current
        
        return delays
    
    monitor_task = asyncio.create_task(monitor_during_throughput())
    
    start_time = time.time()
    await send_messages()
    elapsed = time.time() - start_time
    
    monitor_task.cancel()
    try:
        delays = await monitor_task
    except asyncio.CancelledError:
        delays = []
    
    throughput = message_count / elapsed if elapsed > 0 else 0
    max_delay = max(delays) if delays else 0
    avg_delay = sum(delays) / len(delays) if delays else 0
    
    print(f"Sent {message_count} messages in {elapsed:.2f}s")
    print(f"Throughput: {throughput:.0f} messages/second")
    print(f"Average event loop delay: {avg_delay:.2f}ms")
    print(f"Max event loop delay: {max_delay:.2f}ms")
    
    if max_delay < 10 and throughput > 1000:
        print("  ✅ Excellent - High throughput without blocking")
    elif max_delay < 50:
        print("  ✅ Good - Acceptable throughput")
    else:
        print("  ❌ Poor - Throughput is limited by blocking")
    
    return throughput, max_delay


# ============================================================================
# Method 4: Response Time Testing
# ============================================================================

async def response_time_test_rust(logger):
    """
    Test that async operations respond quickly even during logging.
    
    Measures how quickly async operations complete while logging is active.
    """
    print("\n[Method 4] Response Time Testing (Rust Logger)")
    print("=" * 70)
    
    # Start continuous logging
    async def continuous_logger():
        count = 0
        while True:
            logger.log(20, "Continuous logging", {"count": str(count)})
            count += 1
            await asyncio.sleep(0.01)  # Log every 10ms
    
    logging_task = asyncio.create_task(continuous_logger())
    
    # Test response times
    response_times = []
    num_tests = 100
    
    for i in range(num_tests):
        start = time.time()
        # Do some async work
        await asyncio.sleep(0)
        await asyncio.sleep(0)
        await asyncio.sleep(0)
        response_time = (time.time() - start) * 1000  # Convert to ms
        response_times.append(response_time)
        
        await asyncio.sleep(0.05)  # Small delay between tests
    
    logging_task.cancel()
    try:
        await logging_task
    except asyncio.CancelledError:
        pass
    
    avg_response = sum(response_times) / len(response_times)
    max_response = max(response_times)
    p95_response = sorted(response_times)[int(len(response_times) * 0.95)]
    
    print(f"Performed {num_tests} response time tests during active logging")
    print(f"Average response time: {avg_response:.3f}ms")
    print(f"Max response time: {max_response:.3f}ms")
    print(f"95th percentile: {p95_response:.3f}ms")
    
    if max_response < 1.0:
        print("  ✅ Excellent - Fast response times")
    elif max_response < 5.0:
        print("  ✅ Good - Acceptable response times")
    else:
        print("  ❌ Poor - Response times indicate blocking")
    
    return response_times


# ============================================================================
# Method 5: Stress Test with User Interaction
# ============================================================================

async def stress_test_with_interaction_rust(logger):
    """
    Stress test: High logging rate + user interaction simulation.
    
    Simulates real-world scenario where logging happens while
    the application needs to respond to events.
    """
    print("\n[Method 5] Stress Test with User Interaction (Rust Logger)")
    print("=" * 70)
    
    # High-rate logging
    async def high_rate_logging():
        count = 0
        start = time.time()
        while (time.time() - start) < 10:
            logger.log(20, "Stress test message", {"count": str(count)})
            count += 1
            await asyncio.sleep(0.001)  # Very high rate
        return count
    
    # Simulated user interactions
    async def simulate_user_interactions():
        interactions = 0
        start = time.time()
        while (time.time() - start) < 10:
            # Simulate processing user input
            await asyncio.sleep(0.1)
            interactions += 1
        return interactions
    
    # Monitor responsiveness
    async def monitor_responsiveness():
        delays = []
        start = time.time()
        last = start
        
        while (time.time() - start) < 10:
            await asyncio.sleep(0.01)
            current = time.time()
            delay = (current - last - 0.01) * 1000
            delays.append(delay)
            last = current
        
        return delays
    
    logging_task = asyncio.create_task(high_rate_logging())
    interaction_task = asyncio.create_task(simulate_user_interactions())
    monitor_task = asyncio.create_task(monitor_responsiveness())
    
    results = await asyncio.gather(logging_task, interaction_task, monitor_task)
    messages_logged, interactions, delays = results
    
    max_delay = max(delays) if delays else 0
    avg_delay = sum(delays) / len(delays) if delays else 0
    
    print(f"Logged {messages_logged} messages")
    print(f"Processed {interactions} user interactions")
    print(f"Average event loop delay: {avg_delay:.2f}ms")
    print(f"Max event loop delay: {max_delay:.2f}ms")
    
    if max_delay < 20 and interactions >= 90:
        print("  ✅ Excellent - High logging rate doesn't block interactions")
    elif max_delay < 50:
        print("  ✅ Good - Acceptable performance under stress")
    else:
        print("  ❌ Poor - Stress test reveals blocking issues")
    
    return messages_logged, interactions, max_delay


# ============================================================================
# Method 6: Comparison with Python Implementation
# ============================================================================

async def comparison_test_rust_vs_python():
    """
    Compare Rust logger with Python async logger.
    
    Shows the performance difference between implementations.
    """
    print("\n[Method 6] Comparison: Rust vs Python Implementation")
    print("=" * 70)
    
    num_messages = 10000
    
    # Test Rust logger
    print("\n--- Testing Rust Logger ---")
    rust_logger = PyAsyncRotatingLogger(
        log_path="./test_rust_comparison.log",
        max_bytes=10 * 1024 * 1024,
        backup_count=5,
        queue_size=1000,
        flush_interval_secs=1.0,
        rotate_interval_secs=None,
        min_level=20,
    )
    
    start = time.time()
    for i in range(num_messages):
        rust_logger.log(20, "Rust test message", {"sequence": str(i)})
    rust_time = time.time() - start
    
    await asyncio.sleep(1.0)  # Let queue process
    rust_logger.shutdown()
    
    # Test Python logger
    print("\n--- Testing Python Logger ---")
    async with AsyncRotoger() as rotoger:
        python_logger = rotoger.get_logger()
        
        start = time.time()
        for i in range(num_messages):
            python_logger.info("Python test message", sequence=i)
        python_time = time.time() - start
    
    await asyncio.sleep(1.0)  # Let queue process
    
    print(f"\nResults:")
    print(f"  Rust logger: {rust_time*1000:.2f}ms")
    print(f"  Python logger: {python_time*1000:.2f}ms")
    
    if rust_time > 0:
        speedup = python_time / rust_time
        print(f"  Speedup: {speedup:.2f}x")
        
        if speedup > 1.5:
            print("  ✅ Rust logger is significantly faster")
        elif speedup > 1.1:
            print("  ✅ Rust logger is faster")
        else:
            print("  ⚠️  Similar performance")
    
    return rust_time, python_time


# ============================================================================
# Method 7: Real-Time User Input Testing
# ============================================================================

async def interactive_test_rust(logger):
    """
    Interactive test where user can see real-time blocking detection.
    """
    print("\n[Method 7] Interactive Test (Rust Logger)")
    print("=" * 70)
    
    # Start latency monitor
    monitor_task = asyncio.create_task(
        event_loop_latency_monitor_rust(logger, duration=60.0)
    )
    
    # Start background logging
    async def background_logging():
        count = 0
        while True:
            logger.log(20, "Background logging", {"count": str(count)})
            count += 1
            await asyncio.sleep(0.1)
    
    logging_task = asyncio.create_task(background_logging())
    
    print("\nBackground logging is active. Event loop monitor is running.")
    print("Type commands to test responsiveness:\n")
    print("Commands:")
    print("  'log <message>' - Send a log message")
    print("  'burst <count>' - Send burst of messages")
    print("  'status' - Show status")
    print("  'quit' - Exit\n")
    
    try:
        while True:
            user_input = await ainput("> ")
            command = user_input.strip().lower()
            
            if command in ("quit", "exit", "q"):
                break
            elif command.startswith("log "):
                message = user_input[4:].strip()
                start = time.time()
                logger.log(20, "User message", {"message": message})
                response_time = (time.time() - start) * 1000
                print(f"✓ Logged in {response_time:.2f}ms")
            elif command.startswith("burst "):
                try:
                    count = int(command.split()[1])
                    start = time.time()
                    for i in range(count):
                        logger.log(20, "Burst message", {"sequence": str(i)})
                    elapsed = (time.time() - start) * 1000
                    print(f"✓ Sent {count} messages in {elapsed:.2f}ms ({count/(elapsed/1000):.0f} msg/s)")
                except (ValueError, IndexError):
                    print("Usage: burst <count>")
            elif command == "status":
                print(f"  Logging: {'Running' if not logging_task.done() else 'Stopped'}")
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


# ============================================================================
# Main Test Runner
# ============================================================================

async def run_all_tests():
    """Run all blocking detection tests for Rust logger."""
    print("\n" + "=" * 80)
    print("Comprehensive Event Loop Blocking Tests - Rust Logger")
    print("=" * 80)
    print("\nThis suite tests whether Rust logger blocks the event loop")
    print("using multiple independent methods.\n")
    
    # Create Rust logger
    logger = PyAsyncRotatingLogger(
        log_path="./test_rust_comprehensive.log",
        max_bytes=10 * 1024 * 1024,
        backup_count=5,
        queue_size=1000,
        flush_interval_secs=1.0,
        rotate_interval_secs=None,
        min_level=20,  # INFO
    )
    
    # Run all tests
    results = {}
    
    try:
        # Method 1: Latency monitoring
        latencies = await event_loop_latency_monitor_rust(logger, duration=10.0)
        results['latency'] = latencies
        
        # Method 2: Concurrent tasks
        check_ratio = await concurrent_task_test_rust(logger, num_tasks=10, duration=5.0)
        results['concurrent'] = check_ratio
        
        # Method 3: Throughput
        throughput, max_delay = await throughput_test_rust(logger, message_count=5000)
        results['throughput'] = (throughput, max_delay)
        
        # Method 4: Response time
        response_times = await response_time_test_rust(logger)
        results['response'] = response_times
        
        # Method 5: Stress test
        messages, interactions, stress_delay = await stress_test_with_interaction_rust(logger)
        results['stress'] = (messages, interactions, stress_delay)
        
        # Method 6: Comparison
        rust_time, python_time = await comparison_test_rust_vs_python()
        results['comparison'] = (rust_time, python_time)
        
        # Summary
        print("\n" + "=" * 80)
        print("Test Summary")
        print("=" * 80)
        
        all_passed = True
        
        if results.get('latency'):
            max_lat = max(results['latency'])
            if max_lat < 50:
                print("✅ Latency Test: PASSED")
            else:
                print("❌ Latency Test: FAILED")
                all_passed = False
        
        if results.get('concurrent', 0) > 0.80:
            print("✅ Concurrent Task Test: PASSED")
        else:
            print("❌ Concurrent Task Test: FAILED")
            all_passed = False
        
        if results.get('throughput'):
            _, max_d = results['throughput']
            if max_d < 50:
                print("✅ Throughput Test: PASSED")
            else:
                print("❌ Throughput Test: FAILED")
                all_passed = False
        
        if results.get('response'):
            max_resp = max(results['response'])
            if max_resp < 5.0:
                print("✅ Response Time Test: PASSED")
            else:
                print("❌ Response Time Test: FAILED")
                all_passed = False
        
        if results.get('stress'):
            _, _, stress_d = results['stress']
            if stress_d < 50:
                print("✅ Stress Test: PASSED")
            else:
                print("❌ Stress Test: FAILED")
                all_passed = False
        
        if results.get('comparison'):
            rust_t, python_t = results['comparison']
            if rust_t < python_t:
                print("✅ Comparison Test: PASSED (Rust is faster)")
            else:
                print("⚠️  Comparison Test: INCONCLUSIVE")
        
        print("\n" + "=" * 80)
        if all_passed:
            print("🎉 All tests PASSED - Rust logger does NOT block the event loop!")
        else:
            print("⚠️  Some tests FAILED - Review results above")
        print("=" * 80)
        
    finally:
        logger.shutdown()


async def run_interactive_test():
    """Run interactive test."""
    logger = PyAsyncRotatingLogger(
        log_path="./test_rust_interactive.log",
        max_bytes=10 * 1024 * 1024,
        backup_count=5,
        queue_size=1000,
        flush_interval_secs=1.0,
        rotate_interval_secs=None,
        min_level=20,
    )
    
    try:
        await interactive_test_rust(logger)
    finally:
        logger.shutdown()


def main():
    """Main entry point."""
    if not RUST_AVAILABLE:
        print("Error: Rust logger not available")
        print("Build it with: cd rust-logger && ./build_python313.sh")
        sys.exit(1)
    
    if len(sys.argv) > 1:
        mode = sys.argv[1]
        if mode == "all":
            asyncio.run(run_all_tests())
        elif mode == "interactive":
            asyncio.run(run_interactive_test())
        else:
            print(f"Unknown mode: {mode}")
            print("Usage: python test_rust_logger_blocking.py [all|interactive]")
    else:
        # Default to all tests
        asyncio.run(run_all_tests())


if __name__ == "__main__":
    main()




