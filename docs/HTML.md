# HTML events and rendering

[std/platform/htmlevents](../std/platform/htmlevents.en) provides an incremental UTF-8 event reader, ordinary Enoch records for tags and attributes, source replay and canonical rendering. The smaller [std/platform/html](../std/platform/html.en) retains `escapeHTML` and `unescapeHTML` for [Go-style escaping](https://pkg.go.dev/html).

```enoch
Ђ "std/platform/htmlevents"

►() §●==0||●==1{
 first←htmlFeed(htmlBegin(■,□),"<p title='one &am",□)
 △¬first.ok{→ 1}
 last←htmlFeed(first.state,"p; two'>雪</p>",■)
 △¬last.ok{→ 1}
 list←htmlAppendEvents(first.events,last.events)
 △¬list.ok{→ 1}
 rendered←htmlRender(list.events)
 △¬rendered.ok{→ 1}
 ★rendered.data
}
```

The output is `<p title="one &amp; two">雪</p>`. The reader carries the incomplete opening tag across feeds, decodes its attribute and emits a normal start event. Rendering uses double quotes and escapes the ampersand once.

## Reading

The model follows the event-oriented API of [Python HTMLParser](https://docs.python.org/3/library/html.parser.html). `htmlParse(text)` handles a complete document with character conversion enabled and scripting disabled. `htmlParseWith(text,convert,scripting)` exposes both options. `htmlBegin` initializes incremental state. Each `htmlFeed(state,chunk,final)` returns a batch with `.ok`, `.error`, `.state` and `.events`. Supply the returned state on the next call. Pass `final=true` once, or use `htmlFinish(state)` to flush the remaining bytes. A failed call returns no partial events. A closed or failed state cannot be reused.

Use `ტ eventε htmlEvents(batch)` to traverse a successful batch. `HtmlEvent` fields include `.kind`, `.name`, `.text`, `.attrs`, `.raw`, `.mode`, `.at`, `.stop`, `.line` and `.column`. Offsets form a half-open byte span within the entire stream. Lines begin at one and count LF bytes. Columns begin at zero and count source bytes, including multibyte UTF-8. Text may be split at references or chunk boundaries. `htmlEquivalent(a,b)` compares adjacent runs of decoded text and their surrounding markup.

| Kind | Contents |
|---|---|
| `start`, `empty`, `end` | Lowercase tag names. `empty` records an explicit self-closing delimiter. Void elements do not acquire synthetic end tags. |
| `data` | Character data, with a mode identifying the current raw or escapable text element |
| `entity`, `charref` | Exposed when conversion is disabled. The name keeps the reference spelling without delimiters. Text holds the decoded value or literal unknown name. |
| `comment`, `decl`, `pi`, `cdata` | Content inside comment, declaration, processing-instruction or CDATA delimiters |

Attributes preserve input order and duplicate names. Each `HtmlAttr` stores its lowercase name, decoded value, the presence of an equals sign and the original quote byte, or zero for unquoted and boolean attributes. `htmlHasAttr` tests presence, and `htmlAttrValue` retrieves the first matching value or a caller-supplied fallback. A boolean attribute and an explicitly empty value remain distinguishable.

Character references use the existing named-entity table and numeric decoder. In attributes, the [HTML named-reference rule](https://html.spec.whatwg.org/multipage/parsing.html#named-character-reference-state) preserves a semicolon-free name before an ASCII letter, digit or equals sign. Script, style, xmp, iframe, noembed and noframes bodies are raw text. Scripting mode applies this treatment to noscript as well. Plaintext consumes the rest of the stream. In title and textarea, character references remain active while ordinary markup is character data.

## Writing and extracting text

* `htmlSource(events)` joins the original, contiguous source spans. Editing event fields has no effect on the stored raw bytes.
* `htmlContent(events,includeRaw)` concatenates decoded character data, optionally including raw-text elements. It does not apply CSS visibility or insert whitespace between tags.
* `htmlStart`, `htmlEnd`, `htmlData`, `htmlAttr` and `htmlFlag` build new events. `htmlRender` produces canonical markup. Use `htmlRenderWith(events,scripting)` with the same scripting option used to parse the source. The renderer escapes ordinary data and attribute values, normalizes names and rechecks the resulting semantic event sequence. This catches a raw closing delimiter split across separate synthetic text events.

The renderer intentionally preserves markup supplied as events, including script elements. **HTML sanitization remains the caller's responsibility.** Do not treat user-provided event streams, active tags, attributes, URLs, CSS or script source as trusted content. For a restricted template language see [HTML templates](TEMPLATES.md).

## Scope and checks

The reader tokenizes markup. It does not build a browser DOM, repair element nesting, implement foreign-content tree construction, process external entities or run script. Unbalanced ordinary tags can produce events. Malformed token syntax, unterminated declarations, invalid UTF-8, NUL and incomplete final tags fail. Syntactic behavior on broken markup can differ from browser recovery.

Input chunks admit up to 1 MiB. The stream tracks up to 2,147,483,647 bytes. A pending token admits 65,536 complete bytes plus up to three bytes of a UTF-8 prefix. A batch or assembled event list admits 65,536 events. A tag admits 128 attributes. Names admit 256 bytes, a raw attribute value 8,192 bytes, and a numeric reference 64 digits. Source and rendered output are limited to 1 MiB per call, extracted text to 8 MiB.

```sh
bin/enochc run tests/platform-html.en
```

[The executable fixture](../tests/platform-html.en) checks every byte split of a mixed UTF-8 document under all four mode combinations, a byte-at-a-time feed, escaped names, malformed inputs, source recovery and rendering. Contracts cover bounded positions, progress, finalization and result shapes. Neither these proofs nor the fixtures establish full HTML parsing conformance.
