# Testing Async Logging - Event Loop Blocking Detection

This document explains various methods to test whether async logging blocks the event loop.

## Overview

When logging is truly asynchronous, it should:
- ✅ Return immediately (low latency)
- ✅ Allow other tasks to run concurrently
- ✅ Not cause delays in the event loop
- ✅ Maintain high throughput
- ✅ Keep the application responsive

## Testing Methods

### 1. Event Loop Monitor (Delay Detection)

**What it does:** Monitors the event loop for unexpected delays that indicate blocking operations.

**How it works:**
- Schedules periodic checks (e.g., every 10ms)
- Measures actual elapsed time vs expected time
- Reports when delays exceed thresholds

**When to use:** Best for continuous monitoring during normal operation.

**Example:**
```python
async def event_loop_monitor(duration=10.0):
    check_interval = 0.01  # 10ms
    while running:
        await asyncio.sleep(check_interval)
        actual_delay = measure_elapsed_time() - check_interval
        if actual_delay > 0.05:  # 50ms threshold
            report_blocking()
```

**Pros:**
- Direct detection of blocking
- Real-time feedback
- Works during normal operation

**Cons:**
- May have false positives from legitimate I/O
- Requires careful threshold tuning

---

### 2. Concurrent Task Completion Test

**What it does:** Runs multiple tasks concurrently and measures if they complete in parallel or sequentially.

**How it works:**
- Start N tasks that each log and do work
- Measure total completion time
- Compare to sequential time (sum of individual times)
- If total ≈ sequential, tasks are blocking
- If total << sequential, tasks are concurrent

**When to use:** Good for verifying parallelism.

**Example:**
```python
# If async: 100 tasks complete in ~1 second (concurrent)
# If blocking: 100 tasks complete in ~10 seconds (sequential)
tasks = [logging_task(i) for i in range(100)]
start = time.time()
await asyncio.gather(*tasks)
total_time = time.time() - start
```

**Pros:**
- Clear pass/fail criteria
- Easy to understand results
- Good for benchmarking

**Cons:**
- May not catch subtle blocking
- Requires many tasks to be meaningful

---

### 3. Latency Measurement Test

**What it does:** Measures how long each logging call takes to return.

**How it works:**
- Time each `logger.info()` call
- Async logging should return in < 1ms (just queues the message)
- Blocking logging will take longer (waits for I/O)

**When to use:** Best for verifying immediate return behavior.

**Example:**
```python
for i in range(1000):
    start = time.time()
    logger.info(f"Message {i}")
    latency = time.time() - start
    # Async: latency < 0.001s
    # Blocking: latency > 0.01s
```

**Pros:**
- Direct measurement
- Easy to implement
- Clear metrics

**Cons:**
- May miss queue-related delays
- Doesn't test concurrent behavior

---

### 4. Throughput/Parallelism Test

**What it does:** Measures how many log operations can be performed per second.

**How it works:**
- Flood the logger with messages as fast as possible
- Measure total messages / time
- Async should handle thousands per second
- Blocking will be much slower

**When to use:** Good for performance benchmarking.

**Example:**
```python
start = time.time()
for i in range(10000):
    logger.info(f"Message {i}")
    # No sleep - maximum speed
throughput = 10000 / (time.time() - start)
# Async: > 1000 msg/sec
# Blocking: < 100 msg/sec
```

**Pros:**
- Clear performance metric
- Good for comparisons
- Stress tests the system

**Cons:**
- May fill queue and cause backpressure
- Doesn't test responsiveness

---

### 5. Stress Test with Responsiveness Check

**What it does:** Floods the logger while running other tasks and verifies they remain responsive.

**How it works:**
- Run a task that should complete in a known time (e.g., 100ms sleep)
- Simultaneously flood the logger
- Measure if the task completes on time
- If delayed, logging is blocking

**When to use:** Best for real-world scenarios.

**Example:**
```python
async def responsive_task():
    start = time.time()
    await asyncio.sleep(0.1)  # Should take ~100ms
    return time.time() - start

# Run with logging flood
await asyncio.gather(
    flood_logger(),
    responsive_task()
)
# If responsive_task takes > 150ms, logging is blocking
```

**Pros:**
- Tests real-world behavior
- Verifies responsiveness
- Most practical test

**Cons:**
- May have timing variations
- Requires careful measurement

---

### 6. Real-time Response Test

**What it does:** Tests user input responsiveness while logging.

**How it works:**
- Continuously log in background
- Wait for user input
- Measure input response time
- Should remain responsive (< 500ms)

**When to use:** Best for interactive applications.

**Example:**
```python
async def background_logging():
    while True:
        logger.info("Background message")
        await asyncio.sleep(0.1)

# User input should remain responsive
user_input = await ainput("Enter text: ")
# Should respond immediately even with logging
```

**Pros:**
- Tests actual user experience
- Most realistic test
- Easy to demonstrate

**Cons:**
- Requires manual interaction
- Subjective measurement

---

### 7. Event Loop Statistics

**What it does:** Uses asyncio's built-in statistics and debug features.

**How it works:**
- Enable `loop.set_debug(True)`
- Monitor event loop statistics
- Check for slow callbacks
- Use asyncio's profiling tools

**When to use:** For deep debugging and profiling.

**Example:**
```python
loop = asyncio.get_event_loop()
loop.set_debug(True)
# Logging operations...
# Check loop statistics
```

**Pros:**
- Built into asyncio
- Detailed information
- Good for debugging

**Cons:**
- Requires Python 3.7+
- More complex to interpret
- Debug mode has overhead

---

### 8. Comparison Test (Sync vs Async)

**What it does:** Compares performance of sync vs async logging.

**How it works:**
- Run same workload with sync logging
- Run same workload with async logging
- Compare completion times
- Async should allow more concurrency

**When to use:** For demonstrating async benefits.

**Example:**
```python
# Sync: tasks complete sequentially
# Async: tasks complete concurrently
# Measure difference
```

**Pros:**
- Clear demonstration
- Shows benefits
- Easy to understand

**Cons:**
- Requires both implementations
- May not catch subtle issues

---

## Running the Tests

### Run All Tests
```bash
python test_event_loop_blocking.py
```

### Run Individual Tests
```bash
python test_event_loop_blocking.py monitor      # Event loop monitor
python test_event_loop_blocking.py concurrent  # Concurrent tasks
python test_event_loop_blocking.py latency     # Latency measurement
python test_event_loop_blocking.py throughput  # Throughput test
python test_event_loop_blocking.py stress      # Stress test
python test_event_loop_blocking.py realtime    # Real-time response
```

## Interpreting Results

### ✅ Good Results (Async Working)
- Max delay < 10ms
- Tasks complete concurrently
- Latency < 1ms per log call
- Throughput > 1000 logs/sec
- Other tasks remain responsive
- Input responds quickly

### ⚠️ Warning Signs
- Max delay 10-100ms
- Some tasks delayed
- Latency 1-10ms
- Throughput 100-1000 logs/sec
- Occasional responsiveness issues

### ❌ Bad Results (Blocking Detected)
- Max delay > 100ms
- Tasks complete sequentially
- Latency > 10ms
- Throughput < 100 logs/sec
- Tasks frequently delayed
- Input is unresponsive

## Best Practices

1. **Run Multiple Tests:** No single test catches everything
2. **Use Realistic Workloads:** Test with actual usage patterns
3. **Monitor During Operation:** Use event loop monitor in production
4. **Set Appropriate Thresholds:** Adjust based on your requirements
5. **Test Under Load:** Verify behavior with high message rates
6. **Test Responsiveness:** Ensure user-facing operations aren't affected

## Common Issues

### False Positives
- Legitimate I/O operations (network, disk)
- CPU-intensive operations
- Garbage collection pauses

### False Negatives
- Queue-based blocking (queue full)
- Backpressure not detected
- Subtle serialization

## Conclusion

Use a combination of these tests to verify async logging:
- **Development:** Use latency and concurrent tests
- **CI/CD:** Use throughput and stress tests
- **Production:** Use event loop monitor
- **User Testing:** Use real-time response test

The most comprehensive approach is to run all tests and look for consistent patterns across results.

