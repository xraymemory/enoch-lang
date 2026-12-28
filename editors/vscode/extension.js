"use strict";
// The editor side of enoch-lsp. The server does the work. This file starts it,
// passes messages and turns its replies into what Visual Studio Code expects.
const vscode = require("vscode");
const { spawn } = require("child_process");
const fs = require("fs");
const path = require("path");

function findTool(name) {
  const chosen = vscode.workspace.getConfiguration("enoch").get("toolsDirectory");
  if (chosen) return path.join(chosen, name);
  // Apps started from the macOS Dock do not get the shell's PATH.
  const places = (process.env.PATH || "").split(path.delimiter).concat("/opt/homebrew/bin", "/usr/local/bin", "/home/linuxbrew/.linuxbrew/bin");
  for (const place of places) {
    if (!path.isAbsolute(place)) continue;
    const file = path.join(place, name);
    try { fs.accessSync(file, fs.constants.X_OK); return file; } catch (_) { /* keep looking */ }
  }
  return undefined;
}

class Server {
  constructor(log) {
    this.log = log;
    this.marks = vscode.languages.createDiagnosticCollection("enoch");
    this.waiting = new Map();
    this.id = 0;
    this.child = undefined;
    this.stopping = false;
    this.crashes = 0;
  }

  start() {
    const file = findTool("enoch-lsp");
    if (!file) {
      vscode.window.showWarningMessage("Enoch is not installed, or its tools are not on the PATH. Set enoch.toolsDirectory if they are somewhere else.", "Install Guide").then((pick) => {
        if (pick) vscode.env.openExternal(vscode.Uri.parse("https://github.com/xraymemory/enoch-lang#install"));
      });
      return;
    }
    this.stopping = false;
    const folder = vscode.workspace.workspaceFolders && vscode.workspace.workspaceFolders[0];
    const child = spawn(file, [], { cwd: folder && folder.uri.scheme === "file" ? folder.uri.fsPath : path.dirname(file), stdio: ["pipe", "pipe", "pipe"] });
    this.child = child;
    let held = Buffer.alloc(0);
    child.stdout.on("data", (data) => {
      held = Buffer.concat([held, data]);
      for (;;) {
        const end = held.indexOf("\r\n\r\n");
        if (end < 0) return;
        const match = /content-length: *(\d+)/i.exec(held.subarray(0, end).toString("latin1"));
        const size = match ? Number(match[1]) : 0;
        if (held.length < end + 4 + size) return;
        const text = held.subarray(end + 4, end + 4 + size).toString("utf8");
        held = held.subarray(end + 4 + size);
        try { this.receive(JSON.parse(text)); } catch (error) { this.log.appendLine(String(error)); }
      }
    });
    child.stderr.on("data", (data) => this.log.append(data.toString("utf8")));
    child.stdin.on("error", () => {});
    child.on("error", (error) => { this.log.appendLine(String(error)); this.ended(child); });
    child.on("exit", (code) => { this.log.appendLine(`enoch-lsp exited with ${code}`); this.ended(child); });
    this.request("initialize", { processId: process.pid, rootUri: folder ? folder.uri.toString() : null, capabilities: {} });
    this.notify("initialized", {});
    for (const doc of vscode.workspace.textDocuments) this.open(doc);
  }

  ended(child) {
    if (this.child !== child) return;
    this.child = undefined;
    for (const done of this.waiting.values()) done(null);
    this.waiting.clear();
    this.marks.clear();
    if (this.stopping) return;
    this.crashes += 1;
    if (this.crashes <= 3) setTimeout(() => { if (!this.child && !this.stopping) this.start(); }, 500 * this.crashes);
    else vscode.window.showErrorMessage("The Enoch language server keeps stopping. See the Enoch output for details.");
  }

  stop() {
    this.stopping = true;
    const child = this.child;
    if (!child) return Promise.resolve();
    return new Promise((resolve) => {
      const timer = setTimeout(() => { child.kill(); resolve(); }, 1500);
      child.once("exit", () => { clearTimeout(timer); resolve(); });
      this.request("shutdown", {}).then(() => this.notify("exit", {}));
    });
  }

  send(message) {
    if (!this.child) return false;
    const body = Buffer.from(JSON.stringify(message), "utf8");
    this.child.stdin.write(`Content-Length: ${body.length}\r\n\r\n`);
    this.child.stdin.write(body);
    return true;
  }
  notify(method, params) { this.send({ jsonrpc: "2.0", method, params }); }
  request(method, params) {
    const id = ++this.id;
    return new Promise((resolve) => {
      this.waiting.set(id, resolve);
      if (!this.send({ jsonrpc: "2.0", id, method, params })) { this.waiting.delete(id); resolve(null); }
    });
  }
  receive(message) {
    if (message.id !== undefined && this.waiting.has(message.id)) {
      const done = this.waiting.get(message.id);
      this.waiting.delete(message.id);
      this.crashes = 0;
      done(message.error ? null : message.result);
    } else if (message.method === "textDocument/publishDiagnostics") {
      const levels = [vscode.DiagnosticSeverity.Error, vscode.DiagnosticSeverity.Error, vscode.DiagnosticSeverity.Warning, vscode.DiagnosticSeverity.Information, vscode.DiagnosticSeverity.Hint];
      this.marks.set(vscode.Uri.parse(message.params.uri), message.params.diagnostics.map((item) => {
        const mark = new vscode.Diagnostic(range(item.range), item.message, levels[item.severity] || 0);
        mark.source = "enoch";
        return mark;
      }));
    }
  }

  open(doc) {
    if (served(doc)) this.notify("textDocument/didOpen", { textDocument: { uri: doc.uri.toString(), languageId: "enoch", version: doc.version, text: doc.getText() } });
  }
}

const served = (doc) => doc.languageId === "enoch" && doc.uri.scheme === "file";
const range = (r) => new vscode.Range(r.start.line, r.start.character, r.end.line, r.end.character);
const place = (doc, position) => ({ textDocument: { uri: doc.uri.toString() }, position: { line: position.line, character: position.character } });

let server;

function activate(context) {
  const log = vscode.window.createOutputChannel("Enoch");
  server = new Server(log);
  const files = { language: "enoch", scheme: "file" };
  const on = (item) => context.subscriptions.push(item);
  on(log);
  on(server.marks);
  on(vscode.workspace.onDidOpenTextDocument((doc) => server.open(doc)));
  on(vscode.workspace.onDidChangeTextDocument((event) => {
    if (served(event.document) && event.contentChanges.length) server.notify("textDocument/didChange", { textDocument: { uri: event.document.uri.toString(), version: event.document.version }, contentChanges: [{ text: event.document.getText() }] });
  }));
  on(vscode.workspace.onDidSaveTextDocument((doc) => { if (served(doc)) server.notify("textDocument/didSave", { textDocument: { uri: doc.uri.toString() } }); }));
  on(vscode.workspace.onDidCloseTextDocument((doc) => { if (served(doc)) server.notify("textDocument/didClose", { textDocument: { uri: doc.uri.toString() } }); }));

  on(vscode.languages.registerCompletionItemProvider(files, {
    async provideCompletionItems(doc, position) {
      const items = await server.request("textDocument/completion", place(doc, position));
      return (items || []).map((item) => {
        const out = new vscode.CompletionItem(item.label, item.textEdit ? vscode.CompletionItemKind.Operator : vscode.CompletionItemKind.Function);
        out.detail = item.detail;
        out.filterText = item.filterText;
        out.sortText = item.sortText;
        if (item.textEdit) { out.insertText = item.textEdit.newText; out.range = range(item.textEdit.range); }
        return out;
      });
    }
  }));
  on(vscode.languages.registerHoverProvider(files, {
    async provideHover(doc, position) {
      const found = await server.request("textDocument/hover", place(doc, position));
      return found ? new vscode.Hover(new vscode.MarkdownString(found.contents.value), range(found.range)) : undefined;
    }
  }));
  on(vscode.languages.registerDefinitionProvider(files, {
    async provideDefinition(doc, position) {
      const found = await server.request("textDocument/definition", place(doc, position));
      return found ? new vscode.Location(vscode.Uri.parse(found.uri), range(found.range)) : undefined;
    }
  }));
  on(vscode.languages.registerDocumentSymbolProvider(files, {
    async provideDocumentSymbols(doc) {
      const items = await server.request("textDocument/documentSymbol", { textDocument: { uri: doc.uri.toString() } });
      // The protocol counts kinds from 1 and the editor from 0.
      return (items || []).map((item) => new vscode.DocumentSymbol(item.name, item.detail, item.kind - 1, range(item.range), range(item.selectionRange)));
    }
  }));
  on(vscode.languages.registerCodeActionsProvider(files, {
    async provideCodeActions(doc, chosen, extra) {
      const items = await server.request("textDocument/codeAction", { textDocument: { uri: doc.uri.toString() }, range: { start: chosen.start, end: chosen.end }, context: { diagnostics: [] } });
      return (items || []).map((item) => {
        const action = new vscode.CodeAction(item.title, vscode.CodeActionKind.QuickFix);
        action.isPreferred = item.isPreferred;
        action.edit = new vscode.WorkspaceEdit();
        for (const [uri, edits] of Object.entries(item.edit.changes)) for (const edit of edits) action.edit.replace(vscode.Uri.parse(uri), range(edit.range), edit.newText);
        action.diagnostics = extra.diagnostics.filter((mark) => mark.source === "enoch" && mark.message.startsWith(item.title.toLowerCase() + " "));
        return action;
      });
    }
  }, { providedCodeActionKinds: [vscode.CodeActionKind.QuickFix] }));

  on(vscode.commands.registerCommand("enoch.run", async () => {
    const editor = vscode.window.activeTextEditor;
    if (!editor || !served(editor.document)) return;
    const tool = findTool("enoch");
    if (!tool) { vscode.window.showErrorMessage("Cannot find enoch. Set enoch.toolsDirectory."); return; }
    if (!(await editor.document.save()) && editor.document.isDirty) return;
    // Explicit arguments. A file name is never part of a shell command.
    const task = new vscode.Task({ type: "enoch" }, vscode.TaskScope.Workspace, path.basename(editor.document.fileName), "enoch", new vscode.ProcessExecution(tool, ["run", editor.document.fileName]));
    task.presentationOptions = { clear: true, panel: vscode.TaskPanelKind.Shared };
    await vscode.tasks.executeTask(task);
  }));
  on(vscode.commands.registerCommand("enoch.restart", async () => { await server.stop(); server.crashes = 0; server.start(); }));
  server.start();
  return { server };
}

function deactivate() { return server ? server.stop() : undefined; }
module.exports = { activate, deactivate };
