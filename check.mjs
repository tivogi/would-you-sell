// Everything that must pass before a change is done, the same on a computer and in CI.
//   node check.mjs                 all of it
//   node check.mjs pipeline        one part
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const PARTS = {
  pipeline: { folder: 'pipeline', run: ['uv sync --locked --inexact --group model', 'uv run ruff check .', 'uv run ruff format --check .', 'uv run pytest'] },
  web: { folder: 'web', run: ['npm run lint', 'npm test', 'npm run build', 'npm run e2e'] },
}

const asked = process.argv.slice(2)
const unknown = asked.filter((name) => !(name in PARTS))
if (unknown.length) {
  console.error(`There is no part called ${unknown.join(', ')}. Choose from: ${Object.keys(PARTS).join(', ')}`)
  process.exit(2)
}

const failed = []
for (const name of asked.length ? asked : Object.keys(PARTS)) {
  const cwd = fileURLToPath(new URL(PARTS[name].folder, import.meta.url))
  for (const command of PARTS[name].run) {
    console.log(`\n${name}: ${command}`)
    if (spawnSync(command, { cwd, shell: true, stdio: 'inherit' }).status !== 0) failed.push(`${name}: ${command}`)
  }
}

console.log(failed.length ? `\nFailed:\n  ${failed.join('\n  ')}` : '\nEverything passed.')
process.exit(failed.length ? 1 : 0)
