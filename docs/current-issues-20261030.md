# Current issue inventory (2026-10-30)

## Scope and sequence

Audit of the combined reconstruction/assembly checkout, current uncommitted
module-expansion prototype, and preserved automotive runs. This inventory is
the baseline before repairs. It is not a claim that all possible defects have
been found. Repair dependency order: compiler/native evidence, transaction and
restart provenance, planner context, diagnostics, then functional modules and
integration. Run consolidated verification after the repair batch; record new
failures here before the next batch. Do not relabel historical runs.

Status: OPEN = confirmed outstanding; IMPLEMENTED = awaits consolidated tests;
VERIFIED = tested with the stated scope; GAP = capability/acceptance missing;
BLOCKED = an external constraint prevents completion.

## Confirmed software defects and prototype risks

| ID | Priority | Status | Evidence / impact | Closure requirement |
| --- | --- | --- | --- | --- |
| C01 | P1 | VERIFIED IN FOCUSED SUITE | v7 selects a connected discrete covering then checks native contacts/colliders. Original 9x7x3 and added odd/single-row, cutout and thousand-part cases pass. | Final related regression passed; repeat full suite before publication. |
| C02 | P1 | IMPLEMENTED | Module context grew to 12,651 characters against the existing 12,000 limit. Shortened inline rules, keeping complete guide pointers. | Pass the unchanged budget test. |
| C03 | P1 | IMPLEMENTED | State/restart now binds original manifests and dependency identity; cross-directory recovery copies bound assets and records current evidence separately. | Consolidated restart, relocation, tampering and candidate restoration tests. |
| C04 | P1 | IMPLEMENTED | Manifest persistence now follows the protection guard; new files are removed if state save fails, and in-memory provenance rolls back. | Consolidated protected-rejection and failed-commit tests. |
| C05 | P1 | IMPLEMENTED | Added packer/native-check loop checkpoints. Individual NumPy/SciPy calls remain non-preemptive. | Cooperative cancellation tests and measured latency at scale. |
| C06 | P2 | IMPLEMENTED | Native failures return bounded counts/pairs; complete report/graph are persisted with a content identity. Embedded pointer normalization now precedes lazy restart loading. | Check feedback budget, restart, tampering and resource completeness. |
| C07 | P2 | IMPLEMENTED | Fresh resolver scopes consumed files; identity uses logical native/implementation names rather than installation paths. | Unrelated-query identity test and relocated-library verification. |
| C08 | P2 | IMPLEMENTED | Manifest retains original generated text and its raw UTF-8 digest; restart verifies that digest. | Digest/restart regression. |
| C09 | P1 | IMPLEMENTED | Added centered native footprint and Y/body-height checks; stacked port alignment remains subject to native validation. | Native dimension/frame regression. |
| C10 | P1 | IMPLEMENTED | Geometry and connector/collider readers hash their consumed bytes; expansion binds palette absence/presence and implementation, then compares before commit. | Dependency-mutation regression. |
| C11 | P2 | IMPLEMENTED | Compact discovery and expansion records survive history truncation; full discovery remains addressable. | Context/provenance regression. |
| C12 | P2 | IMPLEMENTED | Probe reports generator provenance separately and keeps missing planner description selection failed. | Generator-selection regression. |
| C13 | P2 | IMPLEMENTED | Narrowed exception assertions, fixed helper overrides, added real 2,000+ part native/IO test and rollback/restart/cancellation cases. Tests are unrun. | Consolidated suite including scale timing. |
| C14 | P2 | IMPLEMENTED | Missing/invalid contract now raises an explicit validation error. | Regression. |
| C15 | P2 | IMPLEMENTED | Recovery requires matching tool arguments (excluding revision); transport availability gets a separate scope. | Target-mismatch and transport regressions; no historical report regeneration. |
| C16 | P2 | OPEN | Tracked docs omit offline ordinary-motion failure; current prototype and PR evidence lag uncommitted changes. | Record measured outcomes/limitations; update publication evidence only after checks. |
| C17 | P1 | OPEN | Current uncommitted work has no consolidated pass or matching CI. Previous HEAD CI predates it. | Relevant Python suite, native checks, historical invariants and frontend build for the repaired batch. |
| C18 | P2 | IMPLEMENTED | Follow-up O03 confirmed delivery cache omitted host/binary content identity. Added both hashes to its inputs. | Cache reuse/invalidation regression. |
| C19 | P1 | IMPLEMENTED | Source review found `restore_safe_boundary` referenced undefined `original_bindings` after saving the selected boundary. Saved the original binding set before trials. | Existing native boundary restoration and removed-binding assertions. |
| C20 | P1 | IMPLEMENTED | Candidate asset transfer reused main checkpoint package paths; copying candidate-only files into a shared package could invalidate its bound inventory. Relocated candidate assets under independent namespaces. | Recover candidates with different packages; reopen both current and candidate states. |
| C21 | P1 | IMPLEMENTED | Preview/delivery could bind outputs after renderer/input changes during execution; delivery reuse did not verify the saved blend. Added input-stability and blend checks. | Mocked mutation/cache regressions plus real consolidated render verification. |
| C22 | P1 | IMPLEMENTED | Candidate freshness omitted snapshot-bound assets; independent measurement evidence could remain fresh after candidate package corruption. Candidate records now validate their asset inventories before counting them current. | Changed-package candidates cannot contribute to comparison or restore. |
| C23 | P1 | IMPLEMENTED | Preparing the preserved cabin revision reproduced a missing `packages/import` directory. The old IO extractor never created an empty output directory. New imports create it; legacy recovery permits reconstruction only for unbound `packages/import` with a present original IO containing no supported custom dependencies. | Bound missing packages, custom-bearing archives and unknown missing packages still reject; legacy empty imports recover without source writes. |
| C24 | P1 | IMPLEMENTED | Expansion copied only its root section, losing nested mechanisms and native-derived joints. All sections now receive stable namespaced definitions; installation rebuilds joint requests from actual native contacts. | Nested parts/joints, repeated instances, rollback, IO/restart and combined automotive-plan checks. |
| C25 | P1 | IMPLEMENTED | Common compact cabin envelope excluded its actual Y=-26 LDU native extent. Raised declared limit from -30 to -25. | Combined 42-part/9-joint native plan and IO/restart. |
| C26 | P2 | IMPLEMENTED | Nested-envelope fixture hit ambiguous interfaces before its intended final parent bound guard. Removed fixture mount and positioned its child directly. | Intended final parent-envelope rejection and rollback. |
| C27 | P2 | OPEN | `planning_evidence` retains every distinct query result inline without a global cap. Synthetic 20-port records measured 161,997 characters for 100 queries and 810,797 for 500. | Bound inline memory, report omissions and stable full-observation pointers; test active part recall and real prompt size. |

## Functional architecture and measured assembly failures

| ID | Priority | Status | Evidence / impact | Closure requirement |
| --- | --- | --- | --- | --- |
| A01 | P1 | GAP | Module-DAG execution and wheel/chassis/cabin/left-right door generators are implemented but untested. Live LLM module-plan evidence is missing. | Functional automotive generators and scheduler execution proven by bounded LLM module plans. |
| A02 | P1 | GAP | Added a common-scale 120 LDU-wheelbase/4-stud-door candidate, expected 42 parts and 9 joints. Native installation and motion are unverified. Historical 220 LDU door mismatch remains preserved. | Actual compatible chassis/door dimensions and verified native installation/motion; never resize native parts. |
| A03 | P1 | OPEN | Cabin offline postcheck v2: static pass, but tie bar collides with cross support at -60, -56.25, -52.5, -48.75 degrees. | New versioned cabin layout with full ordinary and linked motion passing protected limits; preserve failed run. |
| A04 | P1 | GAP | Cabin live recovery exhausted 3,600 seconds without motion, preview feedback, IO or explicit finish. | New live trial completes the full loop within its original declared budget. Offline postcheck does not count as recovery success. |
| A05 | P2 | GAP | Three genuinely distinct passing candidates and independent semantic review are not demonstrated for successful modules. | Measured candidate comparison and source-bound independent role review. |
| A06 | P1 | GAP | Steering-wheel mechanical transmission and complete chassis/cabin/doors/body integration remain unverified. | Native interface, ordinary/linked motion and combined object checks. |
| A07 | P2 | GAP | Whole-car appearance and R34/Chiron cover articulation review are outstanding; blue-looking tyres have no confirmed palette defect. | Actual rendered pixels and references reviewed; do not guess material fixes. |
| A08 | P1 | GAP | Axial diagnostics show component release paths; digital contacts do not prove retention/load. | Inspect whole modules and individual shaft/bush/hub cuts, then physical evidence for retention/load claims. |
| A09 | P2 | GAP | No Studio GUI open/edit/save/reopen or physical assembly verification. | Explicit independent evidence; preserve unverified labels until then. |
| A10 | P2 | GAP | Single local successes do not establish reliability or held-out generalization. | Declared repeated/held-out evaluation and failure accounting. |
| A11 | P2 | GAP | Hunyuan has weight-loading evidence but no same-input whole-car benchmark; SKY-001 has no verified usable public backend. | Comparable benchmark / documented accessible backend before capability claims. |
| A12 | P1 | GAP | Generic-object workflow still uses vehicle-specific contracts/scheduling. | Domain-neutral module plan plus explicit vehicle specialization, held-out nonvehicle trials. |
| A13 | P2 | IMPLEMENTED | Added source-bound asset inventories, archive/package/manifest transfer, pending recovery guards and candidate reconstruction. Legacy unbound assets are explicitly labeled. | Consolidated recovery suite and an actual packaged/expanded checkpoint continuation; no inherited acceptance or budget reset. |
| A14 | P3 | BLOCKED | Remote legacy repository is deleted and backup restored successfully; local cleanup was rejected by automatic approval (`blocked by policy`). | External resolution of the rejection; do not retry through another deletion path. |

## Follow-up inspection / optimization (not confirmed defects)

| ID | Status | Question / closure evidence |
| --- | --- | --- |
| O01 | CONFIRMED | Promoted to C27 after source review and synthetic query-history measurements. Full observation access must remain available. |
| O02 | OPEN | Add compact module-root/interface summaries for large graphs; last-100 leaf summaries can hide important roots. |
| O03 | OPEN | Promoted confirmed cache omission to C18; implementation awaits verification. |
| O04 | OPEN | Profile shape-evidence output construction before its 128-MB post-write limit. |
| O05 | OPEN | Measure thousand-part native validation, cancellation latency, output size and IO cost; compiler enumeration alone is insufficient. |

## Verification record

Baseline before this repair batch: last focused run was 100 passed / 3 failed
(C01 twice, C02 once). No new tests were run during the inventory phase.
Historical software passes and local module evidence retain their original
scope. `bca34ba` CI is not evidence for the uncommitted repair batch.

## First repair batch (2026-10-31, not tested)

C01, C02, C04-C15 and C18 have implementations and/or focused regression
cases awaiting the user's consolidated test phase. C03 is partial: ordinary
same-directory restart and candidate restore now bind manifest provenance;
cross-directory scheduler recovery explicitly rejects expanded checkpoints
until artifact copying and validation are implemented. C16 is partial: the
offline cabin failure and prototype limits are now in tracked docs, while PR
publication evidence remains pending. C17 stays open. No new test suite,
live planner trial, renderer or frontend build has been run in this phase.

The audit also identified that simply crossing panel layers leaves large
tile-sized islands; the repair adds staggered seams. This is a hypothesis
implemented for verification, not a native pass. Functional A01-A13 and
optimization O01/O02/O04/O05 remain outstanding. Do not start unified testing
or describe the project as repaired while the selected repair scope remains
open. No physical, whole-car or general-object acceptance is implied.

## Second repair batch (2026-10-31, not tested)

C03/A13 now have cross-directory implementations. `checkpoint_assets` binds
package contents, original IO archive and generated manifests; recovery also
binds candidate metadata/snapshots and checks source immutability. Historical
manifests are copied verbatim; fresh dependency evidence is separate and
mechanical acceptance starts unverified. Candidate restoration loads the
complete state rather than only its geometry/bindings. Missing historical
asset bindings are disclosed, not fabricated.

`apply_module_plan` adds a bounded dependency DAG, native connector anchors,
rigid module placements and common LDU envelopes. It supports actual generator
contracts, scene-subtree clones (including `$module_id` references) and allowed
corpus grafts. One successful call commits one revision; failure rolls back
plan/assembly/provenance. Agent and scheduler guidance now prefer module plans.
Functional automotive generators and new live module-plan trials remain gaps.
Contract details: `module-plan-contract-20261031.md`.

Regression cases are written, but no new test suite or live generation has
been run. Only source inspection, native connector data inspection and diff
format checks were performed. Unified verification remains deferred.

## Third repair batch (2026-10-31, not tested)

Added C19-C23 from source review and repair preparation, with implementations
and unrun regressions.
Candidate resources have independent namespaces, leaving current-state assets
unchanged. Candidate freshness now includes snapshot-bound assets. Native
failure diagnostics persist full graphs/reports with checked content identities;
restart accepts embedded JSON pointers and rejects changed diagnostic files.
Preview/delivery reject inputs changed during rendering, and delivery reuse
checks the saved blend in addition to images and input identities.

`native-module-expansion.v4` adds `wheel_axle_pin.v1`, a fixed pairing of
55982 rim, 89201 tyre and 3749 axle pin. It uses the local native mating
arrangement already present in the recorded chassis, with rim/tyre at the
origin and axle pin at Z=20 LDU. All three native geometry/connector/collider
dependencies are resolved and checked through the existing expansion path.
Only colors vary; there is no dimensional scaling or unsupported wheel-size
fallback. Static validation, IO and module-plan regressions are authored but
unrun. No rolling-joint, axial retention, load or whole-vehicle pass is implied.

`scripts/repair_cabin_support.py` prepares a separate revision bound to the
original revision-28 state hash. Its proposed edit replaces the 1x6 support
with a 1x3 support at X=120 instead of 110, keeping Y=-58/Z=10. The proposed
native stud positions 100/120/140 preserve the recorded left/right platform
and base contacts while shortening its front edge from X=50 to X=90. The
preparer freezes every other occurrence and every joint/limit and does not
run native checks. Native motion and IO must still validate the hypothesis;
historical failures and live-planner status stay unchanged.

Preparation v1 stopped on C23 before any state edit. The original IO has no
CustomParts dependencies, allowing the restricted empty-import migration.
Preparation v2 produced revision 29 at
`runs/car-modules-20261031/cabin-support-repair-v2`, with state SHA256
`0ef3ba70a3fc34a8fc421d3b3cee503e9e179de7aa71b1d339592e3e636c91fa`.
Its source inventory, other occurrence geometry, role bindings and joints are
unchanged. Native static/motion/IO statuses are all unverified. The historical
source still lacks the empty directory; it was reconstructed only in the new
revision, and `source_assets_bound=false` remains explicit.

No Python suite, live planner, renderer or frontend build has been run in
this batch. Remaining capability and acceptance gaps remain open. Unified
verification has not started.

## Fourth repair batch (2026-11-02, awaiting consolidated validation)

C24 now installs every namespaced source section, preserving row IDs and
rewriting internal references. Native joint requests are derived at installed
contacts; joint declarations and leaf creation commit one external revision.
Immutable generation manifests are shared by identical recipes, while
occurrence-specific joint/contact records remain separate. Any failed
derivation rolls back the nested definitions and success provenance.

Host-owned recipes implement a 20-part/7-joint compact chassis, 8-part cabin
with shortened support, and 4/6/8-stud left/right scissor doors. Only native
parts are selected; size variants change parts rather than scale geometry.
A four-module common-frame example is expected to contain 42 parts and 9
joints. It explicitly remains an unverified integration candidate without
body, handwheel transmission, motion or appearance acceptance. Named source
instances and complete generation records are paged context resources.

The C01-C24 implementation batch is now frozen for consolidated validation:
relevant Python regressions, native expansion/IO/recovery, thousand-part
coverage and frontend build. Functional/physical gaps remain separate; test
passes cannot close A01-A14 without their stated evidence. Record the full
failure set before starting the next repair batch. No new test result is
claimed by this entry.

## Consolidated validation 1 (2026-11-02)

Full Python suite: 1,453 passed, 3 failed in 812.08 seconds; JUnit:
`runs/consolidated-20261102/python-results.xml`. Frontend production build
passed. The 64x64x8 native expansion/IO case passed in 36.27 seconds.

Failure inventory before further edits:

- C01 reopened: 9x7x3 panel retains a 3-part vertical corner island; shifted
  border/core packing repeats the same isolated corner.
- C25 (P1): compact cabin envelope excludes actual native bounds; four-module
  integration candidate is rejected before completion.
- C26 (P2): nested-envelope regression fixture introduces coincident source
  and target ports first, so it tests ambiguity rejection instead of reaching
  the final parent-envelope guard. Isolate its intended failure path.

Independent cabin repair validation completed in 245.20 seconds. Native
static, ordinary geometry motion, 9 linked steering poses and 324 rolling
poses passed, as did preview and IO graph roundtrip. Source/geometry remained
unchanged. The full vehicle motion report remains failed for absent wheel
role bindings. This is an offline repair result, never live-planner or
whole-car acceptance. Report: `runs/consolidated-20261102/cabin-support/report.json`.
Six actual views were inspected; tyre tint remains visible. Local native
colour 0 is #05131D, so a renderer defect is not established.

## Final Focused Regression And Re-Audit (2026-11-02)

The first full-suite failures C01/C25/C26 now pass in the final repair batch.
C25's cabin envelope admits the measured Y=-26 LDU extent; C26's fixture
reaches the intended final-parent-envelope rejection instead of an unrelated
interface ambiguity. The combined compact plan passes native installation,
42-part/9-joint IO and restart checks.

C01's local seam/rotation experiments failed and were superseded. Version
`native-module-expansion.v7` selects from at most 21 deterministic coverings,
allowing native plate rotation in the base and crossing layer. It first
checks the discrete vertical-coverage graph; the selected geometry still
must pass the independent native connector/collider checks. No native gate
is waived. The original odd 9x7x3 case, added 3x3/5x5/7x9 and single-row
cases, cutouts and thousand-part IO case all passed.

Final related regression: **306 passed**, 14 dependency deprecation warnings,
168.50 seconds. JUnit: `runs/consolidated-20261102/final-regression-results.xml`;
log: `runs/consolidated-20261102-final-regression.log`. Thousand-part native
expansion/IO took 40.78 seconds. Frontend production build passed again and
`git diff --check` passed. The complete suite has not been repeated after
the final repairs; no new CI or publication evidence is claimed. Do not add
the first-suite pass count to this focused count and call it a full pass.

Re-audit confirmed C27 from O01: `planning_evidence` inlines every distinct
queried part/result. Synthetic records with 20 ports each measured 1,743
characters at one query, 161,997 at 100 and 810,797 at 500. These are raw
summary sizes, not measured model token counts. Next work must bound inline
history while retaining full raw observation resources and useful active
part recall. O02 module roots/interfaces in large graphs, O04 pre-limit
shape construction costs and O05 cancellation/scale coverage remain open.
Functional/live-planner and physical gaps remain independent of software
regression results.

## Second-Batch Audit Additions (Before Repairs, 2026-11-02)

- C28 (P1): the new compact integration runner imports
  `AssemblyBudgetExceeded` from `job_runtime`, but its definition belongs to
  `assembly_agent`. The runner fails at import before producing verification.
- C29 (P2, confirmed from O04): shape evidence converts both complete arrays
  to Python lists, serializes one complete indented JSON string, writes it,
  then checks the 128 MiB limit. A synthetic pair of 100,000-row arrays uses
  3,600,000 array bytes, produces 10,500,043 JSON bytes, and peaks at
  94,291,035 Python-allocated bytes with `tracemalloc`. This does not measure
  process RSS or the mesh loader. Bound chunk conversion/output and preserve
  any existing resource if writing exceeds the limit.

The full Python suite is still collecting failures. Frontend production
build passed, and historical examples verified 106 recorded file hashes plus
all LDraw/BOM totals. These checks are not module-plan motion acceptance.

## Second-Batch Consolidated Results And Re-Audit (2026-11-02)

Before repair: 1,467 passed, 2 failed in 1,224.72 seconds. C02 reopened at
12,159 characters against the unchanged 12,000 limit; C28 was the expected
runner import failure. Both and C29 were repaired together before freezing.

Final full suite: **1,473 passed, zero failures**, 14 dependency deprecation
warnings, 943.85 seconds. JUnit:
`runs/consolidated-20261102-batch2/final-python-results.xml`. Frontend build
passed again. Historical examples verified 106 recorded hashes and all
LDraw/BOM totals. No new CI, commit or publication is claimed.

The four-module 42-part/9-joint candidate passed native static checks,
243 ordinary poses, 9 linked steering poses, 324 individual-wheel rolling
combinations, six-view preview and IO graph roundtrip in 471.23 seconds.
Code, script, graph and native dependency bytes remained unchanged. Report:
`runs/consolidated-20261102-batch2/compact-vehicle-v2/report.json`.
Views were inspected; tyre tint remains visible, without establishing a
renderer bug. This is deterministic sampled integration, not live-planner,
all-joint-combination, appearance, whole-vehicle or physical acceptance.

C27/O02 regressions passed. At 500 queries, inline evidence is 19,980
characters rather than the earlier 810,797; active ports remain intact and
488 omissions retain raw resource access. C29's bounded chunk writer peaks
at 460,327 Python-allocated bytes in the 100,000-row-per-array case, versus
94,291,035 before; compact output formatting also reduces the JSON bytes.
These measurements exclude mesh loading and resource reading. Compile and
native cancellation each responded around 31 ms to a 20 ms deadline in one
run per stage, with atomic native cancellation. This is not a worst-case
latency bound. Reports are under this batch's `shape-streaming`,
`planning-memory-measurements.json` and `cancellation-measurement-v2` paths.

Re-audit found **C30 (P1), still open**: changing the source GLB inside a
fixture's mesh-load callback is accepted. Exported bounds describe the old
unit cube while provenance binds the new two-unit cube's hash. Reproduction:
`runs/consolidated-20261102-batch2/shape-source-drift-audit/report.json`.
Only artificial fixture files changed. Require bound source bytes, reject
input drift through loading/writing, preserve existing resources on failure,
and cover both drift stages before closing C30. The passing regression
suite does not cover this newly reproduced failure.

Further work remains: A15 local-model output/context capacity; O06 complete
graph context growth (1,000 synthetic joints produce 134,981 raw JSON
characters despite the 32-root window); mesh-loader memory and broader
scale/cancellation measurements; live LLM planning and the existing vehicle,
generic-object and physical acceptance gaps.

## Third-Batch Repairs And Re-Audit (2026-11-02)

C30 now parses JSON from captured bytes and loads the mesh from a private,
checksum-verified snapshot. Provenance binds those bytes. Before atomically
replacing the output, preparation rechecks the mesh, reconstruction record,
calibration, specifications and references. Ten source/stage drift cases and
a parser-mutated snapshot case cover rejection, old-output preservation and
temporary-file cleanup. The initial consolidated suite passed 1,487 tests
in 619.69 seconds with 14 dependency warnings; frontend build also passed.
Report: `runs/consolidated-20261102-batch3/python-results.xml`.

Re-audit then reproduced C31 (P1): `document_resource` hashed one file open
and parsed another. A fixture changed JSON after checksum verification,
and unchecked content was accepted. No production inputs changed. Evidence:
`runs/consolidated-20261102-batch3/context-resource-drift-audit/report.json`.
The repair performs one bounded read, hashes and parses those exact bytes,
then checks source stability through validation. Failed loads are not cached.
Tests cover substituted read bytes, mutation during validation with successful
retry, and actual read growth beyond the limit. `vehicle_assembly_trials.py`
is now included in `execution_hash`. This revision was frozen for a new full
suite and live v2, rather than inheriting v1's earlier execution identity.

Live template adaptation v1 passed in 373.06 seconds and v2 in 380.05 seconds.
Each used ten decisions, zero tool errors and exactly one successful
`apply_module_plan`, with no leaf-part editing. Starting empty, the planner
adapted a supplied four-module plan to white rims, green seats and yellow
doors; the host expanded 42 native parts and nine joints. Current static,
ordinary motion, 333 linked/rolling samples, preview, IO roundtrip and
explicit finish passed. Actual preview pixels were attached to later model
inputs (v1 steps 8/9; v2 steps 7/8/9), and six views were inspected.
Reports: `runs/car-modules-20261102/module-plan-live-v1/report.json` and
`runs/car-modules-20261102/module-plan-live-v2/report.json`.

V1 execution hash is
`03290e51d38a62fff091ad9a3638f055eb87dc3d39db6eca59365acd07518228`;
v2 is `3edafde385f10e12746b2868950843b369ea6d2c30409e34810fb45d8048ce62`.
Both runs retained their code/probe identities during execution, but only v2
covers C31. These are supplied-template adaptation results, not independent
designs, held-out trials, production scheduler integration, candidate
comparison, whole-car appearance, steering-wheel transmission, physical
retention, load or Studio acceptance. Neither has a vehicle completion pass.

O07: v1 read `module_progress` twice before accessing joint IDs through
`context`. The next-step motion-profile pointer should be clearer. This was
an efficiency issue in an ultimately successful run. O06 remains open:
complete compact `input_text` measured 12,120 to 56,940 raw characters in
both runs, rather than a measured token count or bounded total context.

O08: the probe's `plan_issues` checks module IDs and recipe parameters but
does not compare every requested preserved placement/interface/dependency
field. A placement-only mutation returns no plan-level issue; this alone
does not show that full native checks would pass. Independent exact-plan
comparison confirmed both actual runs retained the requested template.
Add that comparison to the probe's automatic acceptance in the next batch.

Production `assembly_website._run` still constructs a vehicle contract and
uses `ModuleScheduler`; the independent probe bypasses those production
vehicle-role/candidate gates. General-object scheduling (A12) and the
historical A01-A15 capability/acceptance gaps remain separate from these
software fixes. No commit, push or updated CI is claimed.

Final consolidated validation after C31: **1,490 passed, zero failures,
zero skips**, 14 dependency deprecation warnings, 662.99 seconds. JUnit:
`runs/consolidated-20261102-batch3/final-python-results.xml`; log:
`runs/consolidated-20261102-batch3-final-python.log`. The thousand-part
native validation/IO test took 38.79 seconds; this is not a complex-car
planning result. Frontend production build and historical examples (106
recorded hashes and all LDraw/BOM totals) passed. `git diff --check` passed.

C30/C31 are now regression-verified. Batch evidence hashes, current v2 and
historical v1 execution identities are bound in
`runs/consolidated-20261102-batch3/validation-index.json`. The independent
exact-plan comparison and per-decision input lengths are recorded in
`live-plan-audit.json`. O06/O07/O08 and the production, vehicle, general-object
and physical acceptance gaps remain open; passing this batch does not mean
that all project problems have been solved.
