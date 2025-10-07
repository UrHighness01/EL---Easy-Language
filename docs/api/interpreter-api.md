# Interpreter API Reference

This document provides detailed API reference for the EL interpreter's core classes and methods.

## Table of Contents

- [Env Class](#env-class) - Environment and scope management
- [Interpreter Class](#interpreter-class) - Main interpreter
- [Core Execution Methods](#core-execution-methods)
- [Expression Evaluation](#expression-evaluation)
- [Built-in Types](#built-in-types)

---

## Env Class

The `Env` class manages variable scoping and the environment chain.

### Overview

Represents a scope in the interpreter's environment chain. Scopes can be nested, with child scopes having access to variables in parent scopes. Supports two types of scopes:

- **Function/class/module scopes**: Normal lexical scopes where variables live
- **Block scopes**: Temporary scopes for control flow (for/while) that walrus operator assignments skip to reach the enclosing function scope

### Constructor

```python
Env(parent: Optional[Env] = None, is_block_scope: bool = False)
```

**Parameters:**
- `parent` - Parent environment to chain to, None for global scope
- `is_block_scope` - True if this is a block scope (for/while), False otherwise

### Methods

#### `define(name: str, value: Any)`

Define a new variable in the current scope. Always creates the variable in this scope, even if a variable with the same name exists in a parent scope.

**Parameters:**
- `name` - Variable name
- `value` - Value to assign

**Example:**
```python
env = Env()
env.define('x', 42)
```

#### `assign(name: str, value: Any)`

Assign a value to a variable, searching up the scope chain.

**Assignment semantics:**
1. If variable exists in current scope, update it
2. If variable exists in any parent scope, update it there
3. If variable doesn't exist anywhere, create it in current scope

This matches Python's assignment behavior where assignment can update variables from outer scopes but creates new ones if they don't exist.

**Parameters:**
- `name` - Variable name
- `value` - Value to assign

**Example:**
```python
global_env = Env()
global_env.define('x', 10)
local_env = Env(parent=global_env)
local_env.assign('x', 20)  # Updates global_env.values['x']
```

#### `assign_walrus(name: str, value: Any)`

Assign a value using walrus operator (`:=`) semantics.

Skips block scopes (for/while loops) to assign in the nearest function/class/module scope. This ensures that `:=` assignments are visible outside of control flow blocks, matching Python's behavior.

**Parameters:**
- `name` - Variable name
- `value` - Value to assign

**Example:**
```python
# In Python: if (x := 10) > 5: ...
# The assignment happens in the function scope, not the if-block scope
```

#### `get(name: str) -> Any`

Get the value of a variable, searching up the scope chain.

**Parameters:**
- `name` - Variable name to look up

**Returns:**
The value of the variable

**Raises:**
- `RuntimeErrorEL` - If the variable is not found in any scope

**Example:**
```python
env = Env()
env.define('x', 42)
value = env.get('x')  # Returns 42
```

---

## Interpreter Class

The main interpreter for executing EL programs.

### Overview

Executes EL programs by walking the Abstract Syntax Tree (AST) and evaluating expressions and statements. Maintains the execution environment, call stack, module cache, and debugger state.

**Key responsibilities:**
- Environment management (variable scopes)
- Expression evaluation (`eval_expr`)
- Statement execution (`exec_stmt`)
- Function calls and async execution
- Module importing and caching
- Exception handling
- Debugger integration

### Key Attributes

- `env` - Current execution environment (scope)
- `modules` - Module cache (name -> module dict)
- `call_stack` - Stack of function calls for tracebacks
- `last_stmt_line` - Line number of last executed statement
- `_in_async_context` - Whether currently in async function

---

## Core Execution Methods

### `exec(block: Block)`

Execute a program (top-level entry point).

Main entry point for executing an EL program. Executes all statements in the block and catches/augments any runtime errors with traceback info.

**Parameters:**
- `block` - The AST block (program) to execute

**Raises:**
- `RuntimeErrorEL` - If any error occurs during execution, with augmented traceback information

**Example:**
```python
from el.parser import parse
from el.interpreter import Interpreter

code = "x = 10\nprint(x)"
ast = parse(code)
interp = Interpreter()
interp.exec(ast)
```

### `exec_block(block: Block, env: Env)`

Execute a block of statements in a specific environment.

Temporarily switches to the given environment, executes all statements in the block sequentially, then restores the previous environment. This is used for function bodies, class bodies, and control flow blocks.

**Parameters:**
- `block` - The AST block containing statements to execute
- `env` - The environment (scope) in which to execute the block

**Example:**
```python
# Used internally for function calls
func_env = Env(parent=self.env)
func_env.define('arg1', value1)
self.exec_block(func.body, func_env)
```

### `exec_block_async(block: Block, env: Env)`

Async version of `exec_block` for executing async function bodies.

Similar to `exec_block`, but:
- Marks the interpreter as being in async context
- Statements are executed with async support (await, async for, etc.)
- Can be awaited by the caller

**Parameters:**
- `block` - The AST block containing statements to execute
- `env` - The environment (scope) in which to execute the block

**Example:**
```python
# Used internally for async function calls
async def call_async_func():
    await interp.exec_block_async(async_func.body, func_env)
```

### `exec_stmt(stmt: Stmt)`

Execute a single statement.

Dispatches to appropriate handlers based on statement type. This is the core statement execution method.

**Handles:**
- Expressions (`ExprStmt`)
- Assignments (`Assign`, `DestructureAssign`, `AttrAssign`, `IndexAssign`)
- Control flow (`If`, `While`, `For`, `Match`, `TryExcept`, `With`)
- Definitions (`FuncDef`, `ClassDef`)
- Flow control (`Return`, `Break`, `Continue`, `Raise`)

**Parameters:**
- `stmt` - The AST statement node to execute

**Raises:**
- `RuntimeErrorEL` - If execution encounters an error
- `ReturnValue` - To signal function return (caught by function call handler)
- `BreakException` - To signal loop break (caught by loop handler)
- `ContinueException` - To signal loop continue (caught by loop handler)

**Performance Note:**
Called ~1,251 times for the benchmark workload, accounting for ~9% of total runtime.

---

## Expression Evaluation

### `eval_expr(expr: Expr) -> Any`

Evaluate an expression and return its value.

The core expression evaluator, handling all expression types.

**Handles:**
- Literals (int, str, bool, None, lists, dicts, sets)
- Variables (`Var`)
- Operators (`Binary`, `Unary`, `Comparison`)
- Function calls (`Call`)
- Comprehensions (List, Dict, Set)
- Lambda functions
- Attribute access (dot notation)
- Subscript access (indexing)
- Walrus operator (`AssignExpr`)
- Conditional expressions (ternary)
- Await expressions
- Yield expressions

**Parameters:**
- `expr` - The AST expression node to evaluate

**Returns:**
The evaluated value (can be any Python/EL type)

**Raises:**
- `RuntimeErrorEL` - If evaluation encounters an error

**Performance Note:**
Called ~7,490 times for the benchmark workload, accounting for ~45% of total runtime. This is the primary performance bottleneck.

**Optimization Opportunities:**
- Reduce `isinstance()` checks (currently 46,559 calls total)
- Cache environment lookups
- Optimize comprehension evaluation

---

## Built-in Types

### Function

Represents an EL function.

**Attributes:**
- `name` - Function name
- `params` - Parameter list
- `body` - Function body (AST block)
- `closure_env` - Captured environment (for closures)
- `defaults` - Default parameter values
- `vararg` - Variadic positional parameter name
- `kwarg` - Variadic keyword parameter name

### AsyncFunction

Async variant of `Function`.

### GeneratorFunction

Generator function (contains `yield`).

### AsyncGeneratorFunction

Async generator function (contains `yield` in async context).

### ELClass

Represents an EL class.

**Attributes:**
- `name` - Class name
- `base` - Base class (for inheritance)
- `attrs` - Class attributes and methods

**Methods:**
- `get_attr(name)` - Get class attribute
- `set_attr(name, value)` - Set class attribute

### ELInstance

Instance of an EL class.

**Attributes:**
- `cls` - The class this is an instance of
- `attrs` - Instance attributes

**Methods:**
- `get_attr(name)` - Get instance attribute (searches class if not found)
- `set_attr(name, value)` - Set instance attribute

---

## Performance Characteristics

Based on profiling a typical workload:

| Component | Runtime | Calls | % of Total |
|-----------|---------|-------|------------|
| `eval_expr()` | 24ms | 7,490 | 45% |
| `isinstance()` | 7ms | 46,559 | 13% |
| `exec_stmt()` | 5ms | 1,251 | 9% |
| `Env.get()` | 1ms | 4,637 | 2% |

**Key Insights:**
- Expression evaluation dominates runtime
- Excessive `isinstance()` calls suggest type dispatch could be optimized
- Environment lookups are efficient
- Statement execution is relatively fast

See [PERFORMANCE_ANALYSIS.md](../development/PERFORMANCE_ANALYSIS.md) for detailed optimization recommendations.
