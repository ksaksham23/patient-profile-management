# Diagrams

Use the PNG files in the report. `build.py` draws the SVG files; export each one to PNG again after a change.

| File | Shows | Status |
| --- | --- | --- |
| `use-case` | What each role can do | Matches the application |
| `sequence-create-patient` | Sign in, then create a patient, with both failure paths | Matches the application |
| `entity-relationship` | Tables, keys and relationships, using PostgreSQL types | Matches `backend/app/models.py` |
| `cloud-architecture` | AWS deployment | **Planned.** Check it against the real deployment before using it as fact |
