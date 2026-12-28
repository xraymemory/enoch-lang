# JSON-RPC

[std/platform/jsonrpc](../std/platform/jsonrpc.en) implements a bounded, strict profile of [JSON-RPC 2.0](https://www.jsonrpc.org/specification). It also provides an explicitly selected single-argument profile for [Go's JSON-RPC 1.0 codec](https://pkg.go.dev/net/rpc/jsonrpc). The core takes and produces byte strings. It has no network effects. [Line-framed TCP](../std/platform/rpcstream.en) and [HTTP](../std/platform/rpchttp.en) are separate imports.

```enoch
Ђ "std/platform/jsonrpc"

►() §●==0||●==1{
 call←rpcRequest("echo","[42]",rpcStringID("q"))
 request←rpcEncodeRequest(call)
 △¬request.ok{→ 1}
 input←rpcParse(request.data)
 answers←║(RPCResponse)
 ტ item ε rpcCalls(input) ¶λanswers<=64{
  △¬rpcNotification(item){
   △λanswers>=64{→ 1}
   value←rpcParam(item,"value",0)
   △ item.method!="echo"{answers←Ψanswers rpcStandardError(item,-32601)}
   ▽△¬value.ok{answers←Ψanswers rpcStandardError(item,-32602)}
   ▽{answers←Ψanswers rpcAnswer(item,value.raw)}
  }
 }
 wire←rpcRespond(input,answers)
 △¬wire.ok{→ 1}
 ★wire.data
}
```

This small dispatcher returns `{"jsonrpc":"2.0","id":"q","result":42}`. Dispatch is application code. The codec never uses the method name to execute a command, evaluate source or open a resource. Register an explicit set of permitted operations, reserve `rpc.` methods for protocol extensions, and validate each operation's parameter schema.

## Requests and replies

* `rpcIntID`, `rpcStringID`, `rpcNullID` and `rpcAbsentID` construct typed identifiers. The integer 1 and string `"1"` are distinct. The spellings 0 and −0 compare equal. Integer tokens retain up to 128 bytes including the optional minus sign. They do not pass through binary64. String IDs hold up to 256 decoded UTF-8 bytes.
* `rpcRequest(method,params,id)` and `rpcNotice(method,params)` accept a raw JSON object, an array, or an empty Enoch string denoting omitted parameters. Encode using `rpcEncodeRequest`. Parse one request using `rpcReadRequest`. `rpcParam(request,name,index)` looks up the named member of an object or the positional element of an array. Its `JSONValue` distinguishes an absent value from JSON null.
* A missing identifier denotes a notification. An explicit `"id":null` in version 2 requests a reply. Notifications can have application effects, but `rpcAnswer`, `rpcReject` and `rpcStandardError` refuse to create a response for one.
* `rpcAnswer(call,rawJSON)` constructs a typed success. `rpcReject(call,code,message,data)` constructs a typed error with optional raw JSON data. Pass `""` to omit data. `rpcStandardError(call,code)` supplies the protocol message. Read and write with `rpcReadResponse` and `rpcEncodeResponse`. A parsed response's `.ok` reports envelope validity. Inspect `.failed` to distinguish `.payload` from `.error.code`, `.error.message` and `.error.data`.

### Batches and errors

`rpcParse(raw)` returns an `RPCInput`. The `.batch` flag preserves a one-element batch. A malformed JSON document sets code −32700. Invalid single requests, empty batches and unsupported batch shapes set code −32600. For a nonempty mixed batch, invalid members keep a position with `.ok=false`. `rpcCalls(input)` yields only valid requests, including notifications. Iterate in order and append one typed response for each request satisfying `rpcNeedsReply`.

`rpcRespond(input,answers)` inserts protocol errors for invalid items, checks the order and IDs of supplied answers, and omits notifications. An all-notification input produces success with empty bytes. Do not send a JSON null, empty array or blank line for it. The application decides when to return −32601 for an unknown method, −32602 for invalid parameters or −32603 for an internal error.

For a client, `rpcEncodeBatch(calls)` preserves the input order. `rpcParseReplies(raw,legacy)` parses the peer's response. `rpcCorrelate(input,raw)` checks a response against valid outgoing calls, rejecting missing, extra, mismatched or duplicate IDs and incorrect single-versus-array shapes. It returns replies in original call order with notifications removed. Duplicate request IDs are rejected before dispatch. This is a strict correlation policy. Protocol errors for multiple invalid incoming entries can share a null ID and are intended for a diagnostic consumer.

### Compatibility and limits

`rpcLegacyCall(method,argument,id)` wraps one serialized argument in an array. Use `rpcReadRequestMode(raw,true)`, `rpcParseMode(raw,true)` and `rpcReadResponseMode(raw,true)` to explicitly select legacy framing. The wire omits the version field and includes both result and error. Successful calls have a null error. A string error has a null result and maps to local code −32000. Legacy notifications use an explicit null ID. There are no legacy batches and no implicit protocol downgrade.

The profile admits up to 8,192 bytes per complete input or output, 64 calls or responses per batch, 128 fields per payload object and 256 elements per payload array. Parameter, result and error-data values admit up to 32 container levels. Methods use 1–256 UTF-8 bytes without ASCII control characters. Error codes are signed 32-bit integers and messages use 1–1,024 UTF-8 bytes. Version 2 requires exactly the version string `"2.0"`. The decoder rejects additional envelope fields, duplicate decoded keys, invalid Unicode, unpaired surrogate escapes, fractional or exponent IDs, and responses with both result and error. A large batch of otherwise legal replies can exceed the shared output limit. Encoding then returns a failed `Outcome`.

## Transports

`rpcReadLine(pending,ms)` consumes LF or CRLF and returns `.text` plus any `.pending` bytes to carry into the next read. Its `.eof` flag is set only for clean EOF. A partial final line is a failure. `rpcWriteLine(raw,ms)` compacts validated JSON before writing one LF and skips an empty notification-only result. `rpcInvoke(ip,port,raw,legacy,ms)` and `rpcInvokeRequest(ip,port,call,ms)` open one numeric IPv4 stream, issue a call or batch, correlate expected replies and close. The process owns one such connected stream at a time.

For an HTTP server use `rpcHTTPInput(request)` with the same dispatch loop. `rpcHTTPReply(request,answers)` emits a complete HTTP response. The request must be a POST carrying `application/json` or `application/json-rpc`. A protocol response uses HTTP 200. An all-notification request uses 204. Invalid transport inputs can instead produce 400, 405, 413 or 415. The one-shot `rpcHTTPInvoke` client uses cleartext HTTP/1.1 to a numeric address. `rpcHTTPReplies` accepts a decoded HTTP response from another transport.

These adapters provide framing and correlation. Peer authentication, confidentiality, authorization, retries and application-level idempotence remain the caller's responsibility. A write success alone cannot establish that a notification ran. See [HTTP applications](HTTP-APPS.md) for framing and routing limits.

## Verification

The typed contracts cover input and output shape, size, selected ID and mode relationships, notification suppression, result bounds and termination. They do not prove interoperability with every peer or correctness of an application's dispatch policy. The [RPC fixture](../tests/platform-jsonrpc.en) checks reordered batches, wide IDs, invalid requests, duplicate keys, notification effects, fragmented and pipelined frames, truncated input and reconnection. The [HTTP fixture](../tests/platform-httpapp.en) checks real HTTP requests as well.

```sh
bin/enochc verify std/platform/jsonrpc.en
sh tests/platform-rpc.sh ./bin/enochc build
```

The driver starts Enoch executables on OS-assigned loopback ports. No external peer is contacted.
