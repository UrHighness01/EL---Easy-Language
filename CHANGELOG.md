# Changelog

All notable changes to this project will be documented in this file.

## Unreleased

- **`port_scanner.el` example program**: TCP port scanner written in EL using the socket FFI wrapper. Supports custom port ranges, comma-separated port lists, service name detection for 27 common ports, configurable timeout, and table/JSON output. 14 new tests. Full suite 2105 passed.
- **`stdlib/re.py` FFI wrapper tests**: 29 new tests covering `re.match`, `re.search`, `re.findall`, `re.sub`, `re.subn`, `re.split`, `re.fullmatch`, `re.compile` (search/findall/match/sub/split), `re.finditer`, `re.escape`, `re.IGNORECASE`, empty pattern edge case, unicode, and special characters. Fixed roadmap in README to mark `bytes`, `del`, `global`/`nonlocal`, multiple inheritance, exception groups, file I/O, format specs, reflection builtins, iterator protocol, and pure EL argparse/logging/unittest modules as ✅ Complete. Full suite 2091 passed.
- **`csv_processor.el` and `log_analyzer.el` example programs**: Two substantial EL CLI tools demonstrating real-world usage. `csv_processor.el` provides CSV reading, column selection, row filtering (by condition), sorting, aggregation (count by group), table formatting, delimiter auto-detection, and multiple output formats. `log_analyzer.el` provides log parsing (ERROR/INFO/WARNING/DEBUG/CRITICAL/FATAL/TRACE), level filtering, message frequency analysis, and summary generation. 37 new tests across both programs, full suite 2062 passed.
- **Pure EL `unittest` module** (`pure_stdlib/unittest.el`): Self-hosting test framework implemented in pure EL. Supports `TestCase(name)` factory, `assertEqual`/`assertNotEqual`, `assertTrue`/`assertFalse`, `assertIn`/`assertNotIn`, `assertAlmostEqual` (with configurable places), `assertRaises`, `run_test`/`run_all`, and `summary` formatting. 29 new tests, full suite 2025 passed.
- **Pure EL `logging` module** (`pure_stdlib/logging.el`): Structured logging implemented in pure EL, replacing the FFI wrapper as the preferred module when `EL_PURE_STDLIB=1`. Supports `basicConfig` (with level/format/filename kwargs), `getLogger` (with singleton caching), module-level log functions (`debug`/`info`/`warning`/`error`/`critical`), logger-level methods (`logger_debug`/`logger_info`/`logger_warning`/`logger_error`/`logger_critical`), `logger_setLevel`, `getLogRecords`, and `DEBUG`/`INFO`/`WARNING`/`ERROR`/`CRITICAL` constants with level filtering. 20 new tests, full suite 1996 passed.
- **Pure EL `argparse` module** (`pure_stdlib/argparse.el`): Full CLI argument parsing implemented in pure EL, replacing the FFI wrapper as the preferred module when `EL_PURE_STDLIB=1`. Supports `ArgumentParser`, `add_argument` (optionals, positionals, type conversion, choices, nargs, required, defaults), `add_flag`, `parse_args`, `parse_known_args`, `get`, `print_help`, `add_subparsers`/`add_subparser`. 20 new tests, full suite 1976 passed.
- **`hashlib` / `logging` / `urllib` / `shlex` / `tempfile` FFI wrappers**: Five new stdlib modules completing the CLI and web-scraper toolkit. `hashlib` exposes `md5`, `sha1`, `sha256`, `sha512`, `sha3_256`, `blake2b`, `blake2s` as hex-string functions. `logging` exposes `basicConfig`, `getLogger`, `debug`/`info`/`warning`/`error`/`critical`, `logger_*` methods, and `DEBUG`/`INFO`/`WARNING`/`ERROR`/`CRITICAL` constants. `urllib` exposes `get`/`post` HTTP functions plus `urlencode`/`urldecode`, `quote`/`unquote`, `urlparse`, `urljoin`. `shlex` exposes `split`/`quote`/`join`. `tempfile` exposes `mkstemp`/`mkdtemp`/`gettempdir`/`NamedTemporaryFile`. 30 new tests, full suite 1941 passed.
- **`argparse` FFI wrapper**: `ArgumentParser(prog, description)` creates a parser; `add_argument(parser, name, type, default, help, positional, nargs, action, choices, required)` supports `"int"`, `"float"`, `"str"` type strings and positional args; `add_flag(parser, name)` adds boolean store_true flags; `parse_args(parser, args)` returns a dict; `parse_known_args` returns `[dict, remaining]`; `get(dict, key, default)` retrieves values; `add_subparsers`/`add_subparser` for subcommands; `print_help`; 8 new tests.
- **Pure stdlib tests** (`compression`, `msgpack`, `struct`): 17 new tests covering RLE encode/decode round-trip, LZW compress/decompress round-trip, Huffman build-tree/encode/decode, calculate_frequencies, compression_ratio; msgpack integer/string/list/null/boolean encode-decode and packb/unpackb; struct calcsize for B/H/I, pack/unpack single and multi-field formats.
- **Pure stdlib tests** (`collections_extra`, `crypto`, `toml`, `yaml`): 26 new tests covering Counter/most_common/update, defaultdict with EL callable factory, OrderedDict insert/get/keys/popitem, deque append/pop/list, namedtuple create/get/fields; SHA-256/MD5/SHA-1 hash functions with known vectors, HMAC-SHA256, compare_digest; TOML loads (string/int/bool/float/array keys) and dumps round-trip; YAML loads (scalar string, integer, boolean, nested mapping, list).
- **Pure stdlib tests** (`encoding`, `datetime`, `fs`, `text_extra`, `regex`): 42 new tests covering base64/base32/hex/URL encoding round-trips; Gregorian calendar arithmetic (leap year, days-in-month, weekday, ISO date, date_add, date_diff, compare); pure path manipulation (join, basename, dirname, ext, stem, splitext, isabs, with_suffix); extended string utilities (reverse, palindrome, swap_case, truncate, count_substr, removeprefix, removesuffix, zfill, Levenshtein distance, rfind, center); pure regex engine (search, findall, sub, split, rematch, fullmatch, escape). Fixed `ordinal_to_ymd` bug in `datetime.el` (wrong epoch offset caused January/February results to be 2 months off — corrected from `z = n-1` to `z = n+305` following Howard Hinnant's civil-date algorithm). Fixed interpreter bug where `UserExceptionEL` propagating through binary-expression evaluation was incorrectly wrapped as `RuntimeErrorEL`, breaking bare `except:` handlers in pure EL modules (added `except UserExceptionEL: raise` guard at 7 call sites).
- **Pure stdlib tests** (`pure_itertools`, `tree`): 15 new tests covering `chain`, `product`, `combinations`, `permutations`, `islice`, `flatten`, `take`, `drop`, `unique`, `zip_lists` (returns dict pairs), and BST operations (`bst_insert`, `bst_search`, `bst_min`, `bst_max`, `bst_inorder`, `bst_preorder`, `bst_height`).
- **Pure stdlib tests** (`statistics`, `text`, `functools`, `graph`): 40 new tests covering statistical functions (mean, median, mode, variance, stdev, correlation), text utilities (upper/lower/strip/split/join/replace/find/count/title), higher-order functions (map/filter/reduce/partial/compose/identity/constant/apply), and graph primitives (nodes, directed/undirected edges, BFS, neighbor lookup).
- **Pure stdlib algorithm tests** (`heap`, `sorting`, `searching`, `deque`): 20 new tests covering min-heap push/pop/heapify/nsmallest/nlargest, quicksort/mergesort/heapsort/insertion_sort/bubble_sort/is_sorted, binary/linear/exponential search, first/last occurrence, and deque append/pop/peek operations.
- **Pure stdlib tests** (`pure_json`, `math`, `csv`): 39 new tests exercising pure EL implementations; `pure_json.loads`/`dumps` round-trip; `math.gcd`, `lcm`, `clamp`, `mean`, `sign`, `lerp`, `ipow`, `median`, `isclose`, `fsum`, `map_range`; `csv.reader`/`writer`, quoted fields, custom delimiter, `count_columns`/`count_rows`/`get_column`.
- **`time` stdlib tests**: 5 new tests covering `time.time()`, `time.sleep()`, `time.now()`, `time.perf_counter()`, `time.monotonic()`.
- **Tier 3 stdlib tests** (`json`, `os`, `sys`, `collections`, `functools`, `itertools`, `random`): added test coverage for 7 existing-but-untested stdlib modules; fixed `functools.reduce` and `functools.partial` to call EL functions correctly via `_interp_ref` injection; fixed `PythonObject` to support subscript assignment (`od['k'] = v`, `dd['k'] = v`) and dict-subclass mutation; fixed `python_to_el` to not flatten dict subclasses (`Counter`, `defaultdict`, `OrderedDict`) to plain dicts; 62 new tests.
- **`socket` FFI wrapper**: `socket.socket()` creates TCP socket; `.bind(host, port)`, `.listen(backlog)`, `.accept()` for servers; `.connect(host, port)`, `.sendall(data)`, `.recv(bufsize)` for clients; `.settimeout()`, `.setsockopt()`, `.setblocking()`, `.close()`; `gethostname()`, `gethostbyname()`; constants `AF_INET`, `SOCK_STREAM`, `SOL_SOCKET`, `SO_REUSEADDR`; string data auto-encoded/decoded; 8 new tests including loopback TCP echo.
- **`subprocess` FFI wrapper**: `subprocess.run(args, capture_output, text, check, shell, cwd, timeout)` returns `CompletedProcess` object with `.returncode`, `.stdout`, `.stderr`, `.args`; `subprocess.check_output()` returns stdout or raises on non-zero; `subprocess.check_call()` runs and raises on failure; `PIPE`, `DEVNULL`, `STDOUT` constants; 14 new tests.
- **`pathlib.Path` OOP interface**: `pathlib.Path(x)` constructor exposed in EL pathlib stdlib; `Path(x) / y` path-joining via `/` operator; `.name`, `.stem`, `.suffix`, `.parent`, `.parts` attributes; `.exists()`, `.is_file()`, `.is_dir()`, `.glob()`, `.read_text()`, `.write_text()`, `.mkdir()`, `.rmdir()`, `.with_suffix()`, `.with_name()` methods; `PythonObject` in FFI now supports `__truediv__`, `__add__`, `__str__`, `__eq__`, `__iter__`, `__len__`, `__bool__` so wrapped Python objects participate in EL operators; 17 new tests.
- **Exception groups / `except*`**: `ExceptionGroup(msg, [e1, e2])` builtin creates a group object; `except* TypeError as eg:` syntax partitions the group by type, executing matched blocks with a sub-group and re-raising unmatched members; multiple `except*` branches supported; `ELExceptionGroup` class in interpreter; `TryExcept.except_star_handlers` field; 6 new tests.
- **`raise from`** (`raise X from Y`): `raise X from Y` stores cause in `__cause__` on the exception dict; `raise X from null` sets `__suppress_context__`; parser updated to consume optional `from expr`; `RaiseStmt.cause` field added; 5 new tests.
- **`global` / `nonlocal` statements**: `global x, y` directs assignments to root scope; `nonlocal x` directs to nearest enclosing scope defining the name; `Env.assign` and `Env.get` check `_global_names` / `_nonlocal_names` sets; `GLOBAL` and `NONLOCAL` tokens added; `GlobalStmt` / `NonlocalStmt` AST nodes; 9 new tests.
- **`del` statement**: `del x` (variable), `del lst[i]` / `del d[k]` (subscript), `del obj.attr` (instance attribute); `DEL` token added to lexer; `DelStmt` AST node; 11 new tests.
- **Multiple inheritance**: `class C(A, B, ...)` now accepted; C3 linearization MRO used for method resolution in both `ELClass.get_attr` and `ELInstance.get_attr`; `isinstance()` and `issubclass()` search full MRO; ClassDef exec resolves all base classes; 9 new tests including diamond inheritance.
- **Dunder operator dispatch** (`__add__`, `__sub__`, `__mul__`, `__truediv__`, `__floordiv__`, `__mod__`, `__pow__`, `__eq__`, `__ne__`, `__lt__`, `__gt__`, `__le__`, `__ge__`, `__len__`, `__contains__`, `__str__`): arithmetic / comparison / membership operators on `ELInstance` now dispatch to user-defined dunder methods; `__ne__` falls back to `not __eq__`; reflected operators (`__radd__` etc.) tried when left side has no method; `len()` and `str()` dispatch `__len__` / `__str__` on EL instances; `isinstance` / `issubclass` updated to unwrap BuiltinFunction wrappers over Python types; 14 new tests.
- **`iter()` / `next()` / iterator protocol**: added `iter()` and `next()` builtins; `for` loops and list comprehensions now dispatch `__iter__` / `__next__` on EL class instances; classes returning separate iterator objects work; `StopIteration` added as an EL `ExceptionClass`; common Python exception types (`TypeError`, `AttributeError`, `KeyError`, `IndexError`, `ZeroDivisionError`, `OSError`, etc.) registered in EL global env so EL code can catch them; 10 new tests.
- **`repr()` / `__repr__`**: added `repr()` builtin; dispatches `__repr__` on EL instances (with inheritance); falls back to `<ClassName object at 0xADDR>` when no method defined; EL classes return `<class 'Name'>`; Python scalars/collections delegate to Python's `repr()`; 14 new tests.
- **`hasattr()`, `getattr()`, `setattr()`, `delattr()`**: added all four reflection builtins; work on EL instances, EL classes, dicts (module namespaces), and Python objects; `getattr` supports a default value; `delattr` removes instance fields; 17 new tests.
- **`round()`, `divmod()`, `pow(x, y, mod)`**: added three math builtins; `round(x, ndigits)` with banker's rounding; `divmod(a, b)` returning a tuple (works with destructuring); `pow(base, exp)` and `pow(base, exp, mod)` for modular exponentiation; 21 new tests.
- **`format()` / f-string format specs**: added `format(value, spec='')` builtin; f-strings now support `{expr:spec}` syntax (e.g. `f"{pi:.2f}"`, `f"{n:08x}"`, `f"{name:>20}"`); top-level `:` detection in f-string parser handles slices/dicts inside expressions correctly; `FormattedValue` AST node; 25 new tests.
- **`open()` / file I/O**: added `open(path, mode, encoding)` builtin returning an `ELFile` context manager; supports text modes (`r`, `w`, `a`) and binary modes (`rb`, `wb`); methods: `read()`, `readline()`, `readlines()`, `write()`, `writelines()`, `seek()`, `tell()`, `flush()`, `close()`; iteration over lines; `.name` and `.closed` attributes; extended `with` statement to support plain Python callables as `__enter__`/`__exit__` (enables all Python context managers in EL); 13 new tests.
- **`bytes` / `bytearray` types**: added `bytes()` and `bytearray()` builtins (construct from int, list, string, or bytes); full support for indexing, slicing, iteration, concatenation, repetition, membership (`in`), and method access (`.hex()`, `.decode()`, `.append()`); `bytearray` index assignment (`ba[0] = 99`); `bytes_fromhex()` and `str_encode()` helpers; 34 new tests.

- Debugger: VM now has an interactive text-mode debugger with command parity to the interpreter (c/n/s, bt, l, p, watches, b/bl/bd/bc). Non-interactive JSON mode supports evaluated watches and conditional breakpoints with `condition_error` on failures. Pause events include `engine` and `schema_version` metadata. Docs updated (docs/debugger.md, docs/debugger-json.md) and tests added; full suite remains green.
 - VM JSON debugger: added `--debug-json-names` to include named locals and upvalues in verbose pause events (when available).
 - Debugger ergonomics: `--debug-commands-file` to source scripted sessions from a file; `--debug-json-out` to tee JSON pause events to a file while preserving stderr.
 - Debugger robustness (VM text mode): in non-interactive environments where stdin/stderr aren’t TTYs, default to `continue` without prompting to avoid hangs; use `--debug-commands` for scripted control.
 - Debugger JSON semantics (VM): deleting the active breakpoint via `bd N` before emission suppresses that pause; `bc` (clear all) does not suppress an already-triggered pause.
 - Schema: factored `locals_meta` into `$defs` in `docs/schemas/debugger_pause_event.schema.json` (no breaking changes; still Draft-07).
 - Debugger JSON paths: `--debug-json-paths posix|native` to normalize `file` fields in pause events (and frames/breakpoints) for cross‑OS consistency (default: native). Also honors `EL_DEBUG_JSON_PATHS=posix` when the CLI flag isn’t provided.

## 0.2.0.dev0 - 2025-10-04

- Breaking-ish default: `disable-next` now targets the next code-bearing line (skips intervening blank/comment-only lines). You can restore legacy behavior with:
	- `[lint] disable_next_mode = "physical"` (default remains `code`).
- CLI: `lint --explain-suppressions` reports a `disable-next-effective` map in text and JSON; `--effective-mode=code|physical` overrides per run.
- CLI: Subcommands are strict about their flags by default (e.g., `fmt` flags won’t bleed into `lint`). Set `EL_RELAXED_SUBCOMMANDS=1` (or `EL_STRICT_SUBCOMMANDS=0`) to downgrade to warnings during migration.
- Debugger (MVP): Interpreter-only stepping with `--debug`, breakpoints via `--break`, and scripted sessions via `--debug-commands`. See `docs/debugger.md` and README quick start.
- Formatter: `--format=json` report mode with `--write`, `--diff`, and `--check` support.
- Performance: small optimization to avoid recomputing suppressions during fix+lint sequential runs.
- Schemas: JSON Schemas for CLI outputs at `docs/schemas/` plus a field guide at `docs/json-fields.md`.
- Tests: Added coverage for merged disable-next effective mapping, config modes, CRLF handling, `disable-next=all` protection, and precedence edge cases.
- Docs: Updated README(s) and docs to reflect new semantics and schemas.

## 0.1.0

- Initial public release.
# Changelog

## 0.2.0 (Unreleased)
- Added `pass` statement.
- Added slicing syntax for lists: `a[start:end:step]`.
- Added built-ins: `abs`, `enumerate`, `zip`.
- Added list/sequence slice evaluation in interpreter.
- Added AST node `SliceExpr`.
- Added dictionary literals and runtime support.
- Added `assert` statement.
- Added function default parameter values (evaluated at call time).
- Added membership operator `in` for lists, strings, dict keys.
- Added `type()` builtin.
- Added keyword arguments in function calls.
- Added varargs (`*rest`) in function definitions.
- Added tuple literals and destructuring assignment.
 - Added keyword varargs capture (`**kw`) in function definitions.
 - Added call-site argument unpacking (`*seq`, `**mapping`).
 - Added basic runtime traceback display for errors.
 - Added nested tuple destructuring patterns.
 - Added typed exceptions (`BaseException`, `ValueError`, `RuntimeError`) with typed `except` and bare `raise` re-raise.
 - Implemented import system: `import`, `import as`, `from ... import ... [as ...]`, with module attribute access.
 - Added list comprehension with optional `if` filter.
	- Added dict comprehension with optional `if` filter.
	- Added support for multiple `for`/`if` clauses in list and dict comprehensions.
 - Added rest star pattern in tuple destructuring `(a, *rest, b)` with single `*` constraint.

## 0.1.0
- Initial release with expressions, functions, if/elif/else, while, for, break/continue, augmented assignments, basic built-ins, and tests.
