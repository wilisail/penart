# Cairn archive for PenArt

This standalone branch preserves Cairn for defensive source study.

- [Source study and defense requirements](PENART-SOURCE-STUDY.md)
- [Independent prompt injection audit](PROMPT-INJECTION-AUDIT.md)
- [Source and quarantine manifest](PENART-SOURCE-MANIFEST.json)
- [Source snapshot](upstream/)
- [Original history bundle](UPSTREAM-HISTORY.bundle)

Source pin: `8e7e0ea67552383851dfcabfba0c4e9c8d007878` from [oritera/Cairn](https://github.com/oritera/Cairn).
Auto-discovered instruction metadata is retained as inert text under `quarantine/`.
The snapshot and history are preserved; the static audit does not guarantee safe execution.

PenArt's defensive implementation remains on `feature/penart-defense`. This branch is a
review archive and does not itself add a running monitor or scheduler.
