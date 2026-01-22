# Testing Event Loop Blocking in Async Logging

This document explains various methods to test whether async logging blocks the event loop.

## Overview

When async logging is implemented correctly, it should **never** block the event loop. If it does block, other async operations will be delayed, which defeats the purpose of using async code.

## Testing Methods

### 1. Event Loop Latency Monitoring ⏱️

**Principle**: Monitor if scheduled tasks run on time. If the event loop is blocked, tasks will be delayed.

**How it works**:
- Schedule periodic tasks (e.g., every 10ms)
- Measure actual elapsed time vs expected time
- If actual time > expected + threshold, blocking is detected

**Implementation**:
```python
async def monitor():
    while True:
        await asyncio.sleep(0.01)  # Expected 10ms
        actual = time.time() - start
        if actual > 0.015:  # More than 15ms = blocking
            print("Blocking detected!")
```

**Pros**:
- Direct measurement
- Real-time detection
- Shows exact latency

**Cons**:
- May have false positives from system load
- Requires calibration

**When to use**: Continuous monitoring during development and testing

---

### 2. Concurrent Task Execution Test 🔄

**Principle**: If logging blocks, other concurrent tasks will be delayed.

**How it works**:
- Start multiple tasks that should run concurrently
- One task does heavy logging
- Other tasks do simple work (e.g., count iterations)
- If logging blocks, other tasks will have fewer iterations

**Implementation**:
```python
async def worker():
    count = 0
    while running:
        await asyncio.sleep(0.01)
        count += 1
    return count

# If logging blocks, worker will have fewer iterations
```

**Pros**:
- Easy to understand
- Shows real impact on other tasks
- Good for demonstrations

**Cons**:
- Less precise than latency monitoring
- May be affected by system load

**When to use**: Demonstrating non-blocking behavior to stakeholders

---

### 3. Throughput Testing 📊

**Principle**: High message rates should not cause blocking.

**How it works**:
- Send many log messages rapidly (e.g., 10,000 messages)
- Monitor event loop during high throughput
- Measure messages/second and event loop delays

**Implementation**:
```python
# Send 10,000 messages
for i in range(10000):
    logger.info("Message", i=i)

# Monitor event loop delays during this
```

**Pros**:
- Tests real-world high-load scenarios
- Measures actual performance
- Shows scalability

**Cons**:
- May take time to run
- Requires significant resources

**When to use**: Performance testing, load testing

---

### 4. Response Time Testing ⚡

**Principle**: Async operations should respond quickly even during logging.

**How it works**:
- Start continuous logging
- Perform many async operations (e.g., `await asyncio.sleep(0)`)
- Measure response times
- If logging blocks, response times will increase

**Implementation**:
```python
# Continuous logging in background
async def log_continuously():
    while True:
        logger.info("Log")
        await asyncio.sleep(0.01)

# Test response times
start = time.time()
await asyncio.sleep(0)  # Should be instant
response_time = time.time() - start
```

**Pros**:
- Tests real-world responsiveness
- Easy to measure
- Shows user-visible impact

**Cons**:
- May vary with system load
- Requires baseline comparison

**When to use**: Testing user-facing responsiveness

---

### 5. Stress Testing with User Interaction 🎯

**Principle**: Simulate real-world scenario with high logging + user events.

**How it works**:
- High-rate logging (e.g., 1000 messages/second)
- Simulated user interactions (e.g., every 100ms)
- Monitor if interactions are delayed

**Implementation**:
```python
# High-rate logging
async def high_rate_logging():
    while True:
        logger.info("Message")
        await asyncio.sleep(0.001)  # 1000 msg/s

# User interactions
async def user_interactions():
    while True:
        await asyncio.sleep(0.1)  # Every 100ms
        process_user_input()
```

**Pros**:
- Most realistic test
- Tests actual use case
- Shows real-world impact

**Cons**:
- Complex to set up
- May need tuning

**When to use**: Final validation, production-like testing

---

### 6. Comparison with Blocking Operations 🔬

**Principle**: Compare async logging with known blocking operations.

**How it works**:
- Run same workload with async logging
- Run same workload with blocking operations (e.g., `time.sleep()`)
- Compare execution times
- Async should be faster

**Implementation**:
```python
# Async version
async def async_test():
    logger.info("Message")  # Non-blocking
    await asyncio.sleep(0.01)

# Blocking version
async def blocking_test():
    time.sleep(0.01)  # Blocks!
    await asyncio.sleep(0.01)

# Compare times
```

**Pros**:
- Clear comparison
- Easy to understand
- Good for documentation

**Cons**:
- Requires baseline
- May not catch subtle issues

**When to use**: Demonstrating benefits, documentation

---

### 7. Real-Time User Input Testing ⌨️

**Principle**: User input should remain responsive during logging.

**How it works**:
- Use `aioconsole.ainput()` for non-blocking input
- Log continuously in background
- User can type commands
- If logging blocks, input will be delayed

**Implementation**:
```python
# Background logging
async def log_continuously():
    while True:
        logger.info("Log")
        await asyncio.sleep(0.1)

# User input (non-blocking)
user_input = await ainput("> ")
```

**Pros**:
- Interactive testing
- Real user experience
- Easy to demonstrate

**Cons**:
- Manual testing required
- Subjective

**When to use**: Interactive demos, manual testing

---

## Test Suite

A comprehensive test suite is available in `test_event_loop_blocking.py` that implements all these methods.

### Usage:

```bash
# Run all tests
python test_event_loop_blocking.py all

# Interactive mode
python test_event_loop_blocking.py interactive
```

## Interpreting Results

### Good Results ✅
- Max latency < 10ms
- Concurrent tasks complete > 95% of expected iterations
- Throughput > 1000 messages/second
- Response times < 1ms
- No delays during stress tests

### Acceptable Results ⚠️
- Max latency < 50ms
- Concurrent tasks complete > 80% of expected iterations
- Throughput > 500 messages/second
- Response times < 5ms
- Minor delays during stress tests

### Poor Results ❌
- Max latency > 50ms
- Concurrent tasks complete < 80% of expected iterations
- Throughput < 500 messages/second
- Response times > 5ms
- Significant delays during stress tests

## Best Practices

1. **Use Multiple Methods**: Don't rely on a single test - use multiple methods for confidence
2. **Baseline First**: Test without logging to establish baseline
3. **Realistic Loads**: Test with realistic message rates for your use case
4. **Continuous Monitoring**: Monitor in production if possible
5. **Compare Versions**: Compare sync vs async versions to see improvements

## Common Issues

### False Positives
- System load (CPU, I/O)
- Garbage collection pauses
- Other processes on the system

**Solution**: Run tests multiple times, use statistical analysis

### False Negatives
- Tests not running long enough
- Not enough concurrent tasks
- Message rate too low

**Solution**: Increase test duration, add more tasks, increase message rate

## Conclusion

Testing event loop blocking requires multiple approaches because:
- Different methods catch different issues
- Some methods are better for specific scenarios
- Combined results provide confidence

The test suite in `test_event_loop_blocking.py` provides a comprehensive set of tests that can be run together or individually.

