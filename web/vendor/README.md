# Marked lexer

Upstream: https://github.com/markedjs/marked · version 16.4.2 · MIT.
Copied unchanged from the existing Hapa Dev Proto installation's
`node_modules/marked/lib/marked.umd.js`; license retained in MARKED-LICENSE.md.
No network dependency or installation is required at runtime.

Dreamer uses its GFM lexer, not its HTML renderer. `web/markdown.js` constructs
inert DOM from recognized tokens. Embedded HTML is literal text; URLs pass an
explicit scheme check. App document links use the existing registered reader.
Remote images are original-image links under the existing self-only image CSP.
The source map is not shipped; it is unnecessary for runtime execution.
