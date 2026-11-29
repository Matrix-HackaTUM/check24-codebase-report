# Web app and data contract

How the static site is built and what it shows, and the JSON files it reads. The analysis that
produces them is described in [analysis.md](analysis.md).

## Frontend

Static site in `web/` (Vite + React, Cytoscape.js with the fcose layout, 3d-force-graph for the 3D
view, ECharts treemap). It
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
- 3D: the module graph in three dimensions (drag to rotate, scroll to zoom, click a module to open
  its classes). Without a finding, modules are colored by changes × size; with one, only its
  modules are shown, the cheapest cuts in red. Modules without dependencies are left out. The
  layout is computed up front with a fixed number of steps and a seeded random source, so it is the
  same on every load. Loaded on demand, so the rest of the site does not pay for it.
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
