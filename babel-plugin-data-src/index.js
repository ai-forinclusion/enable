// Babel plugin: tag every intrinsic JSX element (<div>, <input>…) with data-src="<file>:<line>".
// Enabled only for CI / scan builds, so production bundles stay untouched.
import path from 'node:path';

export default function dataSrc({ types: t }, options = {}) {
  const root = options.root || process.cwd();
  return {
    name: 'data-src',
    visitor: {
      JSXOpeningElement(p, state) {
        const name = p.node.name;
        // Only host elements end up in the DOM; components (<Modal>) and <Foo.Bar> are skipped.
        if (name.type !== 'JSXIdentifier' || !/^[a-z]/.test(name.name)) return;
        if (p.node.attributes.some(a => a.type === 'JSXAttribute' && a.name.name === 'data-src')) return;
        const file = path.relative(root, state.filename || 'unknown').split(path.sep).join('/');
        const line = p.node.loc?.start.line;
        if (!line) return;
        p.node.attributes.push(t.jsxAttribute(t.jsxIdentifier('data-src'), t.stringLiteral(`${file}:${line}`)));
      },
    },
  };
}
