/**
 * OpenCode plugin that exposes the shared project design skills.
 */
import { existsSync, readdirSync, readFileSync } from "node:fs"
import { homedir } from "node:os"
import path from "node:path"
import { fileURLToPath } from "node:url"
import { Plugin, Skill } from "@opencode/plugin"

/** Identifier used by OpenCode for this plugin. */
const PLUGIN_ID = "idea-engine"

/** Primary skill used to locate this plugin's shared skills. */
const SKILL_ID = "lets-build"

/** One skill loaded from a SKILL.md file. */
type LoadedSkill = {
  id: string
  name: string
  description?: string
  path: string
  content: string
}

/** Removes surrounding quotes from a frontmatter scalar value. */
function unquote(value: string) {
  return value.trim().replace(/^["']|["']$/g, "")
}

/** Parses the small subset of YAML used by skill frontmatter. */
function parseFrontmatter(source: string): Record<string, string> {
  const data: Record<string, string> = {}
  const lines = source.split(/\r?\n/)
  let index = 0

  while (index < lines.length) {
    const match = /^([A-Za-z0-9_-]+):\s*(.*)$/.exec(lines[index])

    if (!match) {
      index += 1

      continue
    }

    const key = match[1]
    const value = match[2]

    if (value === ">" || value === ">-" || value === "|" || value === "|-") {
      const folded = value.startsWith(">")
      const parts: string[] = []
      index += 1

      while (index < lines.length && (/^\s/.test(lines[index]) || lines[index].trim() === "")) {
        parts.push(lines[index].trim())
        index += 1
      }

      data[key] = parts.join(folded ? " " : "\n").trim()

      continue
    }

    data[key] = unquote(value)
    index += 1
  }

  return data
}

/** Splits a SKILL.md file into its frontmatter and Markdown body. */
function splitFrontmatter(source: string): { data: Record<string, string>; body: string } {
  if (!source.startsWith("---")) {
    return { data: {}, body: source }
  }

  const end = source.indexOf("\n---", 3)

  if (end === -1) {
    return { data: {}, body: source }
  }

  const frontmatter = source.slice(3, end).replace(/^\r?\n/, "")
  const body = source.slice(end + 4).replace(/^\r?\n/, "")

  return { data: parseFrontmatter(frontmatter), body: body.trim() }
}

/** Returns the directories that may hold this plugin's shared skills, in priority order. */
function skillRootCandidates(pluginDirectory: string, projectRoot: string, cwd: string) {
  const home = homedir()

  return [
    path.join(pluginDirectory, "skills"),
    path.resolve(pluginDirectory, "../../../agent-marketplace/plugins/idea-engine/skills"),
    path.join(projectRoot, "agent-marketplace/plugins/idea-engine/skills"),
    path.join(cwd, "agent-marketplace/plugins/idea-engine/skills"),
    path.join(projectRoot, ".opencode/skills"),
    path.join(projectRoot, ".claude/skills"),
    path.join(projectRoot, ".agents/skills"),
    path.join(home, ".config/opencode/skills"),
    path.join(home, ".claude/skills"),
    path.join(home, ".agents/skills"),
  ]
}

/** Returns the first candidate directory containing the lets-build skill. */
function findSkillRoot(pluginDirectory: string, projectRoot: string, cwd: string) {
  for (const candidate of skillRootCandidates(pluginDirectory, projectRoot, cwd)) {
    if (existsSync(path.join(candidate, SKILL_ID, "SKILL.md"))) {
      return candidate
    }
  }

  return undefined
}

/** Reads each skill in the selected directory, ignoring folders without a SKILL.md file. */
function readSkills(root: string): LoadedSkill[] {
  const skills: LoadedSkill[] = []

  for (const entry of readdirSync(root, { withFileTypes: true })) {
    if (!entry.isDirectory() || entry.name.startsWith(".")) {
      continue
    }

    const skillPath = path.join(root, entry.name, "SKILL.md")

    if (!existsSync(skillPath)) {
      continue
    }

    const source = readFileSync(skillPath, "utf8")
    const { data, body } = splitFrontmatter(source)
    const skill: LoadedSkill = {
      id: entry.name,
      name: data.name?.trim() || entry.name,
      description: data.description?.trim() || undefined,
      path: skillPath,
      content: body,
    }

    skills.push(skill)
  }

  return skills
}

/**
 * Registers the project's shared skills with OpenCode's native skill tool.
 */
export default Plugin.define({
  id: PLUGIN_ID,
  async setup(ctx) {
    const pluginDirectory = path.dirname(fileURLToPath(import.meta.url))
    const projectRoot = ctx.location.project.canonical || ctx.location.directory
    const root = findSkillRoot(pluginDirectory, projectRoot, ctx.location.directory)

    if (!root) {
      console.warn("Idea Engine skills were not found; the plugin is inactive.")

      return
    }

    const skills = readSkills(root)

    await ctx.skill.transform((editor) => {
      for (const skill of skills) {
        editor.add({
          id: Skill.ID.make(skill.id),
          name: Skill.Name.make(skill.name),
          description: skill.description,
          path: Skill.Info.fields.path.make(skill.path),
          content: skill.content,
        })
      }
    })
  },
})
