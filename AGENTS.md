# AI Passport DeepSeek Maid

User-owned experimental ESP32-C3 voice terminal and Python LAN backend. Read the approved design and implementation plan under docs/superpowers/ before changing behavior. Read firmware/AGENTS.md for imported firmware instructions.

- Keep backend under backend/passport_assistant and hardware firmware under firmware/.
- Run backend and safety tests with `python -m pytest`; vendor build tests with `python -m unittest discover -s firmware/scripts/tests -v`.
- Compile only the AI Passport local variant with ESP-IDF 6.1.1. Inspect flash segments before device writes and preserve the identity range 0x356000..0x359fff.
- Data contract: the authoritative data directory is DATA_ROOT/ai-passport (existing device backup owner). Keep generated output, builds, test audio and runtime state there; use task-specific subdirectories. Credentials belong in CONFIG_ROOT/projects/ai-passport-assistant and never in source.
- Device flashing is part of the user-assigned task; keep verified backups and report actual hardware checks separately from simulation.
- No external task tools in version one. No provider usage until the user designates service configuration and costs.
