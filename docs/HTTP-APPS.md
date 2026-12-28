# HTTP applications

Import [std/platform/httpapp](../std/platform/httpapp.en) for request parsing, forms, routing, cookies, multipart bodies and the connected-stream server helpers. Each component is independently importable. The existing `std/http` bodyless request parser and the `examples/web` server retain their separate interfaces.

```enoch
Ђ "std/platform/httproute"
Ђ "std/platform/httpform"

►() §●==0||●==1{
 request←httpIncoming("GET /hello/Ada%20L?title=Dr HTTP/1.1\r\nHost: example.test\r\n\r\n")
 △¬request.ok{→ 1}
 routes←Ψ║(HTTPRoute)HTTPRoute("GET","/hello/{name}","hello")
 selected←httpRoute(routes,request.method,request.path)
 △ selected.status!=200{→ 1}
 ★httpValuesGet(httpQuery(request),"title","")
 ★httpRouteValue(selected,"name","")
}
```

This prints `Dr` and `Ada L`. [The loopback application](../tests/platform-httpapp.en) demonstrates dispatch, form processing and [JSON-RPC](JSONRPC.md) on independent connections.

## One request per stream

* `httpIncomingHead(raw)` parses a header block and reports the body length. `httpIncoming(raw)` requires exactly one complete wire request. The returned `HTTPIncoming` contains `.method`, `.target`, `.path`, `.query`, `.host`, `.fields`, `.head`, `.size` and `.body`. The path and query retain their original encoding. `httpIncomingField(r,name)` selects the first header case-insensitively.
* The [reader](../std/platform/httpincoming.en) accepts HTTP/1.1 origin-form requests for GET, HEAD, POST, PUT, PATCH, DELETE and OPTIONS. It requires one valid Host field. POST, PUT and PATCH require a Content-Length, including zero. DELETE can also carry a body. A repeated Content-Length or Content-Type, transfer coding, protocol switch, unsupported expectation or ambiguous request size fails parsing. Header bytes are limited to 32 KiB, fields to 128, request targets to 8,192 bytes and bodies to 1 MiB.
* `httpAppReply(status,fields,body,headOnly)` returns an `Outcome` containing response bytes. Supply alternating custom field names and values. The helper checks field syntax and manages Content-Length and Connection. Pass `headOnly=true` with the body a GET would have returned to calculate the corresponding HEAD length. Status 204 and 304 require an empty body. `httpStatusName` lists accepted statuses.
* Use `streamListen`, `streamAccept`, `httpReceive(ms)`, dispatch, `httpSendReply` and `streamClose` for each client, then `streamStop` for the listener. The [stream adapter](../std/platform/httpstream.en) shares a read deadline across header fragments and the remaining body. A process has one active stream. The reply closes the exchange. Pipelining, persistent HTTP, chunked request bodies, upgrades and server-side TLS are outside this profile. The adapter rejects bytes already buffered beyond the declared body. It never dispatches a second request from the same stream.

This is a restricted subset of [HTTP/1.1 framing](https://www.rfc-editor.org/rfc/rfc9112.html#section-6.3). Use the existing client API for its supported request and response transports.

## Route matching

`HTTPRoute(method,pattern,name)` declares a route. `httpRoute(routes,method,path)` returns a status, a handler label, ordered captures and allowed methods. A literal segment matches itself. `{id}` captures one nonempty segment. A terminal `{rest...}` captures one or more segments joined by slashes. Capture names are unique ASCII identifiers. `httpRouteValue(selection,name,fallback)` retrieves a capture.

The [matcher](../std/platform/httproute.en) splits on literal slashes and percent-decodes each component exactly once. A plus remains a plus. Encoded separators, backslashes, control characters, dot segments, repeated slashes, invalid UTF-8 and malformed escapes fail. A trailing slash is significant. More literal segments win, then longer patterns, then a non-wildcard tail. At equal path specificity an explicit HEAD route outranks the GET fallback. Equal winning scores are an ambiguous configuration. Status 200 identifies a handler, 400 an invalid method or path, 404 no matching path, 405 a method mismatch with `.allow`, and 500 malformed or ambiguous route definitions. Tables admit 128 entries and paths up to 64 segments.

## Forms and multipart

`httpParseValues(raw)` and `httpEncodeValues(pairs)` translate between URL-encoded bytes and ordered `URLPair` values. `httpQuery(r)` reads the query alone. `httpForm(r)` processes a nonempty `application/x-www-form-urlencoded` body ahead of the query. The [form reader](../std/platform/httpform.en) preserves duplicate keys and empty values, skips empty fields and treats a bare key as present with an empty value. Use `httpValuesGet` for the first value and `httpValuesAll` for every value. A plus decodes to a space. Invalid UTF-8, NUL, unescaped semicolons and malformed percent escapes fail the entire parse. The reader assumes UTF-8 even when a media parameter names another charset.

The field list is limited to 256 entries and each URL-encoded input or output to 64 KiB. An encoded component admits 8,192 bytes. A decoded key admits 256 bytes. [Multipart support](../std/platform/httpmultipart.en) uses a bounded [multipart/form-data](https://www.rfc-editor.org/rfc/rfc7578.html) profile.

* Build a vector of `httpTextPart(name,value)` and `httpFilePart(name,filename,media,bytes)` entries. `httpMultipartEncode(boundary,parts)` returns a `.contentType` and binary `.body`. It rejects delimiter collisions and checks its own output by parsing and comparing the parts.
* `httpMultipartForm(request)` parses a complete body-bearing request. `httpMultipartRead(contentType,body)` takes the bytes directly. `httpMultipartValues(form)` keeps only text fields. A file part carries `.file=true`, the original bytes and filename metadata. No files are created. File names cannot contain directory separators, colons or dot-only traversal names.
* The boundary is 1–70 letters, digits, underscores or hyphens. Each body has 1–128 parts and at most 1 MiB. Each part uses CRLF, a Content-Disposition with a name and optional filename, and at most one Content-Type. Text fields use UTF-8 and at most 8,192 bytes. Files are arbitrary bytes. Nested multipart bodies, transfer encodings, extended filename parameters, preambles and epilogues are unsupported.

## Cookies

The [cookie reader](../std/platform/httpcookie.en) and [immutable jar](../std/platform/httpjar.en) implement a constrained [HTTP cookie model](https://www.rfc-editor.org/rfc/rfc6265.html). `httpJarNew()` creates an empty jar. `httpJarSet(jar,url,setCookie,now)` accepts a host-only Set-Cookie value. `httpJarStore(jar,url,setCookie,now,domains)` permits an explicit list of trusted lowercase DNS scopes. `httpJarResponse` processes a decoded response's Set-Cookie fields. A failed update returns an error and leaves the original jar available. Store the returned jar only on success. Times are integer Unix seconds supplied by the caller.

The jar accepts Path, Domain, Secure, HttpOnly, SameSite, Max-Age and full GMT Expires dates. Unsupported or repeated attributes fail. Max-Age takes precedence over Expires. Nonpositive lifetimes delete the matching name, domain and path. Replacements retain their original order. A Secure cookie requires a secure origin. SameSite defaults to Lax and None requires Secure. The reader enforces [Secure and Host name prefixes](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie) for `__Secure-` and `__Host-`.

`httpCookieHeader(jar,url,now,crossSite,safeTopLevel,script)` emits a Cookie field value. It filters by expiry, host, path, secure transport and the caller's context, sorting longer paths first. Set `script` for a script-visible result to exclude HttpOnly entries. Set `safeTopLevel` only for a safe top-level navigation. `httpRequestCookies(r)` parses incoming Cookie fields without dropping repeated names.

There is no built-in public suffix database. Domain widening requires an explicit trusted scope and is refused for numeric hosts. Supply only DNS domains controlled by the application. The caller establishes the authenticity of the origin, the scheme and site context. Keep jars private to the relevant session and construct them through the checked update APIs. The library does not authenticate cookies or persist them. Limits are 128 stored entries, 4,096 bytes per Set-Cookie field, 8,192 bytes per outgoing Cookie value and 256 incoming pairs.

## Verification and executable checks

The contracts establish request and response bounds, selected exact framing relationships, route and form result structure, cookie expiry and scope conditions, and termination. A subset of protocol semantics is exercised through closed tests and the real loopback fixture. This does not establish complete conformance to HTTP or browser specifications.

```sh
bin/enochc verify std/platform/httpapp.en
sh tests/platform-rpc.sh ./bin/enochc build
```

The driver builds both peers with `--keep-all`, starts independent Enoch executables on loopback and checks malformed requests, cookies, forms, binary parts, HEAD, an 80,000-byte request body, RPC notifications, ordered correlation and failure recovery.
