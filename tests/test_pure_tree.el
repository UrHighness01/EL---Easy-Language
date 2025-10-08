# Tests for tree module
import tree

def test_bst_insert_search():
    root = null
    root = tree.bst_insert(root, 5)
    root = tree.bst_insert(root, 3)
    root = tree.bst_insert(root, 7)
    root = tree.bst_insert(root, 1)

    assert tree.bst_search(root, 5)
    assert tree.bst_search(root, 3)
    assert tree.bst_search(root, 7)
    assert not tree.bst_search(root, 10)
    print("✓ test_bst_insert_search")

def test_bst_min_max():
    root = null
    root = tree.bst_insert(root, 5)
    root = tree.bst_insert(root, 3)
    root = tree.bst_insert(root, 7)
    root = tree.bst_insert(root, 1)
    root = tree.bst_insert(root, 9)

    assert tree.bst_min(root) == 1
    assert tree.bst_max(root) == 9
    print("✓ test_bst_min_max")

def test_bst_height():
    root = null
    root = tree.bst_insert(root, 5)
    root = tree.bst_insert(root, 3)
    root = tree.bst_insert(root, 7)

    height = tree.bst_height(root)
    assert height == 2
    print("✓ test_bst_height")

def test_bst_inorder():
    root = null
    root = tree.bst_insert(root, 5)
    root = tree.bst_insert(root, 3)
    root = tree.bst_insert(root, 7)
    root = tree.bst_insert(root, 1)
    root = tree.bst_insert(root, 9)

    result = tree.bst_inorder(root)
    assert result == [1, 3, 5, 7, 9]
    print("✓ test_bst_inorder")

def test_bst_preorder():
    root = null
    root = tree.bst_insert(root, 5)
    root = tree.bst_insert(root, 3)
    root = tree.bst_insert(root, 7)

    result = tree.bst_preorder(root)
    assert result[0] == 5
    print("✓ test_bst_preorder")

def test_bst_postorder():
    root = null
    root = tree.bst_insert(root, 5)
    root = tree.bst_insert(root, 3)
    root = tree.bst_insert(root, 7)

    result = tree.bst_postorder(root)
    assert result[len(result) - 1] == 5
    print("✓ test_bst_postorder")

def test_avl_insert():
    root = null
    root = tree.avl_insert(root, 10)
    root = tree.avl_insert(root, 20)
    root = tree.avl_insert(root, 30)

    assert tree.avl_search(root, 10)
    assert tree.avl_search(root, 20)
    assert tree.avl_search(root, 30)
    print("✓ test_avl_insert")

def test_avl_balance():
    root = null
    root = tree.avl_insert(root, 1)
    root = tree.avl_insert(root, 2)
    root = tree.avl_insert(root, 3)
    root = tree.avl_insert(root, 4)
    root = tree.avl_insert(root, 5)

    height = tree.avl_height(root)
    assert height <= 4
    print("✓ test_avl_balance")

def test_avl_inorder():
    root = null
    root = tree.avl_insert(root, 3)
    root = tree.avl_insert(root, 1)
    root = tree.avl_insert(root, 5)
    root = tree.avl_insert(root, 2)
    root = tree.avl_insert(root, 4)

    result = tree.avl_inorder(root)
    assert result == [1, 2, 3, 4, 5]
    print("✓ test_avl_inorder")

def test_trie_insert_search():
    root = tree.trie_node()
    tree.trie_insert(root, "hello")
    tree.trie_insert(root, "world")
    tree.trie_insert(root, "help")

    assert tree.trie_search(root, "hello")
    assert tree.trie_search(root, "world")
    assert tree.trie_search(root, "help")
    assert not tree.trie_search(root, "hel")
    assert not tree.trie_search(root, "goodbye")
    print("✓ test_trie_insert_search")

def test_trie_starts_with():
    root = tree.trie_node()
    tree.trie_insert(root, "hello")
    tree.trie_insert(root, "help")
    tree.trie_insert(root, "world")

    assert tree.trie_starts_with(root, "hel")
    assert tree.trie_starts_with(root, "wor")
    assert not tree.trie_starts_with(root, "bye")
    print("✓ test_trie_starts_with")

def test_trie_autocomplete():
    root = tree.trie_node()
    tree.trie_insert(root, "hello")
    tree.trie_insert(root, "help")
    tree.trie_insert(root, "helper")
    tree.trie_insert(root, "world")

    suggestions = tree.trie_autocomplete(root, "hel")
    assert len(suggestions) == 3
    assert "hello" in suggestions
    assert "help" in suggestions
    assert "helper" in suggestions
    print("✓ test_trie_autocomplete")

def test_trie_count_words():
    root = tree.trie_node()
    tree.trie_insert(root, "cat")
    tree.trie_insert(root, "car")
    tree.trie_insert(root, "dog")

    count = tree.trie_count_words(root)
    assert count == 3
    print("✓ test_trie_count_words")

def run_all():
    test_bst_insert_search()
    test_bst_min_max()
    test_bst_height()
    test_bst_inorder()
    test_bst_preorder()
    test_bst_postorder()
    test_avl_insert()
    test_avl_balance()
    test_avl_inorder()
    test_trie_insert_search()
    test_trie_starts_with()
    test_trie_autocomplete()
    test_trie_count_words()
    print("\n✅ All tree tests passed!")

run_all()
