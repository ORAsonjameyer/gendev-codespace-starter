# Getting started with APEX Gen Dev

Setup starts automatically when you create the Codespace. Wait for
**Ready for local use** in the creation log.

1. Open the **Ports** tab and use the private **APEX and ORDS** address on
   port `28181`. Add `/ords/r/gendev/apex-gendev-ecosystem/home` to open the
   demo app, or `/ords/f?p=4550:1` to open APEX Builder.
2. Use **GenDev VS Code** on port `28443` to work on the playground files.
   Sign-in details for both services are in the [Playground Quick Start](playground/workdir/projects/howto_work_with_playground.md),
   generated during setup.
3. In the demo app, try **Vector Search** and search for `data ownership`.

## If setup stops

Open **View Creation Log** from the Command Palette or look in
`playground/workdir/logs/`. To retry after the installer has exited, run
`python3 .devcontainer/install.py` from the Codespace terminal. A retry uses
the same GenDev revision and keeps your existing files.
