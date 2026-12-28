# Time zones, civil timestamps and calendars

The [microsecond library](../std/platform/timezone.en) works with Enoch's proleptic Gregorian `PyDate`, `PyTime` and `PyDateTime` records. It can read local zone files, decode a supplied byte string or evaluate an explicit time-zone rule. No operating-system time-zone conversion routine is required.

```enoch
Ђ "std/platform/timeformat"

►() §●==0||●==1{
 east←tzFromRules("East","EST5EDT,M3.2.0,M11.1.0")
 wall←datetimeFromISOFormat("2024-11-03T01:30:00").value
 ტ fold ε [0,1]{
  time←zoneFromLocal(east,wall,fold)
  label←timeFormat(time,"%F %T %Z %:z","en")
  △¬label.ok{→ 1}
  ★label.data
 }
 0
}
```

The same local reading occurs twice. The example prints both occurrences.

```text
2024-11-03 01:30:00 EDT -04:00
2024-11-03 01:30:00 EST -05:00
```

## Units and module choice

| Import | Operations |
|---|---|
| [std/py/calendar](../std/py/calendar.en), [std/py/datetime](../std/py/datetime.en) | Gregorian dates, ordinals, weekdays, ISO week-years, microsecond arithmetic, durations, naive dates and times |
| [std/platform/clockutc](../std/platform/clockutc.en) | Existing UTC and fixed-offset formatting, parsing and clocks. Timestamp APIs use **milliseconds**. |
| [std/platform/clock](../std/platform/clock.en) | Adds `formatZone` and `parseZone` for named locations, also in **milliseconds**. Repeated wall times require a matching numeric offset. |
| [std/platform/tzif](../std/platform/tzif.en) | TZif reader and `timeZoneAt(zone,seconds)`. Transition coordinates and offsets use **seconds**. |
| [std/platform/timezone](../std/platform/timezone.en) | Civil conversions and arithmetic on integer Unix **microseconds**, including negative timestamps |
| [std/platform/timeformat](../std/platform/timeformat.en) | Localized format and parse functions, offset checking, ISO weeks and a Go-style layout subset |
| [std/platform/calendartext](../std/platform/calendartext.en) | Localized month grids in text and HTML, year text, month arithmetic |
| [std/platform/localenumber](../std/platform/localenumber.en) | Explicit regional punctuation with the [finite decimal engine](DECIMAL.md) |

Years 1 through 9999 are supported. Epoch time follows Unix seconds with 86,400 seconds per day. Leap-second calendars are outside this model. Offset fields count seconds east of UTC. `tzFloorSecond(-1)` returns −1, the second containing the last microsecond before the epoch.

## Reading zone data

`tzFixed("NPT",20700)` builds a fixed offset. `loadTimeZone("America/New_York")` reads the corresponding file below `/usr/share/zoneinfo`. UTC, GMT and Z work without files. Zone keys are limited to 255 bytes, with ASCII letters, digits, slash, plus, minus and underscore. Absolute paths, dots and repeated or trailing slashes fail. The caller supplies the data directly with `tzifDecode(bytes)` or `tzifParse(key,bytes)`. Check `.ok` and `.error` on the resulting `ZoneInfo`. The library uses the installed or supplied data version. It does not download or update a zone database.

The reader supports [TZif versions 1–4](https://www.rfc-editor.org/rfc/rfc9636.html) on the Unix timescale. It reuses [the compact transition decoder](../std/platform/clockzone.en) and checks section bounds, signed timestamps, transition order, type indices, UTC offsets, daylight markers, abbreviation terminators, standard/UT indicators, reserved bytes and the versioned footer. Versions 2 and later use the 64-bit block. A nonempty footer must agree with the final supported transition. Files carrying leap-correction records are rejected. Limits are 4 MiB per file, 200,000 transitions, 256 types, a 1 MiB designation table, 64 bytes per abbreviation and 1,024 bytes per future rule.

Lookup uses a binary search of the explicit transition times. The first type covers times before the first transition. A nonempty footer supplies the rule from the last transition onward, or throughout a file without transitions. A fixed table without transitions uses its first type. With transitions and no footer, times past the final entry are reported unavailable. A `-00` designation also indicates unavailable local time. The compact `zoneTable` and `zoneAt` APIs retain their original explicit-table behavior.

`tzFromRules(key,specification)` accepts the [POSIX TZ spelling](https://man7.org/linux/man-pages/man3/tzset.3.html). Here the POSIX sign convention applies, so `EST5` means UTC−05:00. The [rule reader](../std/platform/tzifrules.en) handles ordinary names, numeric names in angle brackets, signed offsets with minutes or seconds, default and explicit daylight offsets, and explicit start/end rules. A daylight abbreviation without transition rules is rejected.

* `M3.2.0` means the second Sunday in March. Week five denotes the final such weekday of the month.
* `J60` means March 1 even in a leap year. Zero-based day numbers such as `59` count February 29.
* The default transition time is 02:00 on the wall clock before the change. Extended rules admit signed hours from −167 through 167 and the optional suffixes `w` for wall, `s` for standard, and `u`, `g` or `z` for UTC. The reader applies extended syntax to version 3 or 4 footers and direct rules.

The [season evaluator](../std/platform/tzifseason.en) compares transitions from the adjacent years. This handles southern-hemisphere seasons, fractional-hour changes, negative daylight offsets and rules crossing a year boundary. Future results reflect the rule stored in the file. They are not predictions about future legislation.

## Resolving local times

`zoneLocalTimes(zone,wall)` classifies a local reading by trying distinct zone offsets and checking each candidate against a reverse UTC lookup. Its `.status` is `unique`, `fold`, `gap` or `unknown`. The first two statuses provide `.first` and `.last` in epoch microseconds. A gap has no matching instant. Missing data, unsupported dates and more than two distinct matches fail closed.

`zoneFromLocal(zone,wall,choice)` accepts −1 to require one unambiguous instant, 0 to choose the earlier reading and 1 for the later one. A gap remains invalid in all three cases. `zonedAt(zone,instant)` performs the reverse conversion and records the [fold indicator](https://docs.python.org/3/library/zoneinfo.html). A `ZonedTime` contains `.ok`, `.instant`, `.wall`, `.offset`, `.name`, `.dst` and `.fold`. `timeZoneAt` is the narrower choice when only the abbreviation, daylight flag or offset is needed.

`zoneConvert(time,otherZone)` keeps the physical instant. `zoneAddElapsed(zone,time,delta)` moves by a specified number of microseconds. `zoneAddDays(zone,time,days,choice)` advances the input wall calendar and resolves the resulting reading in the given zone. Across a one-hour spring transition, adding one calendar day may move the instant by only 23 hours.

## Formatting and parsing

`timeFormat(zoned,layout,tag)` returns an `Outcome`. `timeParse(zone,text,layout,tag,choice)` returns a `ZonedTime`. If a numeric offset or abbreviation is given, it must agree with the chosen instant. Where one of these fields unambiguously distinguishes a repeated time, choice −1 accepts that match. `timeParseOffset(text,layout,tag)` uses a fixed numeric offset or UTC. It rejects an unfamiliar abbreviation given without an offset. `timeParseFields` exposes the local fields before zone resolution.

The [directive reader](../std/platform/timeparse.en) and [formatter](../std/platform/timeformatbase.en) support this subset of familiar [strftime and strptime conventions](https://docs.python.org/3/library/datetime.html#strftime-and-strptime-format-codes).

| Directives | Meaning |
|---|---|
| `%Y %y %m %d %e` | Four-digit year, two-digit year, month, day, space-padded day |
| `%H %I %M %S %p` | 24-hour field, 12-hour field, minute, second and localized AM/PM |
| `%f %L` | Six-digit microseconds or three-digit milliseconds. The microsecond parser accepts one to six digits. |
| `%a %A %b %B` | Short and long localized weekday and month labels |
| `%j %w %u %G %V` | Day of year, Sunday-zero weekday, Monday-one weekday, ISO year and ISO week |
| `%z %:z %Z` | Compact or colon-separated numeric offset with optional seconds, and zone abbreviation |
| `%F %T %R %x %X %c %%` | ISO date, full time, hours and minutes, regional date, full time, regional date plus time, literal percent |
| `%Q %q` | Z at zero offset, otherwise ±HH:MM or ±HHMM with minute precision |

Numeric fields require the indicated fixed widths except as noted. Missing calendar fields default to 1900-01-01 and missing time fields to midnight. Two-digit years 00–68 map to 2000–2068, and 69–99 to 1969–1999. A 12-hour input requires AM/PM. A supplied weekday must agree with the date. A complete ISO week date requires year, week and weekday. Duplicate and conflicting fields are rejected. Text labels are matched exactly. Use separators after variable-width fractions and zone abbreviations. The input and rendered text each admit 8,192 bytes, and expanded layouts at most 1,024 bytes.

`goTimeFormat(time,layout)`, `goTimeParse(layout,text)` and `goTimeParseInLocation(zone,layout,text,choice)` use a bounded [reference-time layout](https://pkg.go.dev/time#pkg-constants) translator with English names. It recognizes `January`, `Jan`, `Monday`, `Mon`, `2006`, `06`, `01`, `02`, `15`, `03`, `04`, `05`, `PM`, `MST`, `.000`, `.000000`, `Z07:00`, `-07:00`, `Z0700` and `-0700`. Other numeric tokens and layouts longer than 256 bytes fail. Nanosecond layouts are unsupported.

## Local profiles and calendar output

[Locale profiles](../std/platform/locale.en) are explicit, immutable Enoch data. Supported tags are `en-US`, `en-GB`, `de-DE`, `fr-FR`, `es-ES`, `ja-JP` and `zh-CN`. Bare language tags use their listed regional form, with `en` and `C` selecting US English. Tags are ASCII case-insensitive. The supplied labels and punctuation are a small curated set. They do not implement a system locale database, language negotiation, collation or non-Gregorian calendars.

`calendarMonthText(year,month,tag)`, `calendarMonthHTML` and `calendarYearText` use the local first weekday. `calendarRender(year,month,tag,first,html)` takes −1 for that default or 0–6 starting on Monday. `calendarShiftMonths(date,count,clamp)` either clamps an invalid destination day to the end of the month or reports failure. `calendarLastDay` and `calendarQuarter` provide simple calendar queries.

`localeAmount(raw,places,rounding,tag)` uses decimal arithmetic with regional grouping and decimal punctuation. `localeDecimal(text,tag)` checks digit groups and reads a signed fixed-point amount without a floating conversion. The French grouping character is an ASCII space. Currency symbols, implicit negatives and exponent input are excluded from this localized reader.

## Checks

```sh
bin/enochc run tests/platform-clock.en
bin/enochc run tests/platform-timezones.en
bin/enochc run tests/platform-timelocale.en
```

The [zone fixture](../tests/platform-timezones.en) constructs original TZif bytes for all four versions, exercises invalid records, checks 240 future seasons, and tests six local files when installed. The [locale fixture](../tests/platform-timelocale.en) checks seven regional profiles, local and ISO week round trips, rejected calendar dates and a complete 400-year Gregorian cycle. An optional [catalog audit](../tests/platform-timezone-catalog.en) reads every name in the local `zone.tab` and requires a usable July 2024 type.

Contracts cover parsing bounds, civil validity, selected rule equations, ordered candidate outputs and the exact relation between a successful zoned reading, its UTC instant and offset. They do not establish that a supplied zone database is accurate, or prove full agreement with another implementation's historical or future rule engine.
