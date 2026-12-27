# Pure EL Graph Algorithms — BFS, DFS, topological sort

def bfs(graph, start):
    visited = {}
    result = []
    q = [start]
    visited[start] = true
    while len(q) > 0:
        node = q[0]
        q = q[1:]
        result = append(result, node)
        if node in graph:
            neighbors = graph[node]
            i = 0
            while i < len(neighbors):
                n = neighbors[i]
                if not (n in visited):
                    visited[n] = true
                    q = append(q, n)
                i = i + 1
    return result

def dfs(graph, start):
    visited = {}
    result = []
    st = [start]
    while len(st) > 0:
        node = st[len(st) - 1]
        st = st[0:len(st) - 1]
        if not (node in visited):
            visited[node] = true
            result = append(result, node)
            if node in graph:
                neighbors = graph[node]
                i = len(neighbors) - 1
                while i >= 0:
                    st = append(st, neighbors[i])
                    i = i - 1
    return result

def topological_sort(graph):
    # Iterative DFS post-order, one neighbor at a time per stack frame
    # (an explicit [node, next_neighbor_index] frame), mirroring what a
    # plain recursive DFS would do. Batch-pushing *all* of a node's
    # neighbors at once (the earlier approach) lets LIFO popping visit
    # them in reverse order and, worse, lets a neighbor already queued
    # by one ancestor look "already handled" to a second ancestor that
    # reaches it before it actually finishes - which both produces
    # duplicate entries in the result and can finish a node before a
    # dependency it points to has actually finished, corrupting the
    # order. Processing exactly one neighbor per visit to the top frame,
    # and only marking a node `visited` once every neighbor has been
    # fully finished, avoids both problems.
    visited = {}
    in_progress = {}
    result = []
    for start in graph:
        if start in visited:
            continue
        stack = [[start, 0]]
        in_progress[start] = true
        while len(stack) > 0:
            frame = stack[len(stack) - 1]
            node = frame[0]
            idx = frame[1]
            neighbors = graph[node] if node in graph else []
            if idx < len(neighbors):
                frame[1] = idx + 1
                nxt = neighbors[idx]
                if not (nxt in visited) and not (nxt in in_progress):
                    in_progress[nxt] = true
                    stack = append(stack, [nxt, 0])
            else:
                visited[node] = true
                del in_progress[node]
                result = append(result, node)
                stack = stack[0:len(stack) - 1]
    rev = []
    i = len(result) - 1
    while i >= 0:
        rev = append(rev, result[i])
        i = i - 1
    return rev
