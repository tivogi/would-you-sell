import { readFileSync } from 'node:fs'
import { defineConfig, type Plugin } from 'vite'
import manifest from './package.json' with { type: 'json' }

/** The page only talks to its own files. There is nothing to send anywhere. */
export const POLICY = [
  "default-src 'none'",
  "script-src 'self'",
  "connect-src 'self'",
  // React writes the width of the figures as inline styles.
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' blob:",
  "font-src 'self'",
  "base-uri 'none'",
  "form-action 'none'",
].join('; ')
const HEADERS = {
  'Content-Security-Policy': `${POLICY}; frame-ancestors 'none'`,
  'Permissions-Policy': 'camera=(), microphone=(), geolocation=()',
  'Referrer-Policy': 'no-referrer',
  'X-Content-Type-Options': 'nosniff',
}

/** The tag covers hosts that ignore `_headers`, the file that Cloudflare Pages and Netlify read. */
const policy = (): Plugin => ({
  name: 'policy',
  apply: 'build',
  transformIndexHtml: () => [
    { tag: 'meta', attrs: { 'http-equiv': 'Content-Security-Policy', content: POLICY }, injectTo: 'head-prepend' },
  ],
  generateBundle() {
    const lines = Object.entries(HEADERS).map(([k, v]) => `  ${k}: ${v}`)
    this.emitFile({ type: 'asset', fileName: '_headers', source: `/*\n${lines.join('\n')}\n` })
  },
})

/** Link previews need a full address, known only when it is published: SITE=https://… npm run build */
const preview = (): Plugin => ({
  name: 'preview',
  transformIndexHtml: (html) => html.replaceAll('%SITE%', process.env.SITE ?? '.'),
})

/** The licence of each library and typeface travels with the page, as they ask. */
const licences = (): Plugin => ({
  name: 'licences',
  apply: 'build',
  generateBundle() {
    const files = Object.keys(manifest.dependencies).map((name) => new URL(`./node_modules/${name}/LICENSE`, import.meta.url))
    this.emitFile({ type: 'asset', fileName: 'licenses.txt', source: files.map((f) => readFileSync(f, 'utf8').trim()).join(`\n\n${'-'.repeat(80)}\n\n`) })
  },
})

export default defineConfig({
  base: './',
  build: { target: 'es2023', assetsInlineLimit: 0, modulePreload: { polyfill: false } },
  plugins: [policy(), preview(), licences()],
  preview: { headers: HEADERS },
})
