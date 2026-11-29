# Idea Engine plugin for OpenCode

This plugin exposes the shared `lets-build` and `create-plan` skills in
`agent-marketplace/plugins/idea-engine/skills` through OpenCode's native `skill` tool.

## Requirements

- OpenCode v2

## Use in this repository

OpenCode discovers plugins in `.opencode/plugins/` automatically. The plugin finds the shared marketplace skill
relative to the project root and registers it for use.

## Use in another project

Copy this directory to `<project>/.opencode/plugins/idea-engine/` and copy both skill directories to either
`<project>/agent-marketplace/plugins/idea-engine/skills/` or `<project>/.opencode/skills/`.
OpenCode already discovers `.opencode/skills/`; the plugin also checks the project and user skill directories.
