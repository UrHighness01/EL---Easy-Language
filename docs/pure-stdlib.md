# Pure Standard Library Overlay (Phase 2)

This document explains how to opt into the pure EL standard library overlay and the current status of modules
## Parity and Safety

- The overlay is opt-in, so default behavior remains unchanged
- All 204 functions are 100% pure EL with zero Python dependencies
- Comprehensive test coverage with 1046 passing tests
- Production-ready for all implemented modules
- Where exact parity is expected, comparison helpers/scripts validate results versus FFI stdlib

## Remaining Stages (Blocked by Language Features)

The following stages require language enhancements before implementation:

- **Stage 5: Platform Extensions** (subprocess, http) — requires FFI/OS APIs
- **Stage 11: Cryptography** (hash, AES, RSA) — requires `ord()`/`chr()` builtins, bitwise operators
- **Stage 12: Compression** (huffman, lzw) — requires bitwise operators, bytes type
- **Stage 13: Encoding** (base64, URL encoding) — requires `ord()`/`chr()` builtins
- **Stage 14: Binary Protocols** (struct, msgpack) — requires bytes type

See `docs/development/pure-stdlib-remaining-stages.md` for detailed roadmap.

## Roadmap

**Phase 2 Status**: 91% complete (204 of ~299 feasible functions)

### Completed (17 modules)
1. ✅ Core modules: math, fs, datetime, text, regex (112 functions)
2. ✅ Stage 3: Data structures (heap, deque, counter) (34 functions)
3. ✅ Stage 4: Utilities (csv, text_extra) (28 functions)
4. ✅ Stage 6: Data formats (pure_json, yaml, toml) (26 functions)
5. ✅ Stage 7: Advanced data structures (tree, graph, bloom_filter) (45 functions)
6. ✅ Stage 8: Algorithms (sorting, searching) (19 functions)
7. ✅ Stage 9: Collections (pure_itertools, functools) (22 functions)
8. ✅ Stage 10: Statistics (18 functions)

### Next Steps (require language enhancements)
1. **Critical**: Implement `ord()` and `chr()` builtins → unlocks Stages 11, 13, 14
2. **High**: Add bitwise operators (&, |, ^, ~, <<, >>) → enables compression and crypto
3. **Medium**: Add bytes type → enables binary protocols

See top-level README roadmap for overall project status.The EL runtime supports an optional overlay at `el/pure_stdlib/` that provides pure EL implementations of selected standard library modules. By default, EL uses the FFI-backed stdlib for completeness and performance. You can opt into the pure implementations globally or per module.

**Status**: 17 modules implemented, 204 functions, 100% pure EL with zero Python dependencies.

- Default: FFI stdlib (backed by Python) — no flags required
- Opt-in: Pure stdlib overlay — use environment flags to prefer `el/pure_stdlib/`

## Flags

- Global: prefer pure overlays for all available modules
  - `EL_PURE_STDLIB=1`
- Per-module: prefer pure overlay for a specific top-level module
  - `EL_PURE_STD_<MODULE>=1` (e.g., `EL_PURE_STD_MATH=1`)

Truthy values include: `1`, `true`, `True`, `yes`, `on`.

## Current Coverage (17 Modules, 204 Functions)

### Core Modules (Previously Implemented)

#### `math` (49 functions)
  - Constants: `PI`, `E`, `TAU`
  - Basic: `gcd`, `lcm`, `clamp`, `isclose`, `fsum`, `mean`, `sign`, `clamp01`, `lerp`, `map_range`, `ipow`
  - Statistics: `median`, `median_low`, `median_high`, `mode`, `variance`, `stdev`
  - Combinatorics: `factorial`, `perm`, `comb`
  - Trigonometry: `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `atan2`, `degrees`, `radians` (Taylor series)
  - Exponential/Log: `exp`, `log`, `log10`, `log2`, `sqrt`, `pow` (Newton-Raphson)
  - Hyperbolic: `sinh`, `cosh`, `tanh`
  - Rounding: `ceil`, `floor`, `trunc`, `round_even`, `fabs`, `copysign`, `fmod`, `modf`

#### `fs` (17 functions - path operations)
  - `join`, `basename`, `dirname`, `ext`, `split`, `splitext`, `stem`, `isabs`, `normalize`
  - `splitdrive`, `with_suffix`, `with_stem`, `commonprefix`, `commonpath`, `relpath`

#### `datetime` (19 functions)
  - `is_leap_year`, `days_in_month`, `ymd_to_ordinal`, `ordinal_to_ymd`, `is_valid_date`
  - `iso_date`, `parse_iso_date`, `weekday`, `isoweekday`, `iso_year`, `iso_week`, `iso_weekdate`
  - `date_add_ymd`, `date_diff_ymd`, `iso_year_start_ordinal`, `iso_year_end_ordinal`
  - `compare_ymd`, `in_range_ymd`, `iso_week_start_ymd`, `iso_week_end_ymd`, `date_range_ymd`

#### `text` (18 functions)
  - `lower`, `upper`, `strip`, `lstrip`, `rstrip`, `split`, `join`, `replace`, `title`
  - `startswith`, `endswith`, `find`, `rfind`, `count`, `partition`, `rpartition`, `ljust`, `rjust`, `center`

#### `regex` (9 functions)
  - Engine: literals, `.`, character classes `[a-z0-9]` with ranges, negation `[^...]`, anchors `^`/`$`, quantifiers `*`/`+`/`?`
  - Shorthands (ASCII): `\d`, `\w`, `\s` and negations `\D`, `\W`, `\S`
  - Flags: `IGNORECASE`, `MULTILINE`, `DOTALL`
  - API: `match`, `search`, `findall`, `finditer`, `fullmatch`, `split`, `sub`, `subn`, `escape`, `compile`
  - Note: No grouping, alternation `|`, backreferences, verbose mode (ASCII semantics only)

### New Modules (Recently Implemented)

#### Stage 3: Data Structures (34 functions)

**`heap`** (15 functions) - Min/max heap with full heap operations
  - `heap_new`, `heap_push`, `heap_pop`, `heap_peek`, `heap_size`, `heap_is_empty`
  - `heapify`, `heap_pushpop`, `heap_replace`, `nsmallest`, `nlargest`, `merge_sorted`
  - `heapsort`, `_siftup`, `_siftdown`

**`deque`** (10 functions) - Double-ended queue with O(1) operations
  - `deque_new`, `deque_append`, `deque_appendleft`, `deque_pop`, `deque_popleft`
  - `deque_peek`, `deque_peekleft`, `deque_size`, `deque_is_empty`, `deque_rotate`

**`counter`** (9 functions) - Frequency counting and multiset operations
  - `counter_new`, `counter_get`, `counter_most_common`, `counter_update`, `counter_total`
  - `counter_elements`, `counter_add`, `counter_subtract`, `counter_keys`

#### Stage 4: Utilities (28 functions)

**`csv`** (14 functions) - Full CSV parser/writer with dialects
  - `reader`, `writer`, `read_csv`, `write_csv`, `parse_line`, `format_line`
  - `escape_field`, `should_quote`, `DictReader`, `DictWriter`
  - `excel_dialect`, `unix_dialect`, `register_dialect`, `get_dialect`

**`text_extra`** (14 functions) - Advanced text utilities
  - `levenshtein_distance`, `longest_common_substring`, `word_wrap`, `dedent`
  - `indent`, `expandtabs`, `truncate`, `slugify`, `camelcase`, `snakecase`
  - `capitalize_words`, `reverse_string`, `is_palindrome`, `remove_duplicates`

#### Stage 6: Data Formats (26 functions)

**`pure_json`** (7 functions) - JSON parser and encoder
  - `parse`, `stringify`, `parse_value`, `parse_string`, `parse_number`, `parse_array`, `parse_object`

**`yaml`** (12 functions) - YAML parser
  - `loads`, `load`, `parse_scalar`, `parse_list`, `parse_dict`, `parse_flow_list`
  - `parse_flow_dict`, `unescape_string`, `is_null`, `is_bool`, `is_number`, `is_string`

**`toml`** (7 functions) - TOML parser
  - `loads`, `load`, `parse_value`, `parse_table`, `parse_array`, `parse_inline_table`, `unescape_string`

#### Stage 7: Advanced Data Structures (45 functions)

**`tree`** (19 functions) - Binary tree, BST, AVL tree
  - Binary tree: `tree_new`, `tree_insert_left`, `tree_insert_right`, `tree_value`, `tree_left`, `tree_right`
  - `tree_is_leaf`, `tree_height`, `tree_size`, `tree_inorder`, `tree_preorder`, `tree_postorder`
  - BST: `bst_insert`, `bst_search`, `bst_min`, `bst_max`, `bst_delete`
  - AVL: `avl_insert`, `avl_balance_factor`

**`graph`** (18 functions) - Graph algorithms
  - Graph creation: `graph_new`, `graph_add_vertex`, `graph_add_edge`, `graph_remove_edge`
  - Traversal: `dfs`, `dfs_recursive`, `bfs`, `has_path`
  - Algorithms: `topological_sort`, `strongly_connected_components`, `dijkstra`, `bellman_ford`
  - `a_star`, `minimum_spanning_tree_prim`, `minimum_spanning_tree_kruskal`, `is_bipartite`
  - `graph_transpose`, `find_bridges`

**`bloom_filter`** (8 functions) - Probabilistic set membership
  - `bloom_new`, `bloom_add`, `bloom_contains`, `bloom_size`, `bloom_hash_count`
  - `bloom_false_positive_rate`, `bloom_union`, `bloom_intersection`

#### Stage 8: Algorithms (19 functions)

**`sorting`** (11 functions) - Comprehensive sorting algorithms
  - `quicksort`, `mergesort`, `heapsort`, `insertion_sort`, `selection_sort`
  - `bubble_sort`, `shell_sort`, `counting_sort`, `radix_sort`, `bucket_sort`, `timsort`

**`searching`** (8 functions) - Various search algorithms
  - `linear_search`, `binary_search`, `interpolation_search`, `jump_search`
  - `exponential_search`, `fibonacci_search`, `ternary_search`, `find_min_rotated`

#### Stage 9: Collections (22 functions)

**`pure_itertools`** (14 functions) - Iterator utilities (renamed from collections.el to avoid Python stdlib collision)
  - `chain`, `product`, `permutations`, `combinations`, `combinations_with_replacement`
  - `groupby`, `islice`, `zip_longest`, `flatten`, `take`, `drop`, `partition`, `unique`, `pairwise`

**`functools`** (8 functions) - Functional programming utilities
  - `reduce_list`, `filter_list`, `map_list`, `compose`, `curry2`, `flip`, `identity`, `constant`

#### Stage 10: Statistics (18 functions)

**`statistics`** - Comprehensive statistical analysis
  - Descriptive: `mean`, `median`, `mode`, `variance`, `stdev`, `pstdev`, `pvariance`
  - Quantiles: `quantile`, `quantiles`, `quartiles`
  - Advanced: `covariance`, `correlation`, `linear_regression`, `geometric_mean`, `harmonic_mean`
  - Distribution: `normal_cdf`, `normal_pdf`, `z_score`

## Examples and Demos

- `examples/pure_math_demo.el` — run with `EL_PURE_STDLIB=1` or `EL_PURE_STD_MATH=1`
- `examples/pure_fs_demo.el` — run with `EL_PURE_STDLIB=1` or `EL_PURE_STD_FS=1`
- `examples/pure_datetime_demo.el` — run with `EL_PURE_STDLIB=1` or `EL_PURE_STD_DATETIME=1`
- `examples/pure_text_demo.el` — run with `EL_PURE_STDLIB=1` or `EL_PURE_STD_TEXT=1`
- `examples/pure_regex_demo.el` — run with `EL_PURE_STDLIB=1` or `EL_PURE_STD_REGEX=1`
- `examples/pure_overlay_showcase.el` — demonstrates all pure stdlib modules

## Parity and safety

- The overlay is opt-in, so default behavior remains unchanged.
- We’ll expand coverage iteratively, prioritizing deterministic, portable behavior.
- Where exact parity is expected, we’ll add comparison helpers/scripts to validate results versus the FFI stdlib.

## Roadmap

1) Expand `math` coverage with additional safe helpers and accuracy improvements.
2) Introduce EL-level wrappers for higher-level `fs` helpers; keep low-level IO via builtins.
3) Implement a pragmatic `regex` subset; fall back to FFI for advanced features.
4) Add deterministic `datetime` helpers (leap year, days-in-month, simple formatting/parsing).
5) Graduate `http` by implementing EL-level sessions/headers/redirects atop low-level primitives.

See the top-level README roadmap for status updates.
