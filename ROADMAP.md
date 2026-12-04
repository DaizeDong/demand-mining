# Roadmap

Committed public work. Each item closes in the release that ships it.

- **R1** Collect competitor changelog differences so a demand's `competitor_status` comes from an observed source instead of the model. Done when: a real EOD run records a `competitor_status` that cites a collected changelog entry.
- **R2** Add a command that replays or rejects observations held in `data/quarantine/`. Done when: a real held record is replayed into the pool or rejected by the command, and its quarantine record is closed.
- **R3** Link each ranked demand to the product code that would implement it. Done when: a real digest names a code location for at least one ranked demand.
- **R4** Measure redaction recall and implicit-demand and Kano quality on authorized evaluation material. Done when: a dated report under `docs/evidence/` states the measured rates and the material's size.
