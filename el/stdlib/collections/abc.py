"""
EL collections.abc Standard Library Submodule

Thin FFI wrapper re-exporting Python's real collections.abc abstract
base classes, for isinstance()/issubclass() checks against sequences,
mappings, iterables, etc.
"""

from collections import abc as _abc_module

Container = _abc_module.Container
Hashable = _abc_module.Hashable
Iterable = _abc_module.Iterable
Iterator = _abc_module.Iterator
Generator = _abc_module.Generator
Reversible = _abc_module.Reversible
Sized = _abc_module.Sized
Callable = _abc_module.Callable
Collection = _abc_module.Collection
Sequence = _abc_module.Sequence
MutableSequence = _abc_module.MutableSequence
ByteString = _abc_module.ByteString
Set = _abc_module.Set
MutableSet = _abc_module.MutableSet
Mapping = _abc_module.Mapping
MutableMapping = _abc_module.MutableMapping
MappingView = _abc_module.MappingView
KeysView = _abc_module.KeysView
ItemsView = _abc_module.ItemsView
ValuesView = _abc_module.ValuesView
Awaitable = _abc_module.Awaitable
Coroutine = _abc_module.Coroutine
AsyncIterable = _abc_module.AsyncIterable
AsyncIterator = _abc_module.AsyncIterator
AsyncGenerator = _abc_module.AsyncGenerator


__all__ = [
    'Container', 'Hashable', 'Iterable', 'Iterator', 'Generator',
    'Reversible', 'Sized', 'Callable', 'Collection', 'Sequence',
    'MutableSequence', 'ByteString', 'Set', 'MutableSet', 'Mapping',
    'MutableMapping', 'MappingView', 'KeysView', 'ItemsView', 'ValuesView',
    'Awaitable', 'Coroutine', 'AsyncIterable', 'AsyncIterator',
    'AsyncGenerator',
]
