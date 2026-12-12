# Run A11y Agent on another project (`--repo`)

The agent stays in this repo; `--repo` points it at another project's folder. Nothing is written
into that project: reports go to this repo's `reports/`, the test copy to `.a11y-tmp/`.

```powershell
.venv\Scripts\python -m a11y_agent.orchestrator --repo C:\path\to\project
```

Read `reports\pr-body.md`; apply the fixes in the project with `git apply <this repo>\reports\a11y-fix.patch`.

## Supported projects (each tested end to end on a copy of the demo registration page)

| Stack | `a11y.config.json` | Result on the test page |
|---|---|---|
| Vite + React | nothing extra (default build + `vite preview`) | demo app: 13/13 |
| Next.js | `"build": "npm run build", "serve": "next start -p {port}"` | 4/6 fixed (alt text needs AI; no page title: human) |
| Angular | `"build": "npm run build", "static_dir": "dist/<app>/browser"` | 4/5 fixed (alt text needs AI) |
| Plain HTML | `"build": null, "static_dir": "."` | 4/5 fixed (alt text needs AI) |

Other React builds (Create React App, webpack…) work the same way: a `build` command and a
`static_dir` (or a `serve` command with `{port}`). In every case all 3 personas went from blocked to succeeding.

## What the project needs

1. **Committed to git**: fixes are tested in a git worktree made from `HEAD`. Dependencies installed (`npm ci`).
2. **Its build works on its own**: no backend or login needed to show the pages.
3. **`a11y.config.json` at its root**: copy ours, set `app_dir`, `src_dir` (the folder with the source files),
   `base_url`, `build` / `serve` / `static_dir` (table above) and the `pages` (each with `id`, `path`, and a
   `task`: `goal`, `success_text`, `steps`; without `steps` the page is walked only when an API key is set).
4. Optional: `.a11y/repo_memory.json` with the brand palette, so contrast fixes can pick a brand colour.
5. Optional, Vite + React only: the line-tagging plugin (below) gives exact file:line for every element.
   Without it the agent finds the element by searching the source for its text, id, class or attributes:
   that works on all four stacks, but an element it cannot find uniquely is left to a human.

## Limits

- **Which files are fixed**: `.jsx` / `.tsx`, `.html` (plain pages, Angular templates), `.css` / `.scss`.
  Angular inline templates (`template:` inside a `.ts` file) are not fixed. Vue and Svelte are not supported.
- **Keyboard trap**: the Escape fix exists only for JSX; in HTML/Angular templates it is left to a human.
- **License**: fixes need a Team license for that repo; the free plan reports only.
- **Without an API key**: alt texts and icon names are left to a human (only rule fixes run).

## Line-tagging plugin (Vite + React, optional)

The agent passes the plugin's location in `A11Y_DATA_SRC_PLUGIN`:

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
