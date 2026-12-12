// Reads {code, filename} JSON on stdin; prints the "shape" of a JSX/TSX module:
// imports, the non-JSX program logic, and every JSX element in source order.
// Used by guardrails.py to compare a file before and after a fix.
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const require = createRequire(path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../../../package.json'));
const { parse } = require('@babel/parser');
const traverse = require('@babel/traverse').default ?? require('@babel/traverse');
const generate = require('@babel/generator').default ?? require('@babel/generator');
const t = require('@babel/types');

let input = '';
for await (const chunk of process.stdin) input += chunk;
const { code, filename } = JSON.parse(input);

const parseIt = () => parse(code, { sourceType: 'module', sourceFilename: filename, plugins: ['jsx', 'typescript'], errorRecovery: false });
let ast;
try { ast = parseIt(); } catch (e) { console.log(JSON.stringify({ error: `parse error: ${e.message}` })); process.exit(0); }

const src = n => code.slice(n.start, n.end);
const name = n => n.type === 'JSXIdentifier' ? n.name : n.type === 'JSXMemberExpression' ? `${name(n.object)}.${name(n.property)}` : src(n);
const isLiteral = e => t.isStringLiteral(e) || t.isNumericLiteral(e) || t.isBooleanLiteral(e) ||
  (t.isTemplateLiteral(e) && e.expressions.length === 0);

const imports = ast.program.body.filter(s => s.type === 'ImportDeclaration').map(src);
const elements = [];
traverse(ast, {
  JSXElement(p) {
    const o = p.node.openingElement;
    const attrs = {}, handlers = {};
    for (const a of o.attributes) {
      if (a.type === 'JSXSpreadAttribute') { attrs[`...${src(a.argument)}`] = { kind: 'spread', value: src(a.argument) }; continue; }
      const k = name(a.name);
      if (/^on[A-Z]/.test(k)) { handlers[k] = a.value ? src(a.value) : 'true'; continue; }
      if (!a.value) attrs[k] = { kind: 'bool', value: 'true' };
      else if (a.value.type === 'StringLiteral') attrs[k] = { kind: 'string', value: a.value.value };
      else if (a.value.type === 'JSXExpressionContainer') attrs[k] = { kind: isLiteral(a.value.expression) ? 'literal' : 'expr', value: src(a.value.expression) };
      else attrs[k] = { kind: 'expr', value: src(a.value) };
    }
    const text = p.node.children.map(c => c.type === 'JSXText' ? c.value
      : c.type === 'JSXExpressionContainer' ? `{${src(c.expression)}}` : '').join('').replace(/\s+/g, ' ').trim();
    elements.push({ name: name(o.name), line: o.loc.start.line, attrs, handlers, text });
  },
});

// Program logic without any JSX: every JSX element/fragment becomes `null`.
const logicAst = parseIt();
traverse(logicAst, {
  JSXElement(p) { p.replaceWith(t.nullLiteral()); },
  JSXFragment(p) { p.replaceWith(t.nullLiteral()); },
});
const logic = generate(logicAst, { comments: false, compact: true }).code;
console.log(JSON.stringify({ imports, logic, elements }));
