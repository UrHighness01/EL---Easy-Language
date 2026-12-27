# Tests for graph module
import graph

def test_create_add_node():
    g = graph.create_graph()
    graph.add_node(g, "A")
    graph.add_node(g, "B")

    assert graph.has_node(g, "A")
    assert graph.has_node(g, "B")
    assert not graph.has_node(g, "C")
    assert graph.node_count(g) == 2
    print("✓ test_create_add_node")

def test_add_edge():
    g = graph.create_graph()
    graph.add_edge(g, "A", "B", 1)
    graph.add_edge(g, "B", "C", 1)

    assert graph.has_edge(g, "A", "B")
    assert graph.has_edge(g, "B", "C")
    assert not graph.has_edge(g, "A", "C")
    print("✓ test_add_edge")

def test_get_neighbors():
    g = graph.create_graph()
    graph.add_edge(g, "A", "B", 1)
    graph.add_edge(g, "A", "C", 1)

    neighbors = graph.get_neighbors(g, "A")
    assert len(neighbors) == 2
    assert "B" in neighbors
    assert "C" in neighbors
    print("✓ test_get_neighbors")

def test_bfs():
    g = graph.create_graph()
    graph.add_edge(g, "A", "B", 1)
    graph.add_edge(g, "A", "C", 1)
    graph.add_edge(g, "B", "D", 1)
    graph.add_edge(g, "C", "D", 1)

    result = graph.bfs(g, "A")
    assert len(result) == 4
    assert result[0] == "A"
    print("✓ test_bfs")

def test_dfs():
    g = graph.create_graph()
    graph.add_edge(g, "A", "B", 1)
    graph.add_edge(g, "A", "C", 1)
    graph.add_edge(g, "B", "D", 1)

    result = graph.dfs(g, "A")
    assert len(result) == 4
    assert result[0] == "A"
    print("✓ test_dfs")

def test_has_path():
    g = graph.create_graph()
    graph.add_edge(g, "A", "B", 1)
    graph.add_edge(g, "B", "C", 1)
    graph.add_edge(g, "D", "E", 1)

    assert graph.has_path(g, "A", "C")
    assert not graph.has_path(g, "A", "E")
    print("✓ test_has_path")

def test_shortest_path():
    g = graph.create_graph()
    graph.add_edge(g, "A", "B", 1)
    graph.add_edge(g, "A", "C", 1)
    graph.add_edge(g, "B", "D", 1)
    graph.add_edge(g, "C", "D", 1)

    path = graph.shortest_path(g, "A", "D")
    assert path != null
    assert len(path) == 3
    assert path[0] == "A"
    assert path[len(path) - 1] == "D"
    print("✓ test_shortest_path")

def test_dijkstra():
    g = graph.create_graph()
    graph.add_edge(g, "A", "B", 4)
    graph.add_edge(g, "A", "C", 2)
    graph.add_edge(g, "C", "B", 1)
    graph.add_edge(g, "B", "D", 5)
    graph.add_edge(g, "C", "D", 8)

    result = graph.dijkstra(g, "A", "D")
    assert result != null
    assert result["distance"] == 8
    assert result["path"][0] == "A"
    assert result["path"][len(result["path"]) - 1] == "D"
    print("✓ test_dijkstra")

def test_undirected_edge():
    g = graph.create_graph()
    graph.add_undirected_edge(g, "A", "B", 1)

    assert graph.has_edge(g, "A", "B")
    assert graph.has_edge(g, "B", "A")
    print("✓ test_undirected_edge")

def test_topological_sort():
    g = graph.create_graph()
    graph.add_edge(g, "A", "B", 1)
    graph.add_edge(g, "A", "C", 1)
    graph.add_edge(g, "B", "D", 1)
    graph.add_edge(g, "C", "D", 1)

    result = graph.topological_sort(g)
    assert len(result) == 4

    a_idx = 0
    d_idx = 0
    i = 0
    while i < len(result):
        if result[i] == "A":
            a_idx = i
        if result[i] == "D":
            d_idx = i
        i = i + 1

    assert a_idx < d_idx
    print("✓ test_topological_sort")

def test_is_cyclic():
    g1 = graph.create_graph()
    graph.add_edge(g1, "A", "B", 1)
    graph.add_edge(g1, "B", "C", 1)
    assert not graph.is_cyclic(g1)

    g2 = graph.create_graph()
    graph.add_edge(g2, "A", "B", 1)
    graph.add_edge(g2, "B", "C", 1)
    graph.add_edge(g2, "C", "A", 1)
    assert graph.is_cyclic(g2)
    print("✓ test_is_cyclic")

def test_edge_count():
    g = graph.create_graph()
    graph.add_edge(g, "A", "B", 1)
    graph.add_edge(g, "B", "C", 1)
    graph.add_edge(g, "A", "C", 1)

    assert graph.edge_count(g) == 3
    print("✓ test_edge_count")

def test_add_edge_zero_weight_preserved():
    g = graph.create_graph()
    graph.add_edge(g, "A", "B", 0)
    graph.add_edge(g, "B", "C", 5)

    assert g["edges"]["A"][0]["weight"] == 0

    result = graph.dijkstra(g, "A", "C")
    assert result["distance"] == 5
    print("✓ test_add_edge_zero_weight_preserved")

def run_all():
    test_create_add_node()
    test_add_edge()
    test_get_neighbors()
    test_bfs()
    test_dfs()
    test_has_path()
    test_shortest_path()
    test_dijkstra()
    test_add_edge_zero_weight_preserved()
    test_undirected_edge()
    test_topological_sort()
    test_is_cyclic()
    test_edge_count()
    print("\n✅ All graph tests passed!")

run_all()
