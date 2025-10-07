# EL Async/Await Implementation Plan

## Status: CORE COMPLETE ✅ - Bug Fixed ✅

The async/await implementation is now **production-ready** after fixing the critical race condition.

---

## Stage 1: Complete Async Ecosystem ⏳

### 1.1 Async Iteration (async for, async with)

**Status**: Not implemented  
**Priority**: HIGH  
**Complexity**: Medium

**Requirements**:
- `async for` loops over async iterables
- `async with` for async context managers
- Support for `__aiter__`, `__anext__`, `__aenter__`, `__aexit__` protocols

**Implementation Tasks**:
1. Add AST nodes: `AsyncFor`, `AsyncWith`
2. Modify parser to recognize `async for` and `async with` keywords
3. Implement async iteration protocol in interpreter
4. Add environment safety (save/restore pattern) for async iteration
5. Handle async context manager protocol
6. Add comprehensive tests

**Example Code**:
```el
async def fetch_items():
    """Async generator"""
    for i in range(5):
        await asyncio.sleep(0.1)
        yield i

async def main():
    # async for loop
    async for item in fetch_items():
        print("Got item:", item)
    
    # async with statement
    async with some_async_context() as ctx:
        await ctx.do_something()
```

**Estimated Time**: 2-3 hours

---

### 1.2 Async Generators and Comprehensions

**Status**: Not implemented  
**Priority**: MEDIUM  
**Complexity**: Medium-High

**Requirements**:
- `async def` functions that `yield` (async generators)
- Async list comprehensions: `[x async for x in iter]`
- Async dict/set comprehensions
- Integration with Python's async generator protocol

**Implementation Tasks**:
1. Modify function execution to detect `yield` in async functions
2. Return async generator object instead of coroutine
3. Implement `__aiter__` and `__anext__` for async generators
4. Extend comprehension parser for `async for`
5. Add environment safety for async generator execution
6. Add comprehensive tests

**Example Code**:
```el
async def count_async(n):
    """Async generator"""
    for i in range(n):
        await asyncio.sleep(0.1)
        yield i

async def main():
    # Async generator
    gen = count_async(5)
    async for val in gen:
        print(val)
    
    # Async comprehension
    results = [x * 2 async for x in count_async(3)]
    print(results)  # [0, 2, 4]
```

**Estimated Time**: 3-4 hours

---

### 1.3 Error Handling Enhancements

**Status**: Partial (basic try/except in async works)  
**Priority**: LOW  
**Complexity**: Low

**Requirements**:
- Better error messages for async-specific errors
- Stack traces that preserve async context
- Warnings for common async pitfalls

**Implementation Tasks**:
1. Add async context to error messages
2. Improve traceback formatting for async calls
3. Add warnings for:
   - Forgotten `await` on coroutines
   - Blocking calls in async functions
   - Improper async/await usage
4. Add tests for error cases

**Example Error Messages**:
```
Error: Coroutine was never awaited
  at line 10: result = some_async_func()
  Hint: Did you forget to use 'await'?

Error: Cannot use 'await' outside async function
  at line 5: await something()
  Hint: Wrap this in an 'async def' function
```

**Estimated Time**: 1-2 hours

---

### 1.4 Performance Optimizations

**Status**: Not implemented  
**Priority**: LOW  
**Complexity**: High

**Requirements**:
- Optimize coroutine creation/destruction
- Cache async function objects
- Reduce overhead of environment save/restore
- Profile and optimize hot paths

**Implementation Tasks**:
1. Profile current async performance
2. Optimize environment management (copy-on-write?)
3. Cache compiled async functions
4. Optimize coroutine wrapper overhead
5. Benchmark against Python's native async
6. Add performance tests

**Estimated Time**: 4-6 hours

---

## Stage 2: Integration & Tooling 📦

### 2.1 Standard Library Async Utilities

**Status**: Not implemented  
**Priority**: MEDIUM  
**Complexity**: Medium

**Features**:
- Async file I/O helpers
- Async HTTP client utilities
- Async database connection pools
- Task scheduling and timeouts
- Async queue implementations

**Example API**:
```el
# Async file operations
content = await file_read_async("data.txt")
await file_write_async("output.txt", content)

# Async HTTP
response = await http_get("https://api.example.com/data")
data = await response.json()

# Task scheduling
result = await timeout(5.0, slow_operation())
```

**Estimated Time**: 4-5 hours

---

### 2.2 Debugging Tools

**Status**: Not implemented  
**Priority**: LOW  
**Complexity**: Medium

**Features**:
- Async debugger integration
- Coroutine state inspection
- Task monitoring and profiling
- Deadlock detection

**Example Usage**:
```el
# Debug mode
set_async_debug(true)

# Shows: "Coroutine 'fetch_data' started"
# Shows: "Coroutine 'fetch_data' awaiting..."
# Shows: "Coroutine 'fetch_data' completed in 0.5s"
result = await fetch_data()

# Inspect running tasks
tasks = get_running_tasks()
print("Active tasks:", len(tasks))
```

**Estimated Time**: 3-4 hours

---

### 2.3 Documentation & Examples

**Status**: Partial (basic docs exist)  
**Priority**: MEDIUM  
**Complexity**: Low

**Deliverables**:
- Comprehensive async/await guide
- API reference for all async features
- More real-world examples:
  - Web scraper
  - API server
  - Data pipeline
  - Chat application
- Performance best practices
- Migration guide from sync to async

**Estimated Time**: 2-3 hours

---

## Stage 3: Advanced Features 🚀

### 3.1 Async REPL

**Status**: Not implemented  
**Priority**: LOW  
**Complexity**: High

**Features**:
- Top-level await in REPL
- Persistent event loop
- Interactive async debugging
- Auto-awaiting coroutines

**Estimated Time**: 4-6 hours

---

### 3.2 Structured Concurrency

**Status**: Not implemented  
**Priority**: LOW  
**Complexity**: High

**Features**:
- Task groups (like Python's TaskGroup)
- Nursery pattern
- Automatic cancellation propagation
- Exception handling for task groups

**Example API**:
```el
async def main():
    async with TaskGroup() as group:
        task1 = group.create_task(fetch_a())
        task2 = group.create_task(fetch_b())
        task3 = group.create_task(fetch_c())
    # All tasks complete or all cancelled together
    print("All tasks done!")
```

**Estimated Time**: 5-8 hours

---

### 3.3 Async FFI Improvements

**Status**: Basic support works  
**Priority**: LOW  
**Complexity**: Medium

**Features**:
- Better integration with Python async libraries
- Automatic wrapping of Python async functions
- Performance optimization for FFI async calls
- Support for more async protocols

**Estimated Time**: 3-4 hours

---

## Summary

### Completed ✅
- Core async/await syntax
- Async function definitions
- Await expressions
- Concurrent execution (asyncio.gather)
- Exception handling in async context
- FFI async integration
- **Bug fix**: Environment safety across concurrent coroutines
- 21 comprehensive tests all passing

### Immediate Priorities (Stage 1)
1. **Async iteration** (async for/with) - 2-3 hours
2. **Async generators** - 3-4 hours
3. **Error handling improvements** - 1-2 hours
4. **Performance optimization** - 4-6 hours

**Total Stage 1 Estimate**: 10-15 hours

### Future Work (Stage 2-3)
- Standard library utilities (4-5h)
- Debugging tools (3-4h)
- Documentation (2-3h)
- Async REPL (4-6h)
- Structured concurrency (5-8h)
- FFI improvements (3-4h)

**Total Stage 2-3 Estimate**: 21-30 hours

---

## Next Steps

**Recommended Order**:
1. ✅ Fix environment race condition bug (DONE)
2. Implement async iteration (async for/with)
3. Implement async generators
4. Improve error messages
5. Add standard library utilities
6. Optimize performance
7. Write comprehensive documentation
8. Add advanced features (REPL, structured concurrency)

**Questions for Discussion**:
1. Which Stage 1 feature should we prioritize first?
2. Are there specific use cases you want to support?
3. Should we focus on completeness or performance first?
4. Do you want to test the Discord bot with a real token?
