import react from '@vitejs/plugin-react'
import { transformAsync } from '@babel/core'
import { defineConfig, type Plugin } from 'vite'
import dataSrc from '../babel-plugin-data-src/index.js'

// A11Y_DATA_SRC=1 (CI / `make scan` only): run babel-plugin-data-src before React's own
// transform, so every DOM element carries data-src="src/…tsx:line" for A11y Agent's locator.
function a11yDataSrc(): Plugin {
  return {
    name: 'a11y-data-src',
    enforce: 'pre',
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

export default defineConfig({
  plugins: [...(process.env.A11Y_DATA_SRC === '1' ? [a11yDataSrc()] : []), react()],
  preview: { port: 4173, strictPort: true },
})
