# CyberStrikeAI archive for PenArt

This standalone branch preserves CyberStrikeAI for defensive source study.

- [Source study and defense requirements](PENART-SOURCE-STUDY.md)
- [Independent prompt injection audit](PROMPT-INJECTION-AUDIT.md)
- [Source and quarantine manifest](PENART-SOURCE-MANIFEST.json)
- [Source snapshot](upstream/)
- [Original history bundle](UPSTREAM-HISTORY.bundle)

Source pin: `a6c4f5f074f6c809538c75337db54c6b986f1533` from [Sycun/CyberStrikeAI](https://github.com/Sycun/CyberStrikeAI).
Auto-discovered instruction metadata is retained as inert text under `quarantine/`.
The snapshot and history are preserved; the static audit does not guarantee safe execution.

PenArt's defensive implementation remains on `feature/penart-defense`. This branch is a
review archive and does not itself add a running monitor or scheduler.
