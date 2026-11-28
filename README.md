# Visualise and judge a codebase — Team Matrix (CHECK24 @ hackaTUM)

Deterministic analysis pipeline that turns a repository into JSON for a static frontend:
ranked architecture findings with GitHub permalinks, a module graph and a treemap.
Facts come from static analysis and git history; the LLM only writes the assessment
on top of the top findings.

## LLM judge

Only the 10 headline findings go to the LLM, each as its facts plus at most 60 numbered code
lines: for a class, its declaration header and an evenly sampled outline of method signatures;
for a cycle, the import line of every edge and the first line that uses it. Never whole files.
The model must cite `path:start-end` from those lines; citations outside them are dropped and
counted in `llm_dropped_citations`. Every number in the assessment (outside code references) must
also appear in the facts or code lines the model was given; any that do not, including rounded
values, are listed in `llm_unverified_numbers` and shown under the assessment in the report and
the UI rather than silently removed. Calls use temperature 0 and are cached on disk by a hash of
the request (`cache/llm/`), so reruns cost nothing and return the same text. Token usage is
printed per run and appended to `cache/llm/usage.jsonl`.

Configure in `.env` (see `.env.example`): `LLM_API_KEY`, optional `LLM_MODEL` (default
`gpt-6-luna`), served through the CHECK24 OpenAI-compatible gateway.

## Module descriptions

Code cannot say what a module is for, so `describe` asks the LLM for one sentence per module
(at most 20 words), giving it only the module's most used class names with their roles and the
modules it depends on and is used by. Modules are sent in batches of 10, in parallel, and cached
per request; answers for modules that were not asked or run over 30 words are dropped. Grouped
`(other)` modules get a fixed description without the LLM. About 10–15 s and under a cent per
repo on the first run. Shown in the report's module table and the graph inspector.

## Setup

Requires Python 3.11+, `git` and [`scc`](https://github.com/boyter/scc).

```bash
make setup
```

## Usage

```bash
python -m analyzer <repo_url_or_path> --out out/<name>/ [--stage STAGE] [--rev SHA] [--jobs N]
```

- `--stage` runs one stage only (`clone`, `inventory`, `parse`, `history`, `graph`, `findings`, `judge`, `describe`, `export`); default is all.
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

### Run time (Intel i9, 8 cores; per repo, after the one-time clone)

| | Parse | History | Graph + findings + export | LLM judge | Total |
|---|---:|---:|---:|---:|---:|
| First run | ~18–22 s | ~17 s | ~4 s | ~10–15 s | **~50 s** |
| Rerun, same commit | ~3 s | <1 s | ~4 s | <1 s | **~7 s** |

Parsing runs in a process pool and is cached per git blob SHA (`cache/parse/`). The history pass
splits the commit list (`git rev-list`) into 6 chunks that `git log --no-walk` diffs in parallel,
then folds them newest to oldest exactly as a single pass would; the result is cached per commit
SHA and inventory (`cache/history/`, bump `HISTORY_VERSION` when the history logic changes). The
10 judge calls run in parallel and are cached per request (`cache/llm/`). `make rerun-check`
clears the parse and history caches for its first run, so it compares a cold run with a warm one.

## Stages

| Stage       | Output           | What it does |
|-------------|------------------|--------------|
| `clone`     | `meta.json`      | clones into `repos/<name>`, pins the commit SHA, builds the permalink base |
| `inventory` | `inventory.json` | `scc --by-file` LOC/complexity; drops tests, generated, vendor, build output, assets, docs, CI, exercise templates |
| `parse`     | `parse.json`     | tree-sitter (Java + TypeScript) in parallel, cached per git blob SHA in `cache/parse/` |
| `history`   | `history.json`   | one streamed `git log --numstat` pass up to the analyzed SHA, renames followed |
| `graph`     | `graph.json`     | file/class dependency graph plus module graph with size, churn, hotspot, fan-in/out |
| `findings`  | `findings.json`  | deterministic findings, ranked; top 10 are the headline |
| `judge`     | `findings.json`  | LLM assessment for the 10 headline findings only |
| `describe`  | `graph.json`     | one-sentence LLM description per module, from class names, roles and dependencies |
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
monthly aggregates (code vs test lines, commit size p50/p90, large commits) and AI evidence:
commits attributed to an AI tool in their metadata (`Co-Authored-By`, "Generated with",
agent bot authors) and agent instruction files (`CLAUDE.md`, `AGENTS.md`, `SKILL.md`, …) with
their first commit. Attribution is a lower bound: most AI-assisted commits carry no marker.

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
Angular templates (`templateUrl` files and inline `template`s) are scanned for the element tags,
attribute directives and pipes of the repo's own components, directives and pipes (selectors and
pipe names come from their decorators; compound selectors such as `input[ngModel][jhiX]` must
match fully). This recovers dependencies that imports miss: NgModule apps declare components in
modules (ThingsBoard: 2,431 of 2,598 template usages had no import edge), and standalone apps
often import shared modules or barrels instead of the component itself (Artemis: 1,227). A
template edge links to the HTML line that uses the target (`file` + `line` on the edge).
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

- Overview: the three repositories with their top findings.
- Repository page: ranked findings on the left; selecting one opens its evidence (measured facts,
  LLM assessment, cited lines, GitHub permalinks) and shows it in the graph. Module findings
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
meta.json      {repo, sha, analyzed_at, permalink_base, stats{files, loc, modules, edges}}
graph.json     {schema_version,
                nodes:[{id, module, loc, churn, hotspot, fan_in, fan_out,
                        label, lang, complexity, commits, churn_lines, authors, first_commit,
                        instability, hotspot_raw, start_line, end_line,
                        kind, role, methods, public_methods, fields,
                        cohesion{lcom4, stateful_groups, methods, fields, tcc, narrow_fields,
                                 dependencies, narrow_dependencies, narrow_examples[], groups[]}}],
                edges:[{source, target, weight, line, file?, kinds[]}],
                modules:[{id, lang, files, loc, churn, hotspot, hotspot_raw,
                          fan_in, fan_out, instability, description}],
                module_edges:[{source, target, weight, file_edges}],
                roots:{java, ts}}
findings.json  [{id, rank, type, severity, title, nodes[], evidence{facts, metrics},
                 locations[{file, start_line, end_line, permalink}], llm_assessment,
                 level, score, headline, llm_citations, llm_confidence, llm_model,
                 llm_dropped_citations, llm_unverified_numbers}]
treemap.json   [{module, children:[{file, loc, hotspot, label, churn}], lang, loc, hotspot}]
index.json     [{name, repo, sha, commit_date, stats, findings, high, top[{rank, severity, title}],
                 signals{largest_module_cycle, largest_class_cycle, class_cycles, god_classes,
                         hottest, commits, ai_commits, first_agent_file}}]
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
