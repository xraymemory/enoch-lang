# Typed relational snapshots

`Ђ "std/platform/db"` provides an Enoch relational store with prepared statements, typed values, immutable snapshots, transactions and atomic file publication. The file format is ENDB v1. SQLite files, SQLite extensions, external database drivers and arbitrary SQL are outside this implementation. All query execution, validation, encoding and decoding are Enoch functions. File operations use Enoch's native filesystem primitives.

## First query

```enoch
Ђ "std/platform/db"

►() §●==0||●==1{
 setup←dbExec(dbNew(),"CREATE TABLE notes(id INT PRIMARY KEY, body TEXT NOT NULL)",║(DbValue))
 △¬setup.ok{★setup.error;→ 1}
 add←dbPrepare("INSERT INTO notes VALUES (?,?)")
 row←ΨΨ║(DbValue)dbInteger(1)dbText("tea & 雪")
 saved←dbRun(setup.database,add,row)
 △¬saved.ok{★saved.error;→ 1}
 query←dbPrepare("SELECT body FROM notes WHERE id=?")
 found←dbRun(saved.database,query,Ψ║(DbValue)dbInteger(1))
 △¬found.ok||λfound.rows!=1{→ 1}
 ★dbGet(found,0,"body").data
}
```

This prints `tea & 雪`. Each operation returns a `DbReply`. A successful write returns the next snapshot in `reply.database` and the number of matching or inserted rows in `reply.affected`. Keep that returned database for the next operation. Earlier snapshots remain usable. A failed statement returns the original database with zero affected rows and a diagnostic in `reply.error`. Queries preserve the version. A successful mutation increments the nonnegative version exactly once, even when it matches zero rows. Schema changes report zero affected rows.

## Types and direct operations

| Constructor | Stored type | Rules |
|---|---|---|
| `dbInteger(n)` | `integer` | Signed 64-bit integer |
| `dbBoolean(value)` | `boolean` | Distinct from an integer |
| `dbReal(x)` | `real` | Finite binary64, preserving signed zero and subnormals |
| `dbText(s)` | `text` | Valid UTF-8, up to 1 MiB |
| `dbBlob(s)` | `blob` | Arbitrary bytes, up to 1 MiB |
| `dbNull()` | `null` | Allowed in nullable columns only |

`dbGet(reply,rowIndex,name)` returns a `DbValue`. Inspect `kind` before reading `word` for integers and booleans, `value` for real numbers or `data` for text and blobs. A failed lookup has the empty kind. A stored SQL null has kind `"null"`.

`dbNew()` creates an empty version-zero database. `dbColumn(name,kind,nullable)` and `dbPrimary(name,kind)` construct schemas for `dbCreate(db,table,fields)`. A table can have at most one primary key. It must be non-null and unique. Primary-key tables keep rows in ascending key order. Other tables preserve insertion order.

| Operation | Purpose |
|---|---|
| `dbInsert(db,table,values)` | Insert one row in schema order. |
| `dbInsertNamed(db,table,names,values)` | Assign by name. Omitted columns receive null and must be nullable. |
| `dbInsertMany(db,table,names,rows)` | Validate and publish a nonempty batch as a single mutation. Each input is a `DbRow`. |
| `dbUpdate(db,table,names,values,conditions)` | Replace named fields in all matching rows. A key collision rejects the entire candidate. |
| `dbDelete(db,table,conditions)`, `dbDrop(db,table)` | Remove matching rows or a whole table. |
| `dbAll(db,table)`, `dbCount(db,table,conditions)` | Return a table or an integer field named `count`. |
| `dbQuery(db,table,names,conditions,order,descending,limit,offset)` | Filter, sort, paginate and project. Empty names mean all fields. An empty order preserves physical order. The direct API accepts `-1` for an unlimited page. |
| `dbJoin(db,left,leftKey,right,rightKey)` | Inner equijoin of two different tables. Returned field names use `table.field`. |

A condition is `dbWhere(field,operator,value)`, `dbIsNull(field)` or `dbNotNull(field)`. A list of conditions is a conjunction. An empty list selects every row. Operators are `=`, `!=`, `<>`, `<`, `<=`, `>` and `>=`. Both operands must have the same stored type unless one is null. Ordinary comparisons involving null never select a row. Text and blobs use unsigned byte ordering. Sorts are stable with nulls first ascending and last descending. Joins skip null keys.

## SQL subset

`dbPrepare(sql)` validates and tokenizes one statement. Check `plan.ok` and `plan.arity`. `dbRun(db,plan,args)` checks the plan against the current schema and binds typed parameters in source order. `dbExec(db,sql,args)` combines the two. `dbRunMany(db,insertPlan,rows)` accepts a nonempty list of parameter groups for a prepared INSERT. It constructs and validates one candidate snapshot and publishes no rows on failure.

```text
CREATE TABLE name (field type [PRIMARY KEY] [NOT NULL], ...)
DROP TABLE name
INSERT INTO name [(field, ...)] VALUES (?, ...)
UPDATE name SET field = ? [, ...] [WHERE conditions]
DELETE FROM name [WHERE conditions]
SELECT * | field [, ...] FROM name [WHERE conditions]
    [ORDER BY field [ASC | DESC]] [LIMIT n [OFFSET n]]
SELECT COUNT(*) FROM name [WHERE conditions]
SELECT * FROM left [INNER] JOIN right ON left.field = right.field
```

A condition is `field operator ?`, `field IS NULL` or `field IS NOT NULL`. Connect multiple conditions using `AND`. `LIMIT` and `OFFSET` accept a nonnegative decimal integer or an integer parameter, up to 2,147,483,647. Type aliases are `int`, `bool` and `float`. Columns default to nullable unless marked `PRIMARY KEY` or `NOT NULL`.

Identifiers contain 1–63 ASCII letters, digits or underscores, starting with a letter or underscore. They are case-insensitive and stored lowercase. A single final semicolon is optional. Data values must be bound as parameters. Quotes, comments, multiple statements, literal data expressions, OR, subqueries, aliases, named placeholders, defaults, additional unique indexes, foreign keys, group-by and arbitrary joins are unsupported. There is no implicit type coercion. Bound text containing SQL punctuation remains data.

## Transactions

`dbBegin(snapshot)` returns a `DbTransaction` with a base and a working snapshot. Check `tx.open`. Use `dbTxExec(tx,sql,args)`, `dbTxRun(tx,plan,args)` or `dbTxMany(tx,insertPlan,rows)`. Each returns a `DbAction` with `transaction` and `reply`. Continue with `action.transaction`. Reads see all previous successful operations in this transaction. A failed statement leaves the working snapshot intact.

`dbRollback(tx)` closes the returned transaction and restores its base. `dbCommit(tx,currentHead)` compares the complete canonical base snapshot with the current head, including its revision. A mismatched head causes a conflict even when two independent branches have the same version number. A successful commit returns the working snapshot and a closed transaction. Commit and rollback are explicit API calls. They are not textual SQL statements.

All transaction objects are ordinary immutable values. In-memory clients must provide the actual current head and publish the returned state themselves. Reusing a historical value does not acquire a lock or affect another caller.

## Persisting snapshots

```enoch
Ђ "std/platform/db"

►() §●==0||●==1{
 path←გ1
 created←dbCreateFile(path,dbNew())
 △¬created.ok{★created.error;→ 1}
 first←dbOpen(path)
 △¬first.ok{★first.error;→ 1}
 action←dbTxExec(dbBegin(first.database),"CREATE TABLE tasks(id INTEGER PRIMARY KEY)",║(DbValue))
 △¬action.reply.ok{★action.reply.error;→ 1}
 done←dbCommitFile(action.transaction,path)
 △¬done.status.ok{★done.status.error;→ 1}
 again←dbOpen(path)
 △¬again.ok{→ 1}
 ★again.database.version
}
```

Run this example with a fresh filename in a trusted directory. It prints `1`. `dbCreateFile` refuses an existing destination. `dbSave(path,snapshot)` creates a new file or replaces a valid ENDB snapshot without comparing revisions. Use `dbCommitFile(tx,path)` when a stale writer must be detected. On a pre-publication conflict the returned transaction remains open for rollback or application-level reconciliation.

Each publication returns a `DbPersist` directly or as `action.status`.

| `ok` | `published` | Meaning |
|---|---|---|
| true | true | The replacement became visible, and the file flush, byte readback and directory flush succeeded. |
| false | false | This operation did not publish a new snapshot. Inspect `error`. |
| false | true | The new file became visible, then directory sync or stage cleanup failed. Inspect the file before any retry. The returned transaction is closed. |

The publisher creates `path+".endb.pending"` exclusively with requested mode 0600, syncs its file descriptor, reads the bytes back and checks the destination while owning that stage. Updating an existing regular file uses a same-directory rename. New-file creation uses a no-overwrite hard link and removes the stage link. The containing directory is synced after publication. These operations require support from the filesystem and the native `fs.sync` primitive. Actual persistence after power loss depends on filesystem, device and platform barriers.

A reader opens an immutable complete snapshot. Writers using the same literal pathname cooperate through the exclusive stage. There is no lock queue, write-ahead log, row-level locking, automatic merge or distributed transaction manager. `dbSave` can replace a newer snapshot, so concurrent editors should use `dbCommitFile`. Path aliases and unrelated writers are outside the coordination model. Use a private trusted directory and stable, nonsymlink paths. Existing symlink targets and malformed files are refused. Busy stages are never silently deleted. A process crash before rename can leave a stale stage. Establish that no publisher is active and inspect the stage and current snapshot before manual recovery.

## ENDB v1 and bounds

`dbEncode(db)` returns the canonical binary image. `dbDecode(bytes)` and `dbOpen(path)` return a `DbLoad` containing either a validated database or an error with an empty database. The 16-byte header contains the eight-byte marker `ENDB\x01\r\n\x1a`, a little-endian 32-bit payload length and a little-endian IEEE CRC-32 over the payload. The checksum detects accidental corruption and provides no authentication.

The payload starts with a nonnegative signed 64-bit version and one-byte table count. Each table contains a length-prefixed name, one-byte column count, four-byte row count, schema entries and cells in row-major order. Names use one-byte lengths. A field adds its type code and flag byte, with `0` for required, `1` for nullable or `2` for primary. Cell tags are `0` null, `1` signed integer, `2` boolean, `3` finite binary64, `4` UTF-8 and `5` blob. Integer and real payloads are eight little-endian bytes. A boolean is one byte. Text and blob bytes have four-byte lengths.

Decoding checks lengths before slicing, validates types, dimensions, ordering and key constraints, and requires a byte-identical re-encoding. Trailing bytes and unknown versions fail. The store has a 16 MiB image ceiling with a conservative size check before mutation. Other limits are 32 tables, 32 columns per table, 4,096 rows per table, 131,072 total cells, 4,096 join result rows, 1,048,576 candidate join pairs, 64 filters, 98 parameters and 512 SQL tokens in at most 16 KiB. File paths are bounded to 4,000 bytes and the stage suffix is reserved.

This is an in-memory snapshot store with whole-file commits. Queries scan rows, ordering uses stable merge sort, and joins use a bounded nested loop. It has no on-disk indexes or paging engine.

## Tests

```sh
bin/enochc verify std/platform/db.en
sh tests/platform-db.sh ./bin/enochc
```

The [launcher](../tests/platform-db.sh) compiles the five Enoch test programs with `--keep-all`, starts them in a fresh private directory without a runtime PATH, and removes its fixtures on success. Its optional second argument chooses a writable parent directory. For cross-target runs use `sh tests/platform-db.sh --prebuilt DIRECTORY RUNNER` with the five test executables named after their source stems. A failed run retains its private directory for inspection.

The closure verified 239 functions, 2,628 obligations, 150 consistency checks and 16 closed tests. The native tests cover [typed CRUD and reopen](../tests/platform-db.en), rollback and stale commits, [two writers racing on the same base](../tests/platform-db-race.en), a [4,096-row batch](../tests/platform-db-bulk.en), [4,196 finite binary64 fields, every one-byte mutation and truncation of a fixture and 17 malformed snapshots with recomputed checksums](../tests/platform-db-format.en).

The [recovery worker](../tests/platform-db-recovery.en) pauses after the same stage, sync and readback sequence as the library. The launcher kills it at that boundary and, separately, immediately after rename. A new process checks that the first case retains the old file and a detectable pending stage. The second exposes the complete new file. Only the isolated fixture removes its known orphan after the worker has exited. These tests interrupt processes while the operating system remains running.

The contracts cover properties such as bounds, legal cell shapes, projection widths, exact changes to revisions, preservation of untouched cells and transaction status transitions. The tests separately exercise filesystem behavior. Filesystem crash consistency and equivalence to another SQL implementation are outside the proof claims.
