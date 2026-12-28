# Structured logging

Import [std/platform/logging](../std/platform/logging.en) for immutable logger contexts, structured JSON and text, and a bounded in-memory log. Import [std/platform/logsink](../std/platform/logsink.en) for explicit file and standard-error delivery.

```enoch
Ђ "std/platform/logging"

►() §●==0||●==1{
 ▬←logger("worker",logInfo(),"json")
 bound←loggerWith(▬,Ψ║(LogAttr)logInteger("worker",17))
 request←loggerGroup(loggerHide(bound,"token"),"request")
 fields←ΨΨ║(LogAttr)logString("method","GET")logSecret("token")
 line←loggerLine(request,logInfo(),"received",fields)
 △¬line.ok{→ 1}
 ★line.data
}
```

The resulting `attrs` object contains the worker ID at the outer level and a nested `request` object. Its token value is `"[REDACTED]"`.

## Levels, context and fields

`logger(name,threshold,style)` accepts `"json"` or `"text"`. Levels use the [existing Enoch severity helpers](../std/py/log.en), including `logDebug()`, `logInfo()`, `logWarning()`, `logError()` and `logCritical()`. Their numerical values are 10, 20, 30, 40 and 50, following [Python logging](https://docs.python.org/3/library/logging.html#logging-levels). `loggerEnabled` checks whether a level is at least the configured threshold.

* `loggerWith(logger,fields)` derives a context with persistent fields. `loggerGroup(logger,name)` enters a nested scope for future fields. Earlier fields retain their original scope. Reuse a parent logger for a sibling group. These operations support the structured binding pattern of [Go slog](https://pkg.go.dev/log/slog).
* Use `logString`, `logInteger`, `logBoolean`, `logFloat`, `logDuration`, `logNull` and `logSecret`. A duration is expressed in nanoseconds and formatted with units in text mode. Floating values must be finite. Duplicate keys in one scope and group names conflicting with an existing field fail.
* `loggerHide(logger,key)` masks matching attribute keys at every depth, with ASCII case-insensitive comparison. It replaces matching bindings in the returned context and masks future matches. `logSecret(key)` constructs a marker without accepting the original value. The original logger, caller-owned values, free-form messages, source metadata and other keys are outside the redaction policy. Keep sensitive data out of these channels.

## Rendering and delivery

`loggerLine(logger,level,message,fields)` supplies ordinary message metadata. For a timestamp and source location, call `loggerRender(logger,record,fields)` with a `LogRecord(level,name,message,path,line,function,time)`. The caller owns the timestamp, path, function and line. An empty record name uses the configured logger name.

The [renderer](../std/platform/logrender.en) returns an `Outcome`. A successful empty string means that the event was below the threshold. An emitted record contains no literal CR or LF. JSON mode preserves scalar types under `attrs` and validates the serialized object. Text mode emits quoted strings and dotted group keys. Metadata and messages use string escaping in both forms.

`logRing(count,bytes)` creates an empty log. `logRingPush(ring,line)` returns the updated version and evicts complete oldest records to fit both bounds. `.dropped` counts evictions. `.size` includes one LF per stored entry. `logRingBytes(ring)` returns the chronological output with those terminators. A suppressed event leaves the ring unchanged. A single record too large to fit is an error.

`logToStderr(line)` and `logToFile(path,line)` add one LF to actual records. Suppressed events perform no I/O. A sink rejects failed outcomes and embedded CR or LF. The file sink uses the platform's append operation. It does not rotate files, coordinate multiple writers or perform a storage barrier. The caller selects the path and handles delivery failures.

## Bounds and checks

A logger supports eight nested groups, 128 fields and 64 hidden key names. Keys use 1–64 ASCII letters, digits, hyphens or underscores. Names are at most 256 UTF-8 bytes. Messages and string fields admit 8,192 bytes each. A rendered record may contain up to 65,536 bytes. A ring supports 1–4,096 entries and a byte budget up to 4 MiB.

```sh
bin/enochc run tests/platform-logging.en
```

[The fixture](../tests/platform-logging.en) exercises nested fields, JSON types, redaction before and after binding, source metadata, suppression, malformed values, line boundaries and 128 ring insertions. A single optional argument names a new temporary file for the append test. It must be absent. The fixture creates it exclusively, checks its exact bytes and removes it. It also exercises stderr in this mode.

Contracts cover result shape, threshold decisions, selected redaction behavior, line boundaries, ring bounds and eviction accounting. These properties do not certify that application messages contain no sensitive information or that external storage is reliable.
