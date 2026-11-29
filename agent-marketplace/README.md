# Agent marketplace

## Install from a local clone

Run these from the mono repo root.

Claude Code:

```text
/plugin marketplace add ./
/plugin install coding-standards@personal-marketplace
/plugin install idea-engine@personal-marketplace
```

GitHub Copilot CLI:

```bash
/plugin marketplace add ./
/plugin install coding-standards@personal-marketplace
/plugin install idea-engine@personal-marketplace
```

OpenCode:

OpenCode v2 loads the plugins from `.opencode/plugins/` automatically; no install command is needed. See
`.opencode/plugins/coding-standards/README.md` and `.opencode/plugins/idea-engine/README.md` for copying them to
another project or to your global config.
