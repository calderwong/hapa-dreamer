# Hapa Dreamer prototype

Dreamer is a Hapa prototype. This is the source entry point for agents with repository access. The canonical source is on [main](https://github.com/calderwong/hapa-dreamer/tree/main), with this handoff pinned to [cd65096](https://github.com/calderwong/hapa-dreamer/tree/cd6509620f1c2cf14a8e1f59c30f7a21df492d92).

- [Package entry](../../dreamer/__init__.py) defines the Python package.
- [Store implementation](../../dreamer/store.py) contains the persistence and event-history code.

The native runtime was not tested for this handoff. Native service and ingestion, queue and media inputs, model assets, and private runtime records are outside its scope.
