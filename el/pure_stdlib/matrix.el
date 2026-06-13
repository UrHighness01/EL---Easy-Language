# matrix.el — Pure EL matrix operations and linear algebra
# No external dependencies. Works entirely in EL.
#
# Matrices are represented as lists of rows (list of lists).
# Example: [[1, 2], [3, 4]] is a 2x2 matrix.
#
# Functions:
#   matrix_create(rows, cols, fill) -> matrix
#   matrix_identity(n) -> n×n identity matrix
#   matrix_zeros(rows, cols) -> zero matrix
#   matrix_ones(rows, cols) -> ones matrix
#   matrix_rows(m) -> number of rows
#   matrix_cols(m) -> number of columns
#   matrix_get(m, row, col) -> element
#   matrix_set(m, row, col, val) -> new matrix with element set
#   matrix_row(m, i) -> i-th row as list
#   matrix_col(m, j) -> j-th column as list
#   matrix_add(a, b) -> element-wise addition
#   matrix_sub(a, b) -> element-wise subtraction
#   matrix_scale(m, scalar) -> scalar multiplication
#   matrix_mul(a, b) -> matrix multiplication
#   matrix_transpose(m) -> transposed matrix
#   matrix_trace(m) -> sum of diagonal elements
#   matrix_diagonal(m) -> diagonal as list
#   matrix_is_square(m) -> bool
#   matrix_is_symmetric(m) -> bool
#   matrix_dot(v1, v2) -> dot product of two vectors
#   matrix_norm_frobenius(m) -> Frobenius norm
#   matrix_to_str(m) -> printable string
#   matrix_from_rows(rows) -> matrix
#   matrix_hstack(a, b) -> horizontally stacked matrix
#   matrix_vstack(a, b) -> vertically stacked matrix
#   matrix_slice_rows(m, start, end) -> sub-matrix (selected rows)
#   matrix_slice_cols(m, start, end) -> sub-matrix (selected columns)
#   matrix_minor(m, row, col) -> matrix with row and col removed
#   matrix_det2x2(m) -> determinant of 2x2 matrix
#   matrix_det3x3(m) -> determinant of 3x3 matrix
#   matrix_det(m) -> determinant (Laplace expansion, up to 4x4)
#   matrix_cofactor(m, row, col) -> cofactor
#   matrix_adjugate(m) -> adjugate (classical adjoint)
#   matrix_inverse2x2(m) -> inverse of 2x2 matrix
#   matrix_inverse(m) -> inverse via Gauss-Jordan elimination
#   matrix_lu_decompose(m) -> (L, U) decomposition (no pivoting)
#   matrix_solve(A, b) -> solve Ax=b via back-substitution
#   matrix_rank(m) -> rank via Gaussian elimination
#   matrix_map(m, fn) -> apply fn to each element
#   matrix_reduce_rows(m, fn) -> reduce each row
#   matrix_flatten(m) -> flatten to 1D list
#   matrix_reshape(lst, rows, cols) -> reshape 1D list to matrix
#   vector_add(v1, v2) -> vector addition
#   vector_sub(v1, v2) -> vector subtraction
#   vector_scale(v, scalar) -> scalar * vector
#   vector_norm(v) -> Euclidean norm
#   vector_normalize(v) -> unit vector
#   vector_cross3(v1, v2) -> cross product of 3D vectors
#   vector_outer(v1, v2) -> outer product matrix
#   linspace(start, stop, n) -> n evenly spaced values

# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------

def matrix_create(rows, cols, fill):
    m = []
    i = 0
    while i < rows:
        row = []
        j = 0
        while j < cols:
            row = row + [fill]
            j = j + 1
        m = m + [row]
        i = i + 1
    return m

def matrix_zeros(rows, cols):
    return matrix_create(rows, cols, 0)

def matrix_ones(rows, cols):
    return matrix_create(rows, cols, 1)

def matrix_identity(n):
    m = matrix_zeros(n, n)
    i = 0
    while i < n:
        row = m[i]
        row[i] = 1
        i = i + 1
    return m

def matrix_from_rows(rows):
    # rows is already a list of lists
    return rows

# ---------------------------------------------------------------------------
# Shape
# ---------------------------------------------------------------------------

def matrix_rows(m):
    return len(m)

def matrix_cols(m):
    if len(m) == 0:
        return 0
    return len(m[0])

def matrix_is_square(m):
    return matrix_rows(m) == matrix_cols(m)

# ---------------------------------------------------------------------------
# Access
# ---------------------------------------------------------------------------

def matrix_get(m, row, col):
    return m[row][col]

def matrix_set(m, row, col, val):
    # Returns new matrix with (row, col) set to val
    new_m = []
    i = 0
    while i < len(m):
        if i == row:
            new_row = []
            j = 0
            while j < len(m[i]):
                if j == col:
                    new_row = new_row + [val]
                else:
                    new_row = new_row + [m[i][j]]
                j = j + 1
            new_m = new_m + [new_row]
        else:
            new_m = new_m + [m[i]]
        i = i + 1
    return new_m

def matrix_row(m, i):
    return m[i]

def matrix_col(m, j):
    col = []
    for row in m:
        col = col + [row[j]]
    return col

def matrix_diagonal(m):
    n = matrix_rows(m)
    if matrix_cols(m) < n:
        n = matrix_cols(m)
    diag = []
    i = 0
    while i < n:
        diag = diag + [m[i][i]]
        i = i + 1
    return diag

def matrix_trace(m):
    diag = matrix_diagonal(m)
    total = 0
    for v in diag:
        total = total + v
    return total

# ---------------------------------------------------------------------------
# Symmetry
# ---------------------------------------------------------------------------

def matrix_is_symmetric(m):
    if not matrix_is_square(m):
        return false
    n = matrix_rows(m)
    i = 0
    while i < n:
        j = i + 1
        while j < n:
            if m[i][j] != m[j][i]:
                return false
            j = j + 1
        i = i + 1
    return true

# ---------------------------------------------------------------------------
# Arithmetic
# ---------------------------------------------------------------------------

def matrix_add(a, b):
    rows = matrix_rows(a)
    cols = matrix_cols(a)
    result = []
    i = 0
    while i < rows:
        row = []
        j = 0
        while j < cols:
            row = row + [a[i][j] + b[i][j]]
            j = j + 1
        result = result + [row]
        i = i + 1
    return result

def matrix_sub(a, b):
    rows = matrix_rows(a)
    cols = matrix_cols(a)
    result = []
    i = 0
    while i < rows:
        row = []
        j = 0
        while j < cols:
            row = row + [a[i][j] - b[i][j]]
            j = j + 1
        result = result + [row]
        i = i + 1
    return result

def matrix_scale(m, scalar):
    result = []
    for row in m:
        new_row = []
        for v in row:
            new_row = new_row + [v * scalar]
        result = result + [new_row]
    return result

def matrix_mul(a, b):
    rows_a = matrix_rows(a)
    cols_a = matrix_cols(a)
    cols_b = matrix_cols(b)
    result = matrix_zeros(rows_a, cols_b)
    i = 0
    while i < rows_a:
        j = 0
        while j < cols_b:
            total = 0
            k = 0
            while k < cols_a:
                total = total + a[i][k] * b[k][j]
                k = k + 1
            result = matrix_set(result, i, j, total)
            j = j + 1
        i = i + 1
    return result

def matrix_transpose(m):
    rows = matrix_rows(m)
    cols = matrix_cols(m)
    result = matrix_zeros(cols, rows)
    i = 0
    while i < rows:
        j = 0
        while j < cols:
            result = matrix_set(result, j, i, m[i][j])
            j = j + 1
        i = i + 1
    return result

# ---------------------------------------------------------------------------
# Vector operations
# ---------------------------------------------------------------------------

def matrix_dot(v1, v2):
    total = 0
    i = 0
    while i < len(v1):
        total = total + v1[i] * v2[i]
        i = i + 1
    return total

def vector_add(v1, v2):
    result = []
    i = 0
    while i < len(v1):
        result = result + [v1[i] + v2[i]]
        i = i + 1
    return result

def vector_sub(v1, v2):
    result = []
    i = 0
    while i < len(v1):
        result = result + [v1[i] - v2[i]]
        i = i + 1
    return result

def vector_scale(v, scalar):
    result = []
    for x in v:
        result = result + [x * scalar]
    return result

def vector_norm(v):
    total = 0
    for x in v:
        total = total + x * x
    return total ** 0.5

def vector_normalize(v):
    n = vector_norm(v)
    if n == 0:
        return v
    return vector_scale(v, 1.0 / n)

def vector_cross3(v1, v2):
    cx = v1[1] * v2[2] - v1[2] * v2[1]
    cy = v1[2] * v2[0] - v1[0] * v2[2]
    cz = v1[0] * v2[1] - v1[1] * v2[0]
    return [cx, cy, cz]

def vector_outer(v1, v2):
    m = []
    for x in v1:
        row = []
        for y in v2:
            row = row + [x * y]
        m = m + [row]
    return m

# ---------------------------------------------------------------------------
# Norms
# ---------------------------------------------------------------------------

def matrix_norm_frobenius(m):
    total = 0
    for row in m:
        for v in row:
            total = total + v * v
    return total ** 0.5

# ---------------------------------------------------------------------------
# Stacking
# ---------------------------------------------------------------------------

def matrix_hstack(a, b):
    result = []
    i = 0
    while i < matrix_rows(a):
        result = result + [a[i] + b[i]]
        i = i + 1
    return result

def matrix_vstack(a, b):
    result = []
    for row in a:
        result = result + [row]
    for row in b:
        result = result + [row]
    return result

# ---------------------------------------------------------------------------
# Slicing
# ---------------------------------------------------------------------------

def matrix_slice_rows(m, start, end):
    return m[start:end]

def matrix_slice_cols(m, start, end):
    result = []
    for row in m:
        result = result + [row[start:end]]
    return result

# ---------------------------------------------------------------------------
# Minor and cofactor
# ---------------------------------------------------------------------------

def matrix_minor(m, row, col):
    result = []
    i = 0
    while i < matrix_rows(m):
        if i != row:
            new_row = []
            j = 0
            while j < matrix_cols(m):
                if j != col:
                    new_row = new_row + [m[i][j]]
                j = j + 1
            result = result + [new_row]
        i = i + 1
    return result

def matrix_det2x2(m):
    return m[0][0] * m[1][1] - m[0][1] * m[1][0]

def matrix_det3x3(m):
    a = m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
    b = m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
    c = m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0])
    return a - b + c

def matrix_cofactor(m, row, col):
    minor = matrix_minor(m, row, col)
    n = len(minor)
    if n == 1:
        det = minor[0][0]
    elif n == 2:
        det = matrix_det2x2(minor)
    elif n == 3:
        det = matrix_det3x3(minor)
    else:
        det = matrix_det(minor)
    sign = 1
    if (row + col) % 2 == 1:
        sign = -1
    return sign * det

def matrix_det(m):
    n = matrix_rows(m)
    if n == 1:
        return m[0][0]
    if n == 2:
        return matrix_det2x2(m)
    if n == 3:
        return matrix_det3x3(m)
    # Laplace expansion along first row
    total = 0
    j = 0
    while j < n:
        total = total + m[0][j] * matrix_cofactor(m, 0, j)
        j = j + 1
    return total

def matrix_adjugate(m):
    n = matrix_rows(m)
    result = matrix_zeros(n, n)
    i = 0
    while i < n:
        j = 0
        while j < n:
            result = matrix_set(result, j, i, matrix_cofactor(m, i, j))
            j = j + 1
        i = i + 1
    return result

def matrix_inverse2x2(m):
    det = matrix_det2x2(m)
    if det == 0:
        raise ValueError("Matrix is singular (determinant = 0)")
    r0 = [m[1][1] / det, -m[0][1] / det]
    r1 = [-m[1][0] / det, m[0][0] / det]
    return [r0, r1]

# ---------------------------------------------------------------------------
# Gauss-Jordan elimination for inverse
# ---------------------------------------------------------------------------

def matrix_inverse(m):
    n = matrix_rows(m)
    # Augment with identity
    aug = []
    i = 0
    while i < n:
        row = []
        for v in m[i]:
            row = row + [v * 1.0]
        j = 0
        while j < n:
            if j == i:
                row = row + [1.0]
            else:
                row = row + [0.0]
            j = j + 1
        aug = aug + [row]
        i = i + 1
    # Forward elimination
    i = 0
    while i < n:
        # Find pivot
        pivot_row = i
        max_val = abs(aug[i][i])
        k = i + 1
        while k < n:
            if abs(aug[k][i]) > max_val:
                max_val = abs(aug[k][i])
                pivot_row = k
            k = k + 1
        # Swap rows
        if pivot_row != i:
            tmp = aug[i]
            aug[i] = aug[pivot_row]
            aug[pivot_row] = tmp
        pivot = aug[i][i]
        if abs(pivot) < 0.000000000001:
            raise ValueError("Matrix is singular")
        # Scale pivot row
        j = 0
        while j < 2 * n:
            aug[i][j] = aug[i][j] / pivot
            j = j + 1
        # Eliminate column
        r = 0
        while r < n:
            if r != i:
                factor = aug[r][i]
                j = 0
                while j < 2 * n:
                    aug[r][j] = aug[r][j] - factor * aug[i][j]
                    j = j + 1
            r = r + 1
        i = i + 1
    # Extract right half
    result = []
    i = 0
    while i < n:
        row = aug[i][n:2*n]
        result = result + [row]
        i = i + 1
    return result

# ---------------------------------------------------------------------------
# LU decomposition (Doolittle, no pivoting)
# ---------------------------------------------------------------------------

def matrix_lu_decompose(m):
    n = matrix_rows(m)
    L = matrix_identity(n)
    U = matrix_zeros(n, n)
    i = 0
    while i < n:
        # Upper triangular
        j = i
        while j < n:
            sum_val = 0
            k = 0
            while k < i:
                sum_val = sum_val + L[i][k] * U[k][j]
                k = k + 1
            U = matrix_set(U, i, j, m[i][j] - sum_val)
            j = j + 1
        # Lower triangular
        j = i + 1
        while j < n:
            if U[i][i] == 0:
                raise ValueError("Zero pivot in LU decomposition")
            sum_val = 0
            k = 0
            while k < i:
                sum_val = sum_val + L[j][k] * U[k][i]
                k = k + 1
            L = matrix_set(L, j, i, (m[j][i] - sum_val) / U[i][i])
            j = j + 1
        i = i + 1
    return [L, U]

# ---------------------------------------------------------------------------
# Solve Ax = b
# ---------------------------------------------------------------------------

def matrix_solve(A, b):
    # Solve using Gauss-Jordan on augmented matrix [A|b]
    n = matrix_rows(A)
    aug = []
    i = 0
    while i < n:
        row = []
        for v in A[i]:
            row = row + [v * 1.0]
        row = row + [b[i] * 1.0]
        aug = aug + [row]
        i = i + 1
    # Forward elimination with partial pivoting
    i = 0
    while i < n:
        pivot_row = i
        max_val = abs(aug[i][i])
        k = i + 1
        while k < n:
            if abs(aug[k][i]) > max_val:
                max_val = abs(aug[k][i])
                pivot_row = k
            k = k + 1
        if pivot_row != i:
            tmp = aug[i]
            aug[i] = aug[pivot_row]
            aug[pivot_row] = tmp
        pivot = aug[i][i]
        if abs(pivot) < 0.000000000001:
            raise ValueError("Singular matrix: no unique solution")
        j = 0
        while j < n + 1:
            aug[i][j] = aug[i][j] / pivot
            j = j + 1
        r = 0
        while r < n:
            if r != i:
                factor = aug[r][i]
                j = 0
                while j < n + 1:
                    aug[r][j] = aug[r][j] - factor * aug[i][j]
                    j = j + 1
            r = r + 1
        i = i + 1
    # Extract solution
    x = []
    i = 0
    while i < n:
        x = x + [aug[i][n]]
        i = i + 1
    return x

# ---------------------------------------------------------------------------
# Rank
# ---------------------------------------------------------------------------

def matrix_rank(m):
    # Gaussian elimination to find rank
    rows = matrix_rows(m)
    cols = matrix_cols(m)
    a = []
    for row in m:
        new_row = []
        for v in row:
            new_row = new_row + [v * 1.0]
        a = a + [new_row]
    rank = 0
    row_idx = 0
    col_idx = 0
    while row_idx < rows and col_idx < cols:
        # Find pivot
        pivot = -1
        k = row_idx
        while k < rows:
            if abs(a[k][col_idx]) > 0.0000000001:
                pivot = k
                break
            k = k + 1
        if pivot < 0:
            col_idx = col_idx + 1
            continue
        tmp = a[row_idx]
        a[row_idx] = a[pivot]
        a[pivot] = tmp
        # Scale
        pv = a[row_idx][col_idx]
        j = col_idx
        while j < cols:
            a[row_idx][j] = a[row_idx][j] / pv
            j = j + 1
        # Eliminate
        r = 0
        while r < rows:
            if r != row_idx:
                factor = a[r][col_idx]
                j = col_idx
                while j < cols:
                    a[r][j] = a[r][j] - factor * a[row_idx][j]
                    j = j + 1
            r = r + 1
        rank = rank + 1
        row_idx = row_idx + 1
        col_idx = col_idx + 1
    return rank

# ---------------------------------------------------------------------------
# Functional operations
# ---------------------------------------------------------------------------

def matrix_map(m, fn):
    result = []
    for row in m:
        new_row = []
        for v in row:
            new_row = new_row + [fn(v)]
        result = result + [new_row]
    return result

def matrix_reduce_rows(m, fn):
    result = []
    for row in m:
        if len(row) == 0:
            result = result + [null]
            continue
        acc = row[0]
        i = 1
        while i < len(row):
            acc = fn(acc, row[i])
            i = i + 1
        result = result + [acc]
    return result

def matrix_flatten(m):
    result = []
    for row in m:
        for v in row:
            result = result + [v]
    return result

def matrix_reshape(lst, rows, cols):
    m = []
    i = 0
    while i < rows:
        row = lst[i*cols:(i+1)*cols]
        m = m + [row]
        i = i + 1
    return m

# ---------------------------------------------------------------------------
# Printing
# ---------------------------------------------------------------------------

def _fmt_num(v):
    if type(v) == "float":
        s = str(v)
        # Truncate to reasonable length
        if len(s) > 8:
            s = s[0:8]
        return s
    return str(v)

def matrix_to_str(m):
    rows = matrix_rows(m)
    if rows == 0:
        return "[]"
    # Find max column widths
    cols = matrix_cols(m)
    widths = []
    j = 0
    while j < cols:
        max_w = 0
        i = 0
        while i < rows:
            w = len(_fmt_num(m[i][j]))
            if w > max_w:
                max_w = w
            i = i + 1
        widths = widths + [max_w]
        j = j + 1
    lines = []
    i = 0
    while i < rows:
        parts = []
        j = 0
        while j < cols:
            s = _fmt_num(m[i][j])
            w = widths[j]
            while len(s) < w:
                s = " " + s
            parts = parts + [s]
            j = j + 1
        lines = lines + ["[ " + parts.join("  ") + " ]"]
        i = i + 1
    return lines.join("\n")

# ---------------------------------------------------------------------------
# Linspace
# ---------------------------------------------------------------------------

def linspace(start, stop, n):
    if n == 1:
        return [start]
    step = (stop - start) / (n - 1)
    result = []
    i = 0
    while i < n:
        result = result + [start + i * step]
        i = i + 1
    return result
