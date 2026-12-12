# Run A11y Agent on another project (`--repo`)

The agent stays in this repo; `--repo` points it at another project's folder. Nothing is written
into that project: reports go to this repo's `reports/`, the test copy to `.a11y-tmp/`.

## What the other project needs

1. **Vite + React (JSX/TSX)**, and `npm run build` works with no backend or login.
2. **Its dependencies installed** (`npm ci` in the app folder).
3. **Committed to git**: fixes are tested in a git worktree made from `HEAD`.
4. **`a11y.config.json` at its root**: copy ours, set `app_dir`, `src_dir`, `base_url`, and the
   `pages` (each with `id`, `path`, and a `task`: `goal`, `success_text`, `steps`; without `steps`
   the page is walked only when an API key is set).
5. **The line-tagging plugin in its `vite.config.ts`**: the agent passes the plugin's location in
   `A11Y_DATA_SRC_PLUGIN`:

```ts
import react from '@vitejs/plugin-react'
import { transformAsync } from '@babel/core'
import { defineConfig, type Plugin } from 'vite'

async function a11yDataSrc(): Promise<Plugin> {
  const { default: dataSrc } = await import(process.env.A11Y_DATA_SRC_PLUGIN!)
  return {
    name: 'a11y-data-src', enforce: 'pre',
    async transform(code, id) {
      if (!/\/src\/.*\.[jt]sx$/.test(id)) return null
      const out = await transformAsync(code, {
        filename: id, babelrc: false, configFile: false, sourceMaps: true,
        parserOpts: { plugins: ['jsx', 'typescript'] },
        plugins: [[dataSrc, { root: import.meta.dirname }]],
      })
      return out?.code ? { code: out.code, map: out.map as unknown as null } : null
    },
  }
}

export default defineConfig(async () => ({
  plugins: [...(process.env.A11Y_DATA_SRC === '1' ? [await a11yDataSrc()] : []), react()],
  preview: { port: 4173, strictPort: true },
}))
```

6. Optional: `.a11y/repo_memory.json` with the brand palette, so contrast fixes can pick a brand colour.

## Run

```powershell
.venv\Scripts\python -m a11y_agent.orchestrator --repo C:\path\to\project
```

Read `reports\pr-body.md`; apply the fixes in the project with `git apply <this repo>\reports\a11y-fix.patch`.
Without an API key, alt texts and icon names are left to a human (only rule fixes run).
