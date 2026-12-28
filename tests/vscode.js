"use strict";
// Drive the extension with a stand-in for the editor and the real enoch-lsp.
// Usage: node tests/vscode.js DIRECTORY-WITH-THE-TOOLS
const assert = require("assert"), fs = require("fs"), os = require("os"), path = require("path"), Module = require("module");
const tools = path.resolve(process.argv[2] || "bin");
const dir = fs.mkdtempSync(path.join(os.tmpdir(), "enoch-vscode-"));
class Range { constructor(a, b, c, d) { this.start = { line: a, character: b }; this.end = { line: c, character: d }; } }
class Item { constructor(...a) { this.args = a; } }
class Edit { constructor() { this.edits = []; } replace(uri, range, text) { this.edits.push({ uri: String(uri), range, text }); } }
const providers = {}, events = {}, commands = {}, marks = new Map(), tasks = [], warnings = [];
const dispose = { dispose() {} };
const hook = (name) => (f) => { events[name] = f; return dispose; };
const provide = (name) => (_, p) => { providers[name] = p; return dispose; };
const vscode = {
  Range, Diagnostic: class { constructor(r, m, s) { this.range = r; this.message = m; this.severity = s; } },
  DiagnosticSeverity: { Error: 0, Warning: 1, Information: 2, Hint: 3 },
  CompletionItem: class { constructor(l, k) { this.label = l; this.kind = k; } }, CompletionItemKind: { Operator: 23, Function: 2 },
  Hover: Item, MarkdownString: Item, Location: Item, DocumentSymbol: Item, WorkspaceEdit: Edit,
  CodeAction: class { constructor(t, k) { this.title = t; this.kind = k; } }, CodeActionKind: { QuickFix: "quickfix" },
  Task: class { constructor(...a) { this.args = a; } }, TaskScope: { Workspace: 2 }, TaskPanelKind: { Shared: 1 },
  ProcessExecution: class { constructor(file, args) { this.file = file; this.args = args; } },
  Uri: { parse: (s) => ({ scheme: s.split(":")[0], toString: () => s, fsPath: decodeURIComponent(s.replace("file://", "")) }) },
  workspace: {
    getConfiguration: () => ({ get: () => tools }), textDocuments: [], workspaceFolders: undefined,
    onDidOpenTextDocument: hook("open"), onDidChangeTextDocument: hook("change"), onDidSaveTextDocument: hook("save"), onDidCloseTextDocument: hook("close")
  },
  window: { createOutputChannel: () => ({ append() {}, appendLine() {}, dispose() {} }), showWarningMessage: (m) => { warnings.push(m); return Promise.resolve(); }, showErrorMessage: (m) => { warnings.push(m); }, activeTextEditor: undefined },
  env: { openExternal() {} },
  languages: {
    createDiagnosticCollection: () => ({ set: (u, d) => marks.set(String(u), d), clear: () => marks.clear(), dispose() {} }),
    registerCompletionItemProvider: provide("completion"), registerHoverProvider: provide("hover"), registerDefinitionProvider: provide("definition"),
    registerDocumentSymbolProvider: provide("symbols"), registerCodeActionsProvider: provide("actions")
  },
  commands: { registerCommand: (n, f) => { commands[n] = f; return dispose; } },
  tasks: { executeTask: async (t) => { tasks.push(t); } }
};
const load = Module._load;
Module._load = function (name, ...rest) { return name === "vscode" ? vscode : load.call(this, name, ...rest); };
const extension = require("../editors/vscode/extension.js");
const until = async (what, test) => {
  for (let k = 0; k < 400; k++) { const got = test(); if (got) return got; await new Promise((r) => setTimeout(r, 50)); }
  throw new Error(`timed out: ${what}`);
};
const document = (name, text) => {
  const file = path.join(dir, name); fs.writeFileSync(file, text);
  const doc = { languageId: "enoch", version: 1, isDirty: false, fileName: file, uri: vscode.Uri.parse("file://" + file), text, getText() { return this.text; }, save: async () => true };
  return doc;
};
const change = (doc, text) => { doc.text = text; doc.version++; events.change({ document: doc, contentChanges: [{}] }); };

(async () => {
  const { server } = extension.activate({ subscriptions: [] });
  const doc = document("λ one.en", "○ twice(x) § ●==x+x{x+x}\n►() § ●==0{\n ★twice(2)\n 0\n}\n");
  const key = String(doc.uri);
  events.open(doc);
  await until("clean diagnostics", () => marks.has(key) && marks.get(key).length === 0);
  const symbols = await providers.symbols.provideDocumentSymbols(doc);
  assert(symbols.some((s) => s.args[0] === "twice"), "outline");
  assert(symbols.every((s) => s.args[2] >= 0 && s.args[2] <= 25), "symbol kinds");
  const hover = await providers.hover.provideHover(doc, { line: 2, character: 3 });
  assert(hover && hover.args[0].args[0].includes("twice"), "hover");
  const target = await providers.definition.provideDefinition(doc, { line: 2, character: 3 });
  assert(target && String(target.args[0]) === key && target.args[1].start.line === 0, "definition");

  // A glyph's name completes to the glyph, and is marked with a fix.
  change(doc, "○ f(x) post ●==x{x}\n");
  const items = await providers.completion.provideCompletionItems(doc, { line: 0, character: 11 });
  const post = items.find((i) => i.insertText === "§");
  assert(post && post.range.start.character === 7 && post.range.end.character === 11, "completion");
  await until("a marked word", () => (marks.get(key) || []).some((m) => m.message.includes("§")));
  const range = new Range(0, 7, 0, 11);
  const actions = await providers.actions.provideCodeActions(doc, range, { diagnostics: marks.get(key) });
  assert(actions.length && actions.every((a) => a.edit.edits.length) && actions.some((a) => a.edit.edits.some((e) => e.text === "§")), "fix");

  // A false contract is reported with the input that breaks it.
  const wrong = document("two.en", "○ f(x) § ●>x{x}\n");
  events.open(wrong);
  const found = await until("a failed proof", () => { const m = marks.get(String(wrong.uri)); return m && m.length ? m : undefined; });
  assert(found[0].severity === 0 && found[0].range.start.line === 0, "failed proof");

  // A file name is an argument, never shell text.
  vscode.window.activeTextEditor = { document: doc };
  await commands["enoch.run"]();
  const run = tasks[0].args[4];
  assert(path.basename(run.file) === "enoch" && run.args.length === 2 && run.args[1] === doc.fileName, "run");

  // A stopped server comes back, and Restart works.
  const first = server.child; first.kill();
  await until("a new server", () => server.child && server.child !== first);
  const second = server.child; await commands["enoch.restart"]();
  assert(server.child && server.child !== second, "restart");
  events.open(wrong);
  await until("diagnostics after a restart", () => (marks.get(String(wrong.uri)) || []).length);
  const last = server.child; await extension.deactivate();
  assert(last.exitCode === 0, "clean exit");
  assert(warnings.length === 0, String(warnings));
  console.log("ok Visual Studio Code extension: diagnostics, completion, fixes, hover, definition, outline, run and restart");
})().then(() => { fs.rmSync(dir, { recursive: true, force: true }); process.exit(0); }, (error) => { console.error(error); fs.rmSync(dir, { recursive: true, force: true }); process.exit(1); });
