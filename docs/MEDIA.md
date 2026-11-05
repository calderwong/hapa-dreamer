# Native media discovery and cultivation

November 5, 2026 · implemented selected-evidence integration. Native backup/index
execution and automatic recurring media cultivation remain open (DRM-32/33/34).
Raw Library owns originals, catalog, inference, reviews and delivery controls.
Dreamer reads its registered catalog without importing or initializing Raw Library.

## User journey

Media → search indexed text or browse Photos/Videos → open a native observation
→ save an exact citation page → mine/review candidates → author Lore and six-field
Cards → prepare the illustration queue → save the cycle context. Saved media
citations also appear in shared Search and can join captured turns in one cycle.
The native analysis display separates the original output, provenance, Photos
occurrences, review history and exact citation text. Current/native inspection and
expansion of a pinned edition are distinct actions.

The live Frame Witness cycle completed all five selected actions with a video
OCR observation and the captured user requirement. Agent self-review accepted a
creative concept; it did not attest the OCR, human intention, native Card custody
or artwork generation. The design and prepared queue retain the original prompt.
`media-cultivation-receipt.json` in the existing delivery outputs identifies exact
editions, selectors and event readback. No source pixels or full media were copied.

## Shared UI/API/CLI contract

- GET `/v1/dreamer/media/search`: `q`, `kind` (image/video), `after`, `watermark`,
  `since`, `limit` (1–50). CLI `media-search` uses the same filters (24-row default).
- GET `/v1/dreamer/media/observation?id=...`: exact observation, asset/revision,
  analysis/recipe/coverage, producer, uncertainty, interval/bounding box, original
  receipt mapping, distinct Photos occurrences and attributed review history.
  CLI `media-observation ID` returns the same content and canonical-text digest.
- POST `/v1/dreamer/media/pin`: exact `observation_id`, inspected `digest`, Unicode
  `offset` and `limit` (1–10,000); normal request-key and session controls apply.
  CLI `pin-media FILE --request-key KEY` supports a labeled write preview.
- Existing evidence expansion, mining, authoring, queue, discovery and context
  routes consume the saved citation. There is no second media record store.

Register the inspected owner additively using
`python3 -B scripts/configure_local.py --add-media-catalog`. It accepts only the
known prior configuration and binds the existing catalog device/inode; replacement
requires explicit owner-binding review. Opening Media never changes configuration.

## Ordering and delta semantics

The observation watermark is a native insertion high-water mark, **not capture
chronology, an asset count, or a full frozen search snapshot**. `since` selects
newly committed observations even when their source capture dates are old. It
does not claim that every new Photos item has been downloaded or analyzed.

Unfiltered browsing pages observations newest first. Photo/video browsing without
a delta selects the latest observation per registered asset; it may be metadata,
not a semantic description. With a media-type delta, at most 200 observation
candidates are examined per page. Literal search uses the existing trigram index
and at most 200 index candidates per page, then applies media/window filters.
An empty filtered page can have a continuation cursor. Continue it before claiming
no matching results. Shorter-than-three-character queries refuse. Search projection
changes can alter membership between pages; exact saved citations remain pinned.
No semantic/vector similarity or comprehensive corpus quality claim is made.

Exact observation identity is independent of encoded source bytes. Repeated-byte
assets retain separate IDs; existing-video occurrence mappings preserve several
Photos UUIDs pointing to one file. Source revision, analysis time and verbatim
Photos capture/discovery metadata remain distinct. Screenshots may repeat chat
content; they are not automatically independent supporting sources.

## Boundaries, storage and interruption

All native connections use SQLite read-only URI + query-only mode, a one-second
lock wait and two-second SQL budget. No owner constructor, migration, schedule,
model, new process, file resolver or media download runs. Catalog search works
without accessing the external drive; this does not prove pixel availability.

One observation payload is at most 48,000 characters; each analysis provenance
field at most 12,000; review history at most 32 entries; reconciled occurrences
at most 128. Combined canonical evidence is capped at 96 KiB. Only explicitly
selected 10,000-character pages plus compact locators are saved under Dreamer's
existing aggregate 128 MiB control-store ceiling and 8 MiB commit reserve, including
DB/WAL/SHM. No native corpus copy, local media mirror or schema migration.

Pinning checks the exact inspected digest inside the existing atomic mutation.
Two interrupted saves leave no partial citation; a committed request replays
without re-reading changed native data. Expansion refuses changed source content,
revision, provenance or review state; the dated saved citation remains available.
Native review rejection is displayed with attribution, not converted to acceptance.

At inspection both native lanes reported `needs_review`: stills 227 indexed /
3,522 pending; video reported `queue_absolute_cycle_deadline`. These are dated
owner reports, not live process checks or permission to resume. Pipeline repair,
new capture/index dispatch, revised-resource reconciliation, unavailable-original
handling, pixel previews, independent protection and full step-7 acceptance remain
separate open work. Restoration remains deferred.

## Verification

242 full-suite cases passed in 11.153 seconds. After refining the native query
shape/readable excerpts, nine focused media cases passed again. Cases cover late
capture/new observation windows, separate repeated-byte occurrences, revision and
review drift, Unicode selectors, native non-mutation in fixtures, catalog identity,
size bounds, two interrupted pins/replay, shared discovery and mining/context.

Live native photo browsing and video text search took approximately 0.08 / 0.03
seconds in sampled two-result reads after replacing an overbroad query that hit
the two-second budget. These are samples, not a corpus-wide performance guarantee.
Browser verified search, exact observation, pinning, Card source expansion, the
six-field Frame Witness and queue/cycle results. At 390px the Media page measured
390px scroll width; sampled console warnings/errors were empty. Screenshots are
`media-frame-witness.png` and `media-discovery-narrow.png` in delivery outputs.
