# Visualise and judge a codebase — Team Matrix (CHECK24 @ hackaTUM)

Deterministic analysis pipeline that turns a repository into JSON for a static frontend:
ranked architecture findings with GitHub permalinks, a module graph and a treemap.
Facts come from static analysis and git history; the LLM only writes assessments and summaries
on top of them.

**Live site: https://matrix-hackatum.github.io/check24-codebase-report/** (rebuilt from the
committed results in `out/` on every push to `master` by `.github/workflows/pages.yml`).

## How it works

```mermaid
flowchart LR
  A[Git repo + history] --> B[Inventory<br/>scc, filters]
  B --> C[Parse<br/>tree-sitter]
  C --> D[Resolve<br/>typed dependencies]
  A --> E[History<br/>one git log pass]
  D --> F[Graph<br/>classes + modules]
  E --> F
  F --> G[Findings<br/>cycles, god classes,<br/>hotspots, layers]
  G --> H[Rank<br/>top 10]
  H --> I[LLM judge<br/>1 finding per request]
  I --> S[LLM summary<br/>3-4 sentences per repo]
  F --> J[LLM describe<br/>module purpose]
  S --> K[report.md + JSON<br/>+ web app]
  J --> K
```

Everything up to "Rank" is plain code: no LLM, same output on every run. The LLM only adds what
code cannot know, and every answer is checked against the input it was given.

**1. What we do with the repository (deterministic, about 70 s for Artemis on a first run)**

| Step | What happens | Result for Artemis |
|---|---|---|
| Clone | pin the commit SHA; every link points to that exact commit | `d8fc451` |
| Inventory | `scc` per file; drop tests, generated code, vendored and build output, assets, docs, CI, exercise templates | 681k LOC in 8,399 files |
| Parse | tree-sitter in parallel, cached per git blob. Java and TypeScript precisely: types with line ranges, imports, annotations, injected types, fields, methods, Angular selectors and templates. Any other language with a grammar: classes, functions, complexity and docs, with dependencies matched by name | 6,730 files |
| Resolve | imports through Java packages, `tsconfig` paths and workspace packages; Angular templates through selectors; each dependency gets a kind: `extends`, `implements`, `injects`, `field`, `template`, `uses`, `type` | 41k typed dependencies, 1 unresolved TS import |
| History | one streamed `git log --numstat`, split into parallel chunks, renames followed; bulk commits (more than 100 files) left out of churn | 12,703 commits |
| Graph | class graph plus modules (split when a module holds more than 20% of a language); roles (web, service, repository, domain, …), cohesion (TCC, LCOM4), components sized with their template and styles | 76 modules |
| Findings | module and class cycles (SCC) with cheapest cuts and shortest loops; god classes and hotspots with cohesion, co-change and bug-fix facts; layer violations judged against the repo's own convention | 107 findings |
| Rank | severity × size × recent churn, ties by id; top 10 mixes kinds | 10 headline findings |

**2. What we prepare before the LLM**

- For each medium or high finding: its title, type, severity, the measured facts and metrics, and at
  most 60 numbered code lines chosen by code (a class's header and sampled method signatures, or
  the import line of each cycle edge and its first use).
- For each module: its most used class names with their roles and the modules it depends on and
  is used by. No code.
- For the bonus: the measured before/after change and the titles and descriptions of the pull
  requests that touched the files involved.

**3. What we send, what comes back, and how it is checked**

- One finding (or one batch of 10 modules, or one drift item) per request, about 1,100–1,500
  input tokens each, temperature 0, `gpt-6-luna` through the CHECK24 gateway, in parallel.
- Back comes JSON: a 2–3 sentence assessment with `path:start-end` citations, a one-sentence
  module description, or an improvement / degradation / unclear verdict citing pull requests.
- Checked before use: citations must point at lines the model was shown, numbers must appear in
  its input, pull requests must come from the given list, truncated answers are rejected. Each
  assessment shows its check result.
- Cached per request, so a rerun makes no calls and returns the same text. Per repo: 26–36
  requests, 42–59k tokens, 1–2 US cents (see [Results](#results)).

Details of each step follow below.

## Key decisions and trade-offs

| Decision | Why | What we gave up |
|---|---|---|
| Three levels of precision per language, chosen automatically | correct, typed dependencies need per-language import resolution; that is built for Java and TypeScript (with Angular templates), which are 96–98% of our three repos. Every other language still gets classes, functions and name-matched dependencies, or at least size and history | name-matched dependencies miss ambiguous names and can be wrong where a name is reused as a local variable; layer and authorization rules exist only for Java and TypeScript |
| Files are the class-level nodes; Angular components include their template and styles | one class per file in Java; components are one unit of change | no separate node for nested classes |
| Modules come from the code's own folders and packages, split automatically when one holds more than 20% of a language | works on any repo without configuration; newcomers recognise the names | module boundaries are folders, not declared architecture |
| Few finding types with full evidence: cycles, god classes, hotspots, layer violations, duplication, endpoint authorization | "two judge dimensions with real evidence beat nine with vague LLM text" | security is limited to one structural check (does every endpoint declare authorization the way the rest of the repo does); finding vulnerabilities needs data-flow analysis, and a shallow scan would mostly produce false alarms. Documentation is a measured fact (coverage per class, module and repo), not a finding type |
| Layer rules are judged against the repo's own habits | a rule most classes break is a convention to confirm, not 600 warnings (Artemis: 70% of web classes use repositories directly) | a codebase-wide bad habit is reported once, as low severity |
| Hotspots use the last 12 months and skip commits touching more than 100 files | hotspots should show where work happens now, not mass refactors or license headers | very large real feature commits also do not count toward churn |
| Cohesion is reported as TCC and narrowly used dependencies, not only LCOM4 | LCOM4 was 1 for almost every large service (cross-cutting fields link everything); TCC and narrow dependencies name concrete extraction candidates | no single "cohesion score" ranking |
| The LLM sees one finding at a time with facts and at most 60 code lines | focused, checkable answers; cached so reruns are identical and free | the LLM never sees the wider code base, so it cannot find problems on its own |
| Every LLM answer is checked: cited lines, numbers, class names, pull request numbers | the briefing asks that every cited file, line and symbol is real; failures are shown, not hidden | a correct but rounded number is flagged too |
| Static site, no backend | works from GitHub Pages or any file server; nothing to run during the demo | analysis is started from the command line, not from the page |

## LLM judge

Every medium and high finding goes to the LLM (the 10 headline ones first in the report and UI), each as its facts plus at most 60 numbered code
lines: for a class, its declaration header and an evenly sampled outline of method signatures;
for a cycle, the import line of every edge and the first line that uses it. Never whole files.
The model must cite `path:start-end` from those lines; citations outside them are dropped and
counted in `llm_dropped_citations`. Every number in the assessment (outside code references) must
also appear in the facts or code lines the model was given, or follow from two numbers on the same
line of that input (a difference, a ratio, a percent change or a share, rounded as written, so
"8 more modules" passes for "used by 25 → 33 modules"); any that do not are listed in
`llm_unverified_numbers` and shown under the assessment in the report and
the UI rather than silently removed. Calls use temperature 0 and are cached on disk by a hash of
the request (`cache/llm/`), so reruns cost nothing and return the same text. Token usage is
printed per run and appended to `cache/llm/usage.jsonl`.

An executive summary per repository (`summary` stage, `summary.json`) is written from measured facts
only: size and languages, the headline findings with their first two facts, duplication,
documentation coverage, endpoint authorization and the before/after tally with its main changes.
It is 3-4 sentences on what the codebase is, its main structural risk, where to start (naming #1)
and whether it changed for the better since March 2025. Numbers and class names are checked
against those facts like the assessments, and the result is shown under the summary in the
report ("In short"), the Start here panel and the home page.

Configure in `.env` (see `.env.example`): `LLM_API_KEY`, optional `LLM_MODEL` (default
`gpt-6-luna`), served through the CHECK24 OpenAI-compatible gateway.

## Module descriptions

Code cannot say what a module is for, so `describe` asks the LLM for one sentence per module
(at most 20 words), giving it only the module's most used class names with their roles and the
modules it depends on and is used by. Modules are sent in batches of 10, in parallel, and cached
per request; answers for modules that were not asked or run over 30 words are dropped. Grouped
`(other)` modules get a fixed description without the LLM. About 10–15 s and under a cent per
repo on the first run. Shown in the report's module table and the graph inspector.

## Results

Committed outputs per repository live in `out/<repo>/`: `report.md` (the quality report),
`findings.json`, `graph.json`, `functions.json`, `treemap.json`, `drift.json`, `meta.json` and
`usage.json` (LLM token usage of that analysis), plus `out/index.json` across repos. Intermediate files (`parse.json`,
`history.json`, `inventory.json`) are regenerated by the pipeline and not committed.

| Repository | Commit | LOC | Findings | LLM requests | Input tokens | Output tokens | Cost |
|---|---|---:|---:|---:|---:|---:|---:|
| [ls1intum/Artemis](out/artemis/report.md) | `d8fc451` | 678,868 | 116 (30 high) | 109 | 198,896 | 55,237 | $0.062 |
| [keycloak/keycloak](out/keycloak/report.md) | `94ec569` | 529,764 | 145 (25 high) | 134 | 200,244 | 64,452 | $0.067 |
| [thingsboard/thingsboard](out/thingsboard/report.md) | `43adee4` | 867,627 | 189 (26 high) | 165 | 213,921 | 77,479 | $0.077 |

All requests use `gpt-6-luna` through the CHECK24 hackathon gateway, which also prices them; the
reports and the web app only say "LLM", and the model of every answer is kept in `findings.json`
(`llm_model`) and `usage.json`. Token usage counts every request behind the analysis (assessments for every medium and high
finding, the module descriptions, the before/after verdicts and the summary), whether it was answered fresh or from the cache, so it
is the same on every rerun.

## Bonus: before and after March 2025

```bash
make bonus REPO=artemis   # before snapshot + drift + report; run after make run-artemis
```

`analyzer.snapshot` runs the deterministic stages on the last mainline commit before 2025-03-01
(`git rev-list --first-parent --before`) into `out/<repo>-before/` (not committed); the `drift`
stage then compares it with the analyzed commit and writes `out/<repo>/drift.json`.

- **Same module scheme for both snapshots.** A before-file is matched to its current file through
  the rename map the history pass builds commit by commit (`renamed_from` in `history.json`;
  7,153 moved paths in Artemis, whose client and packages were restructured), otherwise through
  its folder. Without it, moved code looks like new modules and new files.
- **Architectural drift:** modules that grew most or are new or gone, new and removed module
  dependencies (a new dependency that closes a two-way pair is a degradation), the largest module
  and class cycles before and after, and instability of the most used modules.
- **Emerging hotspots:** files whose rank by changes × size rose most (each snapshot counts the
  year before its own commit), including files that did not exist before.
- **Change activity:** monthly averages for the 24 months before vs since the cutoff (commits,
  code added, commit size p90, commits over 1,000 lines, test lines per code line, share of
  bug-fix commits, commits naming an AI tool), how many of the largest files were created after the cutoff, duplicated code
  before vs now (it fell in all three repos, e.g. Artemis 2.6% → 0.7%), and documented public
  methods in the most-used classes before vs now.
- **Measured verdicts** follow fixed rules (a cycle that grew is a degradation, more test lines per
  code line an improvement, growth alone is neutral).
- **Against the pull requests' goals:** for up to 9 items per repo, the pull requests that changed
  the involved files after the cutoff are found from commit subjects (`(#1234)`, `Merge pull
  request #1234`) and fetched with `gh` (cached in `cache/github/`). One LLM request per item weighs
  the measured change against their stated goals: improvement, degradation or unclear, citing only
  those pull requests; numbers in the reason are checked like the headline assessments.
- Wording throughout: signals, not proof; code is "changed since the cutoff", never "written by AI".

Shown on each repository's Before / after page and as a table in `report.md`.

## Setup

Requirements: Python 3.11+, `git`, [`scc`](https://github.com/boyter/scc), Node.js 18+ with npm (for
the web app) and the GitHub CLI `gh` (only for the before/after pull-request context).

**View the committed results (no analysis needed, only Python 3 and Node.js):**

```bash
make serve     # copies out/ into the web app, builds it and serves http://localhost:8093
```

**Rerun an analysis:**

```bash
make setup             # Python venv + dependencies, checks git and scc
cp .env.example .env   # add LLM_API_KEY; without it the LLM stages are skipped, everything else runs
make run-artemis       # clone + full pipeline (about 50 s after the clone)
make bonus REPO=artemis
make site
```

## Usage

```bash
python -m analyzer <repo_url_or_path> --out out/<name>/ [--stage STAGE] [--rev SHA] [--jobs N]
```

- `--stage` runs one stage only (`clone`, `inventory`, `parse`, `history`, `graph`, `findings`, `judge`, `describe`, `drift`, `export`); default is all.
  Every stage reads its inputs from `out/<name>/`, so it can be rerun alone.
- `--rev` analyzes another commit (checked out as a git worktree under `repos/`).
- `--dry-run` makes `judge` build its prompts (written to `cache/judge-prompts/`) without calling the LLM.

```bash
make run-all                          # Artemis, Keycloak, ThingsBoard
make run-keycloak                     # one repo
make rerun-check REPO=thingsboard     # cold run vs warm run, outputs must be identical
```

| Repo | Why | Commit analyzed | LOC (after filters) |
|------|-----|-----------------|---------------------|
| [ls1intum/Artemis](https://github.com/ls1intum/Artemis) | required | `d8fc451` (2026-11-27) | 681k (Java 306k, TS 237k) |
| [keycloak/keycloak](https://github.com/keycloak/keycloak) | Java + React TS, since 2013, has CLAUDE.md/AGENTS.md/Copilot instructions | `94ec569` (2026-11-27) | 530k |
| [thingsboard/thingsboard](https://github.com/thingsboard/thingsboard) | Spring + Angular like Artemis, since 2016, one agent instruction file (since 2026-03) | `43adee4` (2026-11-27) | 883k (Java 383k, TS 331k) |

### Run time (Artemis, Intel i9-9980HK, 8 cores; after the one-time clone)

Measured on 2026-11-29 with the full pipeline (`python -m analyzer`, all stages):

| | Parse | History | Duplication | Drift | Inventory, graph, findings, export | LLM stages | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| First run, empty parse and history caches | 22.9 s | 21.4 s | 6.8 s | 10.9 s | 7.6 s | not timed | **71 s** + LLM |
| Rerun, same commit | 4.4 s | 0.7 s | 5.0 s | 12.2 s | 7.4 s | 4.0 s (100 answers, all cached) | **34 s** |

The first run's LLM time is network-bound (about 109 requests for Artemis) and was not part of
this measurement. The cold run was made in a fresh working folder; its output was identical to
`out/artemis/` except `analyzed_at` and the checkout path.

Parsing runs in a process pool and is cached per git blob SHA (`cache/parse/`). The history pass
splits the commit list (`git rev-list`) into 6 chunks that `git log --no-walk` diffs in parallel,
then folds them newest to oldest exactly as a single pass would; the result is cached per commit
SHA and inventory (`cache/history/`, bump `HISTORY_VERSION` when the history logic changes). The
judge calls run in parallel and are cached per request (`cache/llm/`). `make rerun-check`
clears the parse and history caches for its first run, so it compares a cold run with a warm one.

## Stages

| Stage       | Output           | What it does |
|-------------|------------------|--------------|
| `clone`     | `meta.json`      | clones into `repos/<name>`, pins the commit SHA, builds the permalink base |
| `inventory` | `inventory.json` | `scc --by-file` LOC/complexity; drops tests, generated, vendor, build output, assets, docs, CI, exercise templates |
| `parse`     | `parse.json`     | tree-sitter in parallel (precise for Java and TypeScript, name-based for ~30 other languages), cached per git blob SHA in `cache/parse/` |
| `history`   | `history.json`   | one streamed `git log --numstat` pass up to the analyzed SHA, renames followed |
| `graph`     | `graph.json`     | file/class dependency graph plus module graph with size, churn, hotspot, fan-in/out |
| `findings`  | `findings.json`  | deterministic findings, ranked; top 10 are the headline |
| `judge`     | `findings.json`  | LLM assessment for every medium and high finding |
| `describe`  | `graph.json`     | one-sentence LLM description per module, from class names, roles and dependencies |
| `drift`     | `drift.json`     | before/after March 2025 comparison with PR context (needs `make bonus`) |
| `summary`   | `summary.json`   | 3-4 sentence LLM executive summary from the measured facts, checked like the assessments |
| `export`    | `treemap.json`, `report.md`, `../index.json` | treemap data, the per-repo quality report, and an index of all analyzed repos |

`parse.json` holds per file: package (Java), declared types with line ranges, and imports
with their resolved target. Import `kind` is `import`, `static`, `same_package` (Java types
used without import), `dynamic` (`import('...')`, e.g. Angular lazy routes) or `reexport`.
Import `status` is `internal`, `excluded` (target exists but was filtered out),
`generated`, `external` or `unresolved`.

`history.json` holds per file: commits, changed lines (all time, last 365 days before the
analyzed commit, and since 2025-03-01), author count and top-author share, AI-attributed
commits. Bulk commits (more than 100 files: migrations, license headers, upstream imports,
large moves) are left out of a file's churn, because a hotspot should mean repeated, focused
change; they still follow renames, count in the monthly statistics and are listed in
`bulk_commits` (sha, date, files, subject), and each file keeps its `bulk_commits` count. Plus co-change pairs (≥ 5 shared commits, commits touching > 30 files skipped),
monthly aggregates (code vs test lines, commit size p50/p90, large commits, bug-fix commits) and AI evidence:
commits attributed to an AI tool in their metadata (`Co-Authored-By`, "Generated with",
agent bot authors) and agent instruction files (`CLAUDE.md`, `AGENTS.md`, `SKILL.md`, …) with
their first commit. Attribution is a lower bound: most AI-assisted commits carry no marker.

Bug fixes stand in for the issue tracker: a commit counts as a fix when its subject says `fix`,
`bug`, `hotfix`, `regression` or `fixes/closes/resolves #123`. Every file and Angular component
keeps its bug-fix commits of the last year, so god-class and hotspot findings can say "12 of its
40 changes in the last year were bug fixes". It reads the repo's own history, needs no tracker
access and stays deterministic; it misses fixes whose message does not say so.

Languages: each file's language comes from scc, and the parse stage picks the best analysis it has:

| Precision | Languages | What you get |
|---|---|---|
| precise | Java, TypeScript | imports resolved to files (packages, `tsconfig` paths, Angular templates), typed edges, roles, layer and authorization rules |
| names | any language with a grammar in `tree-sitter-language-pack` that we map from scc: Python, Go, Kotlin, Rust, C#, PHP, Ruby, JavaScript, Scala, Swift, C, C++, Dart and more | classes and functions with line ranges, complexity, docs, decorators and base classes; a file depends on another when it mentions a class or public function name (6+ characters) that is defined in exactly one file of the same language. Names being declared (properties, variables, parameters), the member part of `obj.member`, and package or namespace declarations do not count as mentions |
| files | other code languages | size, complexity and change history only: hotspots, treemap, duplication, co-change |

Roles for other languages come from what the code declares, strongest signal first: a framework marker
(`@router.get`, `@app.route`, `[ApiController]`, Kotlin `@Service`), a base class (`models.Model`, `APIView`,
`ControllerBase`, `DbContext`, `BaseModel`), the file or class name suffix (`OrderController`, `user_service.py`,
`ArticleRepository`), then the two nearest folders (`handlers/`, `repository/`, `domain/`). The Java layer rules
then apply to every language that has these roles, with the same convention-relative severity. God classes
need at least 5 dependents and 300 lines, and hotspots at least 5 changes in the last year, so a language with
a handful of files cannot produce percentile-only findings.

Markup, styles and build scripts (HTML, CSS, Shell, Dockerfile, Gradle, SQL, …) are not nodes. The report and the
Start here panel say which precision each language got. Files with a line longer than 20,000 characters are treated as bundled or minified output, and tool configs
(`eslint.config.*`, `webpack.config.*`, `jest.config.*`, …) as build configuration; neither is a node. Tests are recognised by folder and by the usual file
patterns per language (`*_test.go`, `test_*.py`, `*.spec.ts`, `*Test.java`, …), and `examples/` or `demo/`
folders are not counted as production code. Checked on Flask (Python) and Cobra (Go): both get module maps,
cycles, hotspots and duplication from the same pipeline.

Documentation coverage: a class or public method counts as documented when a `/** … */` comment
sits directly above it (decorators skipped). Overrides (`@Override`, `override`), Angular
lifecycle hooks (`ngOnInit`, …) and `equals`/`hashCode`/`toString` inherit their contract and
are not counted. Coverage is reported for the whole repo and for the most-used classes (fan-in at
or above the 90th percentile of their language), since those are the APIs newcomers read first;
each module, god class and hotspot carries its own share.

Endpoint authorization: every Spring (`@GetMapping`, `@PostMapping`, …, `@RequestMapping`) and
JAX-RS (`@GET`, `@POST`, …) endpoint method is recorded with its verb, full path and line range
(`endpoints.json`). It counts as declared when it or its class carries an authorization
annotation (`@PreAuthorize`, `@PostAuthorize`, `@Secured`, `@RolesAllowed`, `@PermitAll`,
`@DenyAll`, `@Internal` or Artemis' `@Enforce…` family). Otherwise it is public by path (`noauth`,
`public`, `.well-known`), authenticated by a token in the path (`{deviceToken}`, `{routingKey}`,
`{secret}`), checked in code (its body calls `check…Permission`, `require…Manage`,
`isAtLeast…` and similar), or undeclared. Findings are raised only when the repo has an
annotation convention (≥ 80% of endpoints annotated): Artemis (99%) and ThingsBoard (92%) do;
Keycloak checks permissions in code, so it gets a coverage note instead of hundreds of false
alarms. Undeclared endpoints are grouped per controller; medium if one of them changes data
(POST/PUT/DELETE/PATCH), else low. Every finding says it is not proof of a hole: a filter or the
security configuration may protect the endpoint, so it needs a reviewer's look.

Modules: the deepest Java package (and TS folder) holding ≥ 80% of the files is the root;
its direct children are the modules, e.g. `java/exercise` for `de.tum.cit.aet.artemis.exercise`
and `ts/exercise` for `src/main/webapp/app/exercise`. A module holding more than 20% of its
language's files is split into its subfolders (stepping through single-folder levels like
`src/`); the 19 largest become modules and the rest are grouped as `(other)`. Files outside
the root group by their first path segments. Hotspot = commits in the last 365 days (bulk commits excluded) × LOC,
reported as a percentile (0–1) for coloring; `hotspot_raw` keeps the product.

Findings (all thresholds are per-language percentiles, so they adapt to each repo):

| Type           | Rule | Severity |
|----------------|------|----------|
| `module-cycle` | strongly connected component in the module graph; lists the cheapest cuts (two-way module pairs where one direction has very few imports) with the import lines | high if ≥ 3 modules |
| `class-cycle`  | strongly connected component in the class graph with ≥ 3 classes or spanning ≥ 2 modules; shows the shortest cycle through the most used class with the import line of every edge | high if ≥ 20 classes or ≥ 3 modules, medium if ≥ 2 modules or ≥ 5 classes |
| `god-class`    | LOC ≥ p95 and fan-in ≥ p97 | high if both ≥ p99 |
| `hotspot`      | hotspot percentile ≥ 0.99 (god classes already carry their hotspot facts) | high if ≥ 0.997 |
| `endpoint-auth` | endpoints with no authorization annotation and no recognised check, in a repo whose convention is annotations; grouped per controller with every endpoint's verb, path and lines | medium if one changes data, else low |
| `duplication` | clones of at least 20 normalized lines (10-line windows hashed after masking strings and dropping blank lines, comments, imports, annotations, lone braces and identifier lists), with both line ranges; repo-wide duplicated share in the report and overview | high if ≥ 80 lines, medium if ≥ 35 |
| `layer-violation` | dependencies against the layering, from class roles: web → repository (bypassing services), service → web, repository → service/web, domain → service/repository/web, DTO → service/repository/web, TS model → component/service; TypeScript `import type` ignored | high if ≥ 10 classes; **low** if most classes of the layer do it (≥ 50%: a team convention to confirm, not a slip) |

Ranking: `score = severity_weight × (1 + ln(1 + LOC/1000)) × (1 + ln(1 + churn/10))` with
severity weights high 3, medium 2, low 1, LOC and churn summed over the finding's classes.
Ties break by `id`. The top 10 is filled in score order with at most 2 module cycles and 3 of
each other type, so the headline covers different kinds of problems; the rest follow by score.

### Code model (graph.json, `schema_version` 2)

Each class or interface records its heritage, annotations/decorators, injected types
(constructor parameters, `@Autowired`/`@Inject` fields, Angular `inject()`), field types and
member counts. Names are resolved through the file's own imports, so every dependency carries
typed `kinds`, strongest first:

| Kind | Meaning |
|------|---------|
| `extends` | inherits from the target |
| `implements` | implements the target interface |
| `injects` | receives the target through constructor or field injection |
| `field` | holds the target as a field (or record component) |
| `template` | Angular template uses the target's element tag, attribute directive or pipe |
| `uses` | any other use (method bodies, parameters, static calls) |
| `type` | TypeScript `import type`, no runtime dependency |

Every class also gets a `role` from annotations/decorators first, then name suffixes, then
package names: `web` (`@RestController`, JAX-RS `@Path`, `*Resource`), `service`, `repository`
(`@Repository`, interfaces extending `*Repository`), `domain` (`@Entity`), `dto`, `config`,
`component` (`@Component`, `*Provider`), and for TypeScript `component`, `service`, `ui`, `model`,
`routes`, `module`; otherwise `other`. Classes also get cohesion measures from which methods read which fields (static members and
constructors excluded, methods linked by shared fields and by calls to each other):
`lcom4` (number of method groups that share nothing), `tcc` (share of method pairs that use a
common field), and how many injected dependencies (`*Service`/`*Repository`/`*Api`/... fields,
`@Autowired`, TS constructor parameter properties and `inject()`) serve at most 2 methods, with
examples. On large services LCOM4 is usually 1 because cross-cutting fields and helper calls
link everything, so god-class and hotspot findings report TCC and the narrowly used
dependencies instead, which name concrete extraction candidates (e.g. "18 of its 25 injected
dependencies serve at most 2 methods: bonusService only in calculateStudentBonus; ...").
An Angular component is sized as one unit: its TypeScript class plus its `templateUrl` and
`styleUrl(s)` files (node `loc`, with `own_loc` and `companions`), and its churn counts the unique
commits that touched any of those files, so a change to `.ts` and `.html` in one commit counts
once. Without this, template-heavy components looked small (Artemis' IrisBaseChatbotComponent is
1,216 TS + 1,143 template/style lines).

An Angular component is sized as one unit: its TypeScript class plus its `templateUrl` and
`styleUrl(s)` files (node `loc`, with `own_loc` and `companions`), and its churn counts the unique
commits that touched any of those files, so a change to `.ts` and `.html` in one commit counts
once. Without this, template-heavy components looked small (Artemis' IrisBaseChatbotComponent is
1,216 TS + 1,143 template/style lines).

An Angular component is sized as one unit: its TypeScript class plus its `templateUrl` and
`styleUrl(s)` files (node `loc`, with `own_loc` and `companions`), and its churn counts the unique
commits that touched any of those files, so a change to `.ts` and `.html` in one commit counts
once. Without this, template-heavy components looked small (Artemis' IrisBaseChatbotComponent is
1,216 TS + 1,143 template/style lines).

Angular templates (`templateUrl` files and inline `template`s) are scanned for the element tags,
attribute directives and pipes of the repo's own components, directives and pipes (selectors and
pipe names come from their decorators; compound selectors such as `input[ngModel][jhiX]` must
match fully). This recovers dependencies that imports miss: NgModule apps declare components in
modules (ThingsBoard: 2,431 of 2,598 template usages had no import edge), and standalone apps
often import shared modules or barrels instead of the component itself (Artemis: 1,227). A
template edge links to the HTML line that uses the target (`file` + `line` on the edge).
Every method and function is recorded too (`functions.json` per repo, about 38–50k per repo):
name, owning type, line range, cyclomatic complexity (1 + branches, loops, catches, `case`
labels and `&&`/`||`/`??`), visibility, the fields it reads and the methods of its class it
calls. God-class and hotspot findings name their most complex functions with line ranges (e.g.
IrisBaseChatbotComponent's constructor: complexity 60, lines 523–795) and link them as locations;
clicking a class in the graph lists its functions, most complex first, each linked to its lines.
Class cycles report how many of their internal edges are
inheritance, injection, field or other use, and module-cycle cuts say what kind of dependency
the cut is.

TypeScript resolution order: relative path → `tsconfig.json` `paths` (nearest tsconfig,
`extends` followed) → workspace package `exports` (e.g. `@tumaet/ui-angular`) → npm dependency.

## Frontend

Static site in `web/` (Vite + React, Cytoscape.js with the fcose layout, ECharts treemap). It
reads the JSON from `web/public/data/`, which `make site-data` copies from `out/`.

```bash
make site    # copy data, npm install, build to web/dist
make serve   # build, then serve web/dist on http://localhost:8093
```

`web/dist` is plain static files and can be published as is (e.g. GitHub Pages). It needs to be
served over HTTP; opening `index.html` from disk blocks the JSON requests.

- Home page: per repository, the first finding to fix set large (it opens on the graph), the next
  three below it, the ten headline findings tallied by type with one severity-colored dot each,
  a two-line preview of the LLM summary leading to the full report. Below, "How the repositories
  compare": nine measured dimensions by repository (cycles, god classes, layer violations,
  duplication, documentation, endpoint authorization, before/after verdicts, AI-attributed
  commits), each bar scaled to the largest value in its row and the worst value marked in red with
  the word "worst"; AI-attributed commits are shown as context and never marked; every value opens
  its evidence.
- Start here: a panel beside the graph (and a section in `report.md`) that tells a newcomer where
  to look first, per language: the core modules (used by the most other modules, instability
  ≤ 0.5), the largest feature modules, where the web API lives, what changed most in the last
  year and the strongest module-to-module connections, each with its one-line description.
  Every module name opens its classes. Computed from the graph, no extra LLM calls.
- Layers: a second layout for the module map. Modules are placed in six bands by instability,
  leaves on top and the core they rely on at the bottom, so most arrows point down. Arrows that
  point up (red) go from a more stable module to a less stable one, against the Stable
  Dependencies Principle; those are the edges that close the module cycles.
- Repository page: ranked findings on the left; selecting one opens its evidence (measured facts,
  LLM assessment, cited lines, GitHub permalinks) and shows it in the graph. Every cited and
  located line range is shown inline with two lines of context (up to 16 lines), read from the
  analyzed commit with one `git cat-file --batch`, so the code is visible without leaving the
  page or going online. Module findings
  highlight their modules and the cheapest cuts; class findings open their classes with the
  shortest cycle drawn in violet. Double-click a module to open its classes.
- Size and change map: treemap with area = LOC and color = changes in the last year × size.
- Modules: sortable table of all modules with their one-line description, size, dependencies in
  and out, instability, changes, heat and number of findings; filter by name, purpose or
  language; click a row to open the module's classes in the graph (`?m=<module>`).
- Findings can be filtered by kind and severity (chips above the list).
- Click any arrow in a class view to open the import line behind it; click a class or module to
  see the findings it appears in.
- Overview compares the three repositories side by side.
- Keys: j / k step through findings, Esc closes one. Links are shareable:
  `#/r/<repo>/graph?f=<finding id>`.

## Data contract (frontend)

```
meta.json      {repo, sha, analyzed_at, permalink_base, stats{files, loc, modules, edges, functions, core_doc_coverage, endpoints,
                endpoint_auth_share}}
graph.json     {schema_version,
                nodes:[{id, module, loc, churn, hotspot, fan_in, fan_out,
                        label, lang, complexity, commits, churn_lines, authors, first_commit,
                        instability, hotspot_raw, start_line, end_line,
                        kind, role, methods, public_methods, fields, companions?, own_loc?,
                        functions, max_complexity, fixes, doc, documentable_methods,
                        documented_methods,
                        cohesion{lcom4, stateful_groups, methods, fields, tcc, narrow_fields,
                                 dependencies, narrow_dependencies, narrow_examples[], groups[]}}],
                edges:[{source, target, weight, line, file?, kinds[]}],
                modules:[{id, lang, files, loc, churn, hotspot, hotspot_raw,
                          fan_in, fan_out, instability, doc_coverage, description}],
                module_edges:[{source, target, weight, file_edges}],
                roots:{java, ts},
                documentation:{core_rule, core{classes, documented_classes, class_share,
                               methods, documented_methods, method_share}, all{...}},
                security:{endpoints, annotated, public_path, token_path, checked, undeclared,
                          annotated_share, convention, annotations[{name, count}]}}
findings.json  [{id, rank, type, severity, title, nodes[], evidence{facts, metrics},
                 locations[{file, start_line, end_line, permalink}], llm_assessment,
                 level, score, headline, llm_citations, llm_confidence, llm_model,
                 llm_dropped_citations, llm_unverified_numbers}]
treemap.json   [{module, children:[{file, loc, hotspot, label, churn}], lang, loc, hotspot}]
functions.json {file: [{name, type, start_line, end_line, complexity, public, static, fields[], calls[]}]}
endpoints.json [{file, class, name, line, start_line, end_line, verb, path, status, auth[], check}]
snippets.json  {finding_id: {"file:start-end": {from, lines[], more}}}
orientation.json [{lang, modules, files, loc, core[{id, description, fan_in, instability}],
                   largest[{id, description, loc, files}], busiest[{id, description, churn}],
                   links[{source, target, imports, files}], endpoints[{id, endpoints}]}]
index.json     [{name, repo, sha, commit_date, stats, findings, high,
                 top[{id, rank, severity, type, title}], headline[{id, rank, severity, type, title}],
                 drift{cutoff, improvement, degradation, neutral, unclear}, summary,
                 signals{largest_module_cycle, largest_class_cycle, class_cycles, god_classes,
                         hottest, commits, ai_commits, first_agent_file, layer_violations,
                         duplication_share, duplicated_lines, core_doc_coverage, core_classes,
                         endpoint_security}, llm_usage}]
               (one file in out/, lists every analyzed repo for the overview page)
```

Graph nodes are files (one per class in Java); `id` is the repo-relative path, `churn` is
commits in the last 365 days, `weight` counts resolved imports. Everything after the first
line of each entry is an additive extension of the original contract.

`report.md` is the readable quality report per repo: the 10 findings to fix first with their
facts, LLM assessment and permalinks, the main modules, change activity before/after
2025-03-01, and the next 20 findings. Example: `out/artemis/report.md` after `make run-artemis`.

All outputs are sorted, so reruns are byte-identical except `analyzed_at`.
Tell the team before changing this contract.
