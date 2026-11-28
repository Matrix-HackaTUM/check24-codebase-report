# Code quality report: thingsboard/thingsboard

Commit [`43adee4989`](https://github.com/thingsboard/thingsboard/commit/43adee4989940b39fe78d45081d0e75c5be79371) from 2026-11-27 · 9,879 files · 867,627 lines of code · 186 modules · 53,844 dependencies · 5.2% duplicated code (1030 clones) · 4% of public methods documented in the 619 most-used classes (3% overall) · 853 of 927 endpoints declare authorization

Findings come from static analysis and git history and are ranked by severity, size and recent change activity. Only the assessment paragraphs are written by an LLM, from the facts and code lines shown.

## In short

ThingsBoard is a large codebase with 867,627 lines across 9,879 files and 186 modules, primarily TypeScript and Java. Its main structural risk is extensive dependency cycles: changes can ripple across modules and make components harder to modify in isolation. Start with finding #1, the high-severity TypeScript module cycle involving 65 modules; the cheapest cut is one import from shared/components to shared. Since 2025-03-01, the measured signals point toward deterioration rather than improvement: the largest module and class cycles grew, with 11 degradations versus 6 improvements.

Written by gpt-6-luna from the measured facts in this report; 10 numbers and 1 names checked against the facts.

## Fix first

### 1. 65 TypeScript modules in one dependency cycle; cheapest cut: shared/components → shared (1 import)

**HIGH** · Module cycle · score 145.1

- 65 of 75 ts modules form one dependency cycle (485,563 LOC, 99.4% of ts code)
- 76 module pairs import each other in both directions
- cheapest cut: `ts/shared/components` → `ts/shared` has only 1 import, while `ts/shared` → `ts/shared/components` has 166 (other use dependency)
- cheapest cut: `ts/shared/models` → `ts/modules/home/components/widget/config` has only 1 import, while `ts/modules/home/components/widget/config` → `ts/shared/models` has 154 (field dependency)
- cheapest cut: `ts/core` → `ts/modules/home/components/widget/config` has only 1 import, while `ts/modules/home/components/widget/config` → `ts/core` has 106 (field dependency)

> **Assessment (gpt-6-luna):** The evidence points to a highly coupled module architecture: 65 of 75 TypeScript modules are in one dependency cycle, including imports from shared models into home widget configuration. This makes changes harder to isolate and increases the risk of cascading breakage; start by examining the single shared/components → shared edge through EntityConflictDialog’s SharedModule import and replace it with narrower dependencies if feasible.
>
> Checked: 2 cited line ranges exist in the code it was shown; all 2 named classes and members exist; all 2 numbers found in the facts or code.
>
> Cited: `entity-conflict-dialog.component.ts:5-22`, `widget.models.ts:37`

Code: [`entity-conflict-dialog.component.ts:5`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/shared/components/dialog/entity-conflict-dialog/entity-conflict-dialog.component.ts#L5), [`widget.models.ts:37`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/shared/models/widget.models.ts#L37), [`widget.service.ts:29`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/core/http/widget.service.ts#L29) and 2 more

### 2. 56 Java modules in one dependency cycle; cheapest cut: dao.model → dao.sql (1 import)

**HIGH** · Module cycle · score 132.2

- 56 of 102 java modules form one dependency cycle (310,247 LOC, 80.9% of java code)
- 73 module pairs import each other in both directions
- cheapest cut: `java/dao.model` → `java/dao.sql` has only 1 import, while `java/dao.sql` → `java/dao.model` has 330 (other use dependency)
- cheapest cut: `java/service.security` → `java/controller` has only 1 import, while `java/controller` → `java/service.security` has 124 (other use dependency)
- cheapest cut: `java/config` → `java/controller` has only 1 import, while `java/controller` → `java/config` has 91 (other use dependency)

> **Assessment (gpt-6-luna):** This is a broad module-boundary problem: 56 modules participate in one dependency cycle, and the excerpt shows dependencies crossing layers, including `dao.model` importing `dao.sql` and `service.security` importing `controller` [`BaseSqlEntity.java:17`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/dao/src/main/java/org/thingsboard/server/dao/model/BaseSqlEntity.java#L17); [`AccessValidator.java:74`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/service/security/AccessValidator.java#L74). Changes can therefore propagate across otherwise distinct modules and make their dependencies harder to evolve independently. Start by removing the single `dao.model` → `dao.sql` edge, beginning with the `GeneratedId` import in `BaseSqlEntity`, and verify the dependency direction afterward [`BaseSqlEntity.java:17`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/dao/src/main/java/org/thingsboard/server/dao/model/BaseSqlEntity.java#L17).
>
> Checked: 2 cited line ranges exist in the code it was shown; all 8 named classes and members exist; 1 number, found in the facts or code.
>
> Cited: `BaseSqlEntity.java:17`, `AccessValidator.java:74`

Code: [`BaseSqlEntity.java:17`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/dao/src/main/java/org/thingsboard/server/dao/model/BaseSqlEntity.java#L17), [`AccessValidator.java:74`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/service/security/AccessValidator.java#L74), [`WebSocketConfiguration.java:15`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/config/WebSocketConfiguration.java#L15) and 2 more

### 3. 1,041 classes in one dependency cycle; shortest loop core/core.state.ts → AuthEffects → core/core.state.ts

**HIGH** · Class cycle · score 121.3

- 1,041 classes depend on each other in a cycle across 36 modules (249,140 LOC)
- shortest cycle through the most used class: core/core.state.ts → AuthEffects → core/core.state.ts
- most used classes in the cycle: core/core.state.ts (828 dependents), core/utils.ts (687 dependents), models/entity-type.models.ts (373 dependents), WidgetSettingsComponent (365 dependents), EntityId (245 dependents)
- modules involved: `ts/shared/models` (230), `ts/modules/home/components/widget/lib` (210), `ts/shared/components` (148), `ts/core` (116), `ts/modules/home/components/profile` (40), `ts/modules/home/components/(other)` (34)
- 6,678 dependencies inside the cycle: 380 inheritance, 68 interface implementation, 877 injection, 1,420 field, 772 template use, 3,157 other use, 4 type-only

> **Assessment (gpt-6-luna):** The evidence points to a large, tightly coupled dependency cycle, with a direct reciprocal dependency between `core.state.ts` and `AuthEffects`. This makes changes harder to isolate because modifications can propagate through many dependent classes; the excerpt does not establish how much of the wider cycle this pair accounts for. First, move the `AppState` contract out of `core.state.ts` into a dependency-light module and update the imports, then verify whether this breaks the direct cycle.
>
> Checked: 2 cited line ranges exist in the code it was shown; all 4 named classes and members exist; no numbers to check.
>
> Cited: `auth.effects.ts:6-16`, `core.state.ts:20-37`

Code: [`core.state.ts:20`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/core/core.state.ts#L20), [`auth.effects.ts:6`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/core/auth/auth.effects.ts#L6)

### 4. 68 model classes depend on components or services

**HIGH** · Layer violation · score 44.1

- 68 of 378 model classes (18%) depend on components or services, through 191 dependencies
- kind of dependency: 14 inheritance, 13 injection, 68 field, 96 other use
- most affected: models/services.map.ts (49), WidgetContext (26), WidgetSubscriptionContext (9), EntityTableConfig (6), scheduler/scheduler-event-config.models.ts (5)
- most used across the boundary: WidgetSettingsComponent (43), UtilsService (11), UnitService (6), RuleNodeConfigurationComponent (6), TelemetryWebsocketService (5)
- modules: `ts/modules/home/components/widget/lib` (23), `ts/shared/models` (22), `ts/modules/home/models` (11), `ts/core` (2), `ts/modules/home/components/scheduler` (2)

> **Assessment (gpt-6-luna):** The evidence points to a model-to-UI layer violation: model code directly references services and UI components, for example `UnitService` in a widget model and `GenerateDashboardReportComponent` in scheduler configuration [`analogue-gauge.models.ts:11-136`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/widget/lib/analogue-gauge.models.ts#L11-L136); [`scheduler-event-config.models.ts:7-57`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/scheduler/scheduler-event-config.models.ts#L7-L57). This coupling means changing UI components or service APIs can force changes in model code, making those changes harder to isolate. Start by extracting service and component references from the most-affected `services.map.ts` into a UI-layer adapter or registry, leaving models dependent on narrower abstractions.
>
> Checked: 3 cited line ranges exist in the code it was shown; all 4 named classes and members exist; no numbers to check.
>
> Cited: `analogue-gauge.models.ts:11-136`, `scheduler-event-config.models.ts:7-57`, `services.map.ts:33-97`

Code: [`services.map.ts:33`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/models/services.map.ts#L33), [`widget-component.models.ts:92`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/models/widget-component.models.ts#L92), [`widget-api.models.ts:49`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/core/api/widget-api.models.ts#L49) and 9 more

### 5. 28 classes in one dependency cycle; shortest loop ActorSystemContext → CalculatedFieldException → CalculatedFieldCtx → ActorSystemContext

**HIGH** · Class cycle · score 34.5

- 28 classes depend on each other in a cycle across 3 modules (5,999 LOC)
- shortest cycle through the most used class: ActorSystemContext → CalculatedFieldException → CalculatedFieldCtx → ActorSystemContext
- most used classes in the cycle: ActorSystemContext (44 dependents), CalculatedFieldCtx (37 dependents), ArgumentEntry (23 dependents), SingleValueArgumentEntry (15 dependents), BaseCalculatedFieldState (11 dependents)
- modules involved: `java/service.cf` (23), `java/actors` (3), `java/utils` (2)
- 142 dependencies inside the cycle: 8 inheritance, 9 interface implementation, 7 injection, 8 field, 110 other use

> **Assessment (gpt-6-luna):** The evidence points to a cross-module dependency cycle, with the shortest loop explicitly linking actor infrastructure to calculated-field state through an exception (ActorSystemContext → CalculatedFieldException → CalculatedFieldCtx → ActorSystemContext) [`ActorSystemContext.java:39`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/actors/ActorSystemContext.java#L39); [`CalculatedFieldException.java:9-17`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/actors/calculatedField/CalculatedFieldException.java#L9-L17); [`CalculatedFieldCtx.java:15`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/service/cf/ctx/state/CalculatedFieldCtx.java#L15). Changes to these heavily used classes can therefore ripple across modules and make independent changes harder to isolate. First, decouple CalculatedFieldCtx from the concrete ActorSystemContext by introducing a narrower interface for the context operations it needs.
>
> Checked: 3 cited line ranges exist in the code it was shown; all 3 named classes and members exist; no numbers to check.
>
> Cited: `ActorSystemContext.java:39`, `CalculatedFieldException.java:9-17`, `CalculatedFieldCtx.java:15`

Code: [`ActorSystemContext.java:39`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/actors/ActorSystemContext.java#L39), [`CalculatedFieldException.java:9`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/actors/calculatedField/CalculatedFieldException.java#L9), [`CalculatedFieldCtx.java:15`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/service/cf/ctx/state/CalculatedFieldCtx.java#L15)

### 6. 45 service classes depend on the web layer

**HIGH** · Layer violation · score 32.5

- 45 of 1470 service classes (3%) depend on the web layer, through 60 dependencies
- kind of dependency: 2 interface implementation, 5 injection, 5 field, 48 other use
- most affected: TbWebSocketHandler (5), DefaultTbImageService (3), CoapTransportService (3), EdgeMsgConstructorUtils (2), DefaultTbCoreConsumerService (2)
- most used across the boundary: Resource (17), TbResource (15), TbResourceDataCache (7), ImageCacheKey (6), RestAuthenticationDetails (2)
- modules: `java/service.security` (9), `java/dao.(other)` (8), `java/service.(other)` (7), `java/service.queue` (6), `java/service.sync` (5)

> **Assessment (gpt-6-luna):** This indicates a service-to-web layering violation: 45 service classes have 60 dependencies across the boundary, including a service calling `BaseController.toException` directly [`AbstractBulkImportService.java:226`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/service/sync/ie/importing/csv/AbstractBulkImportService.java#L226). Such coupling means web-layer changes can force service changes and makes service behavior harder to evolve independently; first, replace this call with an exception-conversion utility owned by a layer-neutral package.
>
> Checked: 1 cited line range exists in the code it was shown; all 2 named classes and members exist; all 2 numbers found in the facts or code.
>
> Cited: `AbstractBulkImportService.java:226`

Code: [`TbWebSocketHandler.java:378`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/controller/plugin/TbWebSocketHandler.java#L378), [`DefaultTbImageService.java:17`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/service/resource/DefaultTbImageService.java#L17), [`CoapTransportService.java:47`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/common/transport/coap/src/main/java/org/thingsboard/server/transport/coap/CoapTransportService.java#L47) and 9 more

### 7. 39 classes in one dependency cycle; shortest loop BaseEdgeProcessor → EdgeContextComponent → ConverterEdgeProcessor → BaseEdgeProcessor

**HIGH** · Class cycle · score 27.0

- 39 classes depend on each other in a cycle across 1 module (4,585 LOC)
- shortest cycle through the most used class: BaseEdgeProcessor → EdgeContextComponent → ConverterEdgeProcessor → BaseEdgeProcessor
- most used classes in the cycle: BaseEdgeProcessor (43 dependents), EdgeContextComponent (9 dependents), AssetEdgeProcessor (1 dependents), BaseAssetProcessor (1 dependents), AssetProfileEdgeProcessor (1 dependents)
- 64 dependencies inside the cycle: 37 inheritance, 27 injection

> **Assessment (gpt-6-luna):** The evidence points to a tightly coupled class-level dependency cycle: `BaseEdgeProcessor` holds `EdgeContextComponent`, which injects `ConverterEdgeProcessor`, which inherits from `BaseEdgeProcessor` (lines 95, 357, and 22). This makes changes to processor behavior or context dependencies more likely to require coordinated edits across the cycle; a concrete first step is to replace the context’s dependency on the concrete converter with a narrow interface in a stable package.
>
> Checked: 3 cited line ranges exist in the code it was shown; all 3 named classes and members exist; all 2 numbers found in the facts or code.
>
> Cited: `BaseEdgeProcessor.java:95`, `EdgeContextComponent.java:357`, `ConverterEdgeProcessor.java:22`

Code: [`BaseEdgeProcessor.java:71`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/service/edge/rpc/processor/BaseEdgeProcessor.java#L71), [`EdgeContextComponent.java:78`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/service/edge/EdgeContextComponent.java#L78), [`ConverterEdgeProcessor.java:17`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/service/edge/rpc/processor/converter/ConverterEdgeProcessor.java#L17)

### 8. TbDeviceInstallDialogComponent: 3,127 LOC changed 101× in the last year

**HIGH** · Hotspot · score 24.7

- changed in 101 commits in the last 12 months (9,789 lines touched)
- 3,127 lines of code, cyclomatic complexity 248
- 6 authors over its lifetime, used by 2 classes
- part of the 1,041-class dependency cycle through core/core.state.ts
- hotspot #1 of 7,787 files (changes × size)
- most complex of its 129 functions: initFormStep (complexity 21, lines 1312–1366); planEntityStep (complexity 21, lines 2407–2446); resolveVariable (complexity 20, lines 952–990)
- 44 of its 101 changes in the last year were bug fixes (44%, by commit message)
- has no class doc comment; 15 of its 38 public methods are documented (39%, overrides and lifecycle hooks not counted)
- methods share little state: 13% of method pairs use a common field (TCC); 18 of 48 fields are used by at most 2 of 120 methods
- 6 of its 17 injected dependencies serve at most 2 methods: destroyRef only in generateDashboardWithAi; dialogService only in checkConnection; resourcesService only in addDefaultConverters
- usually changes together with DefaultIotHubService (21×), iot-hub/iot-hub-installed-item.models.ts (18×), IotHubApiService (17×)

> **Assessment (gpt-6-luna):** The evidence points to a low-cohesion, oversized dialog that mixes wizard orchestration with template resolution, entity lookup, and package planning [`device-install-dialog.component.ts:941-1016`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/iot-hub/device-install-dialog/device-install-dialog.component.ts#L941-L1016); [`device-install-dialog.component.ts:1503-1597`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/iot-hub/device-install-dialog/device-install-dialog.component.ts#L1503-L1597); [`device-install-dialog.component.ts:1921-2079`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/iot-hub/device-install-dialog/device-install-dialog.component.ts#L1921-L2079). With 101 changes in the past year, 44 classified as bug fixes, and complexity concentrated in several methods, changes are harder to isolate and validate across these responsibilities. First, extract package/entity planning and lookup into a focused service, leaving the component to coordinate the wizard.
>
> Checked: 3 cited line ranges exist in the code it was shown; all 2 numbers found in the facts or code.
>
> Cited: `device-install-dialog.component.ts:941-1016`, `device-install-dialog.component.ts:1503-1597`, `device-install-dialog.component.ts:1921-2079`

Code: [`device-install-dialog.component.ts:368-2616`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/iot-hub/device-install-dialog/device-install-dialog.component.ts#L368-L2616), [`device-install-dialog.component.ts:1312-1366`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/iot-hub/device-install-dialog/device-install-dialog.component.ts#L1312-L1366), [`device-install-dialog.component.ts:2407-2446`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/iot-hub/device-install-dialog/device-install-dialog.component.ts#L2407-L2446) and 1 more

### 9. TbIotHubBrowseComponent: 1,606 LOC changed 62× in the last year

**HIGH** · Hotspot · score 17.5

- changed in 62 commits in the last 12 months (5,419 lines touched)
- 1,606 lines of code, cyclomatic complexity 140
- 5 authors over its lifetime, used by 3 classes
- part of the 1,041-class dependency cycle through core/core.state.ts
- hotspot #2 of 7,787 files (changes × size)
- most complex of its 69 functions: loadItems (complexity 12, lines 684–723)
- 12 of its 62 changes in the last year were bug fixes (19%, by commit message)
- has no class doc comment; 1 of its 56 public methods are documented (2%, overrides and lifecycle hooks not counted)
- methods share little state: 14% of method pairs use a common field (TCC); 24 of 54 fields are used by at most 2 of 66 methods
- 4 of its 6 injected dependencies serve at most 2 methods: route only in ngOnInit; router only in navigateToCreator; translate only in getSubtypeLabel
- usually changes together with TbIotHubHomeComponent (23×), TbIotHubItemDetailDialogComponent (18×), TbIotHubSearchComponent (16×)

> **Assessment (gpt-6-luna):** The evidence points to a low-cohesion browse component combining lifecycle and responsive behavior, filter and pagination logic, and item actions; its 14% TCC and 1,606 LOC reinforce that these responsibilities are weakly unified [`iot-hub-browse.component.ts:220-255`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/iot-hub/iot-hub-browse.component.ts#L220-L255); [`iot-hub-browse.component.ts:289-343`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/iot-hub/iot-hub-browse.component.ts#L289-L343); [`iot-hub-browse.component.ts:547-596`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/iot-hub/iot-hub-browse.component.ts#L547-L596). Because it changes frequently and has substantial bug-fix churn, changes to one concern risk making an already heavily modified component harder to reason about and safely regression-test. First, extract filter and pagination state/operations into a focused unit, then migrate callers incrementally.
>
> Checked: 3 cited line ranges exist in the code it was shown; all 2 numbers found in the facts or code.
>
> Cited: `iot-hub-browse.component.ts:220-255`, `iot-hub-browse.component.ts:289-343`, `iot-hub-browse.component.ts:547-596`

Code: [`iot-hub-browse.component.ts:38-724`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/iot-hub/iot-hub-browse.component.ts#L38-L724), [`iot-hub-browse.component.ts:684-723`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/iot-hub/iot-hub-browse.component.ts#L684-L723)

### 10. DefaultIotHubService: 1,163 LOC changed 76× in the last year

**HIGH** · Hotspot · score 16.8

- changed in 76 commits in the last 12 months (3,446 lines touched)
- 1,163 lines of code, cyclomatic complexity 325
- 6 authors over its lifetime, used by 1 class
- hotspot #3 of 7,787 files (changes × size)
- most complex of its 47 functions: updateItemVersion (complexity 20, lines 424–515); findKeptEntities (complexity 19, lines 862–916); installPlan (complexity 17, lines 1206–1294)
- 23 of its 76 changes in the last year were bug fixes (30%, by commit message)
- methods share little state: 11% of method pairs use a common field (TCC); 13 of 26 fields are used by at most 2 of 37 methods
- 11 of its 24 injected dependencies serve at most 2 methods: accessControlService only in checkEntityGroup; assetProfileService only in setAsDefaultRuleChain; converterService only in findDevicePackageEntity
- usually changes together with TbDeviceInstallDialogComponent (21×), IotHubService (20×), IotHubApiService (17×)

> **Assessment (gpt-6-luna):** The evidence points to a low-cohesion service combining several responsibilities: it handles item installation and updates, kept-entity discovery, deletion, and install-plan execution, while many fields and injected dependencies are used by few methods. Frequent changes, substantial complexity, and a notable share of bug-fix commits make changes harder to isolate and increase regression risk; a concrete first step is to extract the kept-entity and device-package operations into a focused service, then test and migrate those callers.
>
> Checked: 3 cited line ranges exist in the code it was shown; no numbers to check.
>
> Cited: `DefaultIotHubService.java:108-125`, `DefaultIotHubService.java:863-1014`, `DefaultIotHubService.java:1034-1207`

Code: [`DefaultIotHubService.java:108-1353`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/service/iot_hub/DefaultIotHubService.java#L108-L1353), [`DefaultIotHubService.java:424-515`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/service/iot_hub/DefaultIotHubService.java#L424-L515), [`DefaultIotHubService.java:862-916`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/service/iot_hub/DefaultIotHubService.java#L862-L916) and 1 more

## Start here

Where a newcomer should look first, per language. Core modules are used by the most other modules and depend on few themselves (instability ≤ 0.5).

**TypeScript**: 75 modules, 2,244 files, 488,363 lines of code

- Core, used by the most other modules:
  - `ts/core`, used by 62 modules: Provides core application state, utilities, services, models, and actions.
  - `ts/shared/models`, used by 61 modules: Provides shared models for entities, data, security, widgets, and related concepts.
  - `ts/shared/components`, used by 59 modules: Provides reusable shared UI components and services.
  - `ts/shared/pipe`, used by 49 modules: Provides shared UI pipes for formatting, transforming, and displaying values.
- Largest feature modules:
  - `ts/modules/home/components/widget/lib`, 125,506 LOC: Provides reusable widget components and models for styling, data keys, charts, maps, and tables.
  - `ts/modules/home/components/widget/config`, 21,007 LOC: Provides widget configuration interfaces for datasources, data keys, time windows, and widget-specific settings.
  - `ts/modules/home/pages/agent`, 16,047 LOC: Provides agent-related components, services, and utilities, including profile and app wizards, metrics, and event progress.
  - `ts/modules/home/components/rule-node`, 15,706 LOC: Provides configuration interfaces and models for rule nodes, including actions, mappings, relations, and message metadata.
- Most changed in the last year: `ts/modules/home/components/iot-hub` (541 file changes), `ts/modules/home/components/widget/lib` (361 file changes), `ts/shared/models` (206 file changes)
- Strongest connections: `ts/modules/home/components/widget/lib` → `ts/shared/models` (799 imports), `ts/modules/home/components/widget/lib` → `ts/core` (611 imports), `ts/modules/home/components/widget/lib` → `ts/shared/components` (571 imports)

**Java**: 102 modules, 5,524 files, 383,456 lines of code

- Core, used by the most other modules:
  - `java/common.data`, used by 84 modules: Provides shared data models, entity types, constants, and utilities.
  - `java/common.data.id`, used by 82 modules: Defines entity identifiers, ID-related abstractions, and an entity ID factory.
  - `java/common.data.(other)`, used by 79 modules: Smaller folders grouped together because their parent folder has too many to show.
  - `java/org.thingsboard.common`, used by 51 modules: Provides shared utilities, components, and data-related helpers used across ThingsBoard modules.
- Largest feature modules:
  - `java/controller`, 29,867 LOC: Provides web controllers and WebSocket message handling for application entities and operations.
  - `java/dao.sql`, 25,837 LOC: Provides SQL repositories, execution components, and entity mappings.
  - `java/transport`, 23,118 LOC: Provides transport-related clients, contexts, handlers, configuration, and services, including LwM2M and MQTT components.
  - `java/org.thingsboard.rule`, 19,694 LOC: Defines rule nodes, their contexts and configurations, message handling, save requests, and related services.
- Web API: `java/controller` (898 endpoints), `java/org.thingsboard.integration` (16 endpoints), `java/transport` (11 endpoints)
- Most changed in the last year: `java/controller` (336 file changes), `java/service.edge` (262 file changes), `java/service.cf` (203 file changes)
- Strongest connections: `java/controller` → `java/common.data.(other)` (640 imports), `java/service.edge` → `java/common.data.(other)` (601 imports), `java/dao.(other)` → `java/common.data.(other)` (565 imports)

**JavaScript**: 7 modules, 13 files, 1,888 lines of code (dependencies matched by unique class and function names, not by resolving imports)

- Largest feature modules:
  - `javascript/ui-ngx`, 958 LOC: Provides scripts for UI build compression, TBEL mode, icon metadata, type generation, and proxy configuration.
  - `javascript/application`, 382 LOC: Provides the JavaScript AI summary module.
  - `javascript/tools`, 258 LOC: Contains a tool for generating a Yarn software bill of materials.
  - `javascript/msa/web-report`, 212 LOC: Contains installation, SBOM-checking, and Chromium scripts for the web report.
- Most changed in the last year: `javascript/msa/web-report` (7 file changes), `javascript/tools` (2 file changes), `javascript/ui-ngx` (1 file changes)

**Python**: 2 modules, 6 files, 1,672 lines of code (dependencies matched by unique class and function names, not by resolving imports)

- Largest feature modules:
  - `python/license-headers`, 1,499 LOC: Checks Python files for license headers.
  - `python/python`, 173 LOC: Contains YAML checking and MQTT client and telemetry-sending scripts.
- Most changed in the last year: `python/license-headers` (30 file changes)

## Main modules

The 15 largest of 186 modules. Depends on / used by count other modules; instability is depends-on / (depends-on + used-by), 0 = stable core, 1 = leaf. Documented is the share of public methods with a doc comment (overrides and lifecycle hooks not counted).

| Module | What it does | Files | LOC | Depends on | Used by | Instability | Commits (12 mo) | Documented |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `ts/modules/home/components/widget/lib` | Provides reusable widget components and models for styling, data keys, charts, maps, and tables. | 440 | 125,506 | 17 | 17 | 0.50 | 361 | 0% |
| `ts/shared/components` | Provides reusable shared UI components and services. | 182 | 41,881 | 14 | 59 | 0.19 | 186 | 0% |
| `ts/shared/models` | Provides shared models for entities, data, security, widgets, and related concepts. | 260 | 35,891 | 11 | 61 | 0.15 | 206 | 0% |
| `java/controller` | Provides web controllers and WebSocket message handling for application entities and operations. | 107 | 29,867 | 67 | 3 | 0.96 | 336 | 0% |
| `ts/core` | Provides core application state, utilities, services, models, and actions. | 153 | 26,230 | 12 | 62 | 0.16 | 179 | 3% |
| `java/dao.sql` | Provides SQL repositories, execution components, and entity mappings. | 282 | 25,837 | 38 | 17 | 0.69 | 121 | 5% |
| `java/transport` | Provides transport-related clients, contexts, handlers, configuration, and services, including LwM2M and MQTT components. | 265 | 23,118 | 14 | 2 | 0.88 | 114 | 7% |
| `ts/modules/home/components/widget/config` | Provides widget configuration interfaces for datasources, data keys, time windows, and widget-specific settings. | 60 | 21,007 | 11 | 8 | 0.58 | 62 | 0% |
| `java/org.thingsboard.rule` | Defines rule nodes, their contexts and configurations, message handling, save requests, and related services. | 332 | 19,694 | 36 | 18 | 0.67 | 90 | 5% |
| `java/dao.(other)` | Smaller folders grouped together because their parent folder has too many to show. | 254 | 18,096 | 38 | 40 | 0.49 | 145 | 5% |
| `java/service.(other)` | Smaller folders grouped together because their parent folder has too many to show. | 164 | 16,180 | 64 | 25 | 0.72 | 71 | 8% |
| `ts/modules/home/pages/agent` | Provides agent-related components, services, and utilities, including profile and app wizards, metrics, and event progress. | 77 | 16,047 | 18 | 4 | 0.82 | 28 | 1% |
| `ts/modules/home/components/rule-node` | Provides configuration interfaces and models for rule nodes, including actions, mappings, relations, and message metadata. | 117 | 15,706 | 10 | 3 | 0.77 | 108 | 0% |
| `java/org.thingsboard.integration` | Defines integration messages, metadata, callbacks, and context, with web and service components. | 222 | 14,259 | 19 | 7 | 0.73 | 48 | 5% |
| `java/report` | Provides report data services, report components, chart utilities, and rendering support. | 112 | 14,180 | 13 | 3 | 0.81 | 6 | 1% |

Module descriptions are written by an LLM from class names, roles and dependencies only.

## Change activity

Monthly averages for the 24 months before 2025-03-01 and the 21 months since. Details and drift analysis on the bonus page.

| | Before | Since |
|---|---:|---:|
| Commits per month | 264 | 222 |
| Code lines added per month | 24,202 | 30,450 |
| Test lines added per month | 5,730 | 11,544 |
| Commit size, 90th percentile (lines) | 330 | 265 |
| Commits over 1,000 lines per month | 5.8 | 3.0 |

78 of 20,490 commits name an AI tool in their metadata (claude 78). That is a lower bound: most AI-assisted commits carry no marker.
Agent instruction files: 1, the first (`ui-ngx/CLAUDE.md`) added 2026-03-21.

## Before and after 2025-03-01

Same analysis on `441940c` (2025-02-28) and `43adee4` (2026-11-27): 504,442 → 875,379 lines of code, 140 → 186 modules, 30,526 → 53,844 dependencies. Signals, not proof; code is described as changed since the cutoff, never as written by AI.

| Change | Measured | Against the pull requests' goals |
|---|---|---|
| `ts/modules/home/components/widget/lib` grew from 99,236 to 125,506 LOC (+26%) | Neutral | **Improvement**: The growth accompanies concrete chart-widget enhancements: synchronized time-window updates on zoom and dynamic Y-axis limits. Although the library also grew in file count, module usage, and dependencies, these changes look like a sensible expansion of its capabilities rather than a warning sign. ([#15886](https://github.com/thingsboard/thingsboard/pull/15886), [#15624](https://github.com/thingsboard/thingsboard/pull/15624), [#14488](https://github.com/thingsboard/thingsboard/pull/14488)) |
| `ts/shared/models` grew from 17,761 to 35,891 LOC (+102%) | Neutral | **Unclear**: The model layer grew substantially, but its use also expanded from 42 to 61 modules, so the size increase alone does not establish degradation. PR #14225 names a calculated-field feature goal, while the available descriptions provide too little detail to connect the other changes to the overall growth or judge its effects. ([#16844](https://github.com/thingsboard/thingsboard/pull/16844), [#14225](https://github.com/thingsboard/thingsboard/pull/14225), [#14074](https://github.com/thingsboard/thingsboard/pull/14074)) |
| New module `ts/modules/home/pages/agent`: 16,047 LOC since the cutoff | Neutral |  |
| New module `java/org.thingsboard.integration`: 14,259 LOC since the cutoff | Neutral |  |
| `java/report` grew from 24 to 14,180 LOC | Neutral |  |
| `java/controller` grew from 16,533 to 29,867 LOC (+81%) | Neutral |  |
| New dependency `java/report` → `java/common.data.report` (259 imports) | Neutral | **Unclear**: The 259 new imports indicate substantial coupling from java/report to java/common.data.report, but the stated report-template styling changes do not explain whether that dependency is appropriately placed. The available facts are insufficient to judge the architectural effect. ([#16287](https://github.com/thingsboard/thingsboard/pull/16287)) |
| New dependency `java/service.agent` → `java/common.data.agent` (173 imports) | Neutral | **Unclear**: The change adds 173 imports from java/service.agent to java/common.data.agent, but the measured count alone does not show whether this dependency direction supports the architecture. No pull requests were found for these files to provide goals or rationale. |
| New dependency `ts/modules/home/pages/agent` → `ts/shared/models` (152 imports) | Neutral |  |
| New dependency `java/dao.agent` → `java/common.data.agent` (140 imports) | Neutral |  |
| New dependency `java/org.thingsboard.integration` → `java/common.data.(other)` (126 imports) | Neutral |  |
| New dependency `ts/modules/home/pages/agent` → `ts/core` (116 imports) | Neutral |  |
| Dependency `java/service.install` → `java/common.data.device` removed (11 imports) | Improvement |  |
| Dependency `java/service.install` → `java/common.data.query` removed (8 imports) | Improvement |  |
| Dependency `java/dao.(other)` → `java/service.(other)` removed (4 imports) | Improvement |  |
| Largest module cycle: 46 → 65 modules | Degradation | **Degradation**: The largest module cycle grew from 46 to 65 modules and now includes additional IoT Hub and home-component modules, a warning sign of increased coupling. PRs #16773 and #16753 describe IoT Hub behavior fixes, but their stated goals do not explain or justify the broader cycle. ([#16773](https://github.com/thingsboard/thingsboard/pull/16773), [#16756](https://github.com/thingsboard/thingsboard/pull/16756), [#16753](https://github.com/thingsboard/thingsboard/pull/16753)) |
| Largest class cycle: 528 → 1,041 classes | Degradation | **Degradation**: The largest strongly connected set more than doubled, from 528 to 1,041 classes, indicating a substantially larger class cycle. This is a warning sign for architectural coupling, though the evidence does not establish its cause or impact. |
| TbDeviceInstallDialogComponent: new file, now hotspot #1 | Degradation | **Degradation**: The new component’s 3,127 LOC and 101 commits make it a concentration and churn warning. PR #16753 fixes empty optional fields and PR #16773 removes a misleading converter update flow, but those useful goals do not establish why the functionality belongs in such a large component. ([#16773](https://github.com/thingsboard/thingsboard/pull/16773), [#16756](https://github.com/thingsboard/thingsboard/pull/16756), [#16753](https://github.com/thingsboard/thingsboard/pull/16753)) |
| TbIotHubBrowseComponent: new file, now hotspot #2 | Degradation | **Unclear**: The new component’s 1,606 LOC across 62 commits makes it a substantial hotspot, but the evidence does not show whether that complexity is warranted or harmful. PR #16255 removes IoT Hub Dashboard items, but its stated goal does not establish whether the new browse component supports that change or conflicts with it. ([#16276](https://github.com/thingsboard/thingsboard/pull/16276), [#16267](https://github.com/thingsboard/thingsboard/pull/16267), [#16255](https://github.com/thingsboard/thingsboard/pull/16255)) |
| DefaultIotHubService: new file, now hotspot #3 | Degradation |  |
| TbIotHubHomeComponent: new file, now hotspot #4 | Degradation |  |
| TbIotHubItemDetailDialogComponent: new file, now hotspot #7 | Degradation |  |
| DefaultSolutionService: new file, now hotspot #9 | Degradation |  |
| license-headers/check_license_headers.py: new file, now hotspot #11 | Degradation |  |
| TbIotHubInstallDialogComponent: new file, now hotspot #14 | Degradation |  |
| Commits per month: 264 → 222 | Neutral |  |
| Code lines added per month: 24,202 → 30,450 | Neutral |  |
| Commit size, 90th percentile (lines): 330 → 265 | Improvement |  |
| Commits over 1,000 lines per month: 5.8 → 3.0 | Improvement |  |
| Test lines added per code line: 0.24 → 0.38 | Improvement |  |
| Commits naming an AI tool: 0.0% → 1.7% | Neutral |  |
| Commits that fix bugs (by message): 25.0% → 31.9% | Degradation |  |
| 104 of the 392 largest files (≥ 434 LOC) were created after 2025-03-01 | Neutral |  |
| Duplicated code: 5.8% → 5.2% | Neutral |  |
| Documented public methods in the most-used classes: 2.1% → 3.8% | Neutral |  |
| Endpoints with no declared authorization: 1.6% → 1.6% | Neutral |  |

## More findings

101 × Class cycle, 15 × Duplication, 9 × Endpoint authorization, 34 × God class, 17 × Hotspot, 2 × Layer violation, 1 × Module cycle.

| # | Severity | Type | Finding | Where |
|---|---|---|---|---|
| 11 | HIGH | Module cycle | 14 Java modules in one dependency cycle; cheapest cut: common.data.id → common.data.(other) (1 import) | [`EntityIdFactory.java:7`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/common/data/src/main/java/org/thingsboard/server/common/data/id/EntityIdFactory.java#L7) |
| 12 | HIGH | Hotspot | TbIotHubHomeComponent: 1,412 LOC changed 52× in the last year | [`iot-hub-home.component.ts:55-555`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/pages/iot-hub/iot-hub-home.component.ts#L55-L555) |
| 13 | HIGH | Hotspot | DashboardPageComponent: 2,474 LOC changed 28× in the last year | [`dashboard-page.component.ts:154-1986`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/dashboard-page/dashboard-page.component.ts#L154-L1986) |
| 14 | HIGH | Hotspot | RestClient: 5,799 LOC changed 12× in the last year | [`RestClient.java:304-6563`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/rest-client/src/main/java/org/thingsboard/rest/client/RestClient.java#L304-L6563) |
| 15 | HIGH | Hotspot | TbIotHubItemDetailDialogComponent: 1,170 LOC changed 57× in the last year | [`iot-hub-item-detail-dialog.component.ts:40-324`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/iot-hub/iot-hub-item-detail-dialog.component.ts#L40-L324) |
| 16 | HIGH | Class cycle | 57 classes in one dependency cycle; shortest loop TenantId → EntityId → TenantId | [`TenantId.java:16`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/common/data/src/main/java/org/thingsboard/server/common/data/id/TenantId.java#L16) |
| 17 | HIGH | God class | BaseController: 90 dependents, 1,496 LOC, changed 13× in the last year | [`BaseController.java:311-1776`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/controller/BaseController.java#L311-L1776) |
| 18 | MEDIUM | Hotspot | SwaggerConfiguration: 1,068 LOC changed 57× in the last year | [`SwaggerConfiguration.java:88-1321`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/config/SwaggerConfiguration.java#L88-L1321) |
| 19 | MEDIUM | Class cycle | 9 classes in one dependency cycle; shortest loop DefaultActorService → AppActor → DefaultActorService | [`DefaultActorService.java:20`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/actors/service/DefaultActorService.java#L20) |
| 20 | MEDIUM | Class cycle | 11 classes in one dependency cycle; shortest loop MqttTransportHandler → SparkplugNodeSessionHandler → MqttTransportHandler | [`MqttTransportHandler.java:98`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/common/transport/mqtt/src/main/java/org/thingsboard/server/transport/mqtt/MqttTransportHandler.java#L98) |
| 21 | MEDIUM | Hotspot | DefaultSolutionService: 1,935 LOC changed 29× in the last year | [`DefaultSolutionService.java:190-2221`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/service/solutions/DefaultSolutionService.java#L190-L2221) |
| 22 | HIGH | Class cycle | 25 classes in one dependency cycle; shortest loop TransportType → TransportHealthChecker → TransportType | [`TransportType.java:7`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/monitoring/src/main/java/org/thingsboard/monitoring/config/transport/TransportType.java#L7) |
| 23 | HIGH | Class cycle | 46 classes in one dependency cycle; shortest loop TenantRepo → EntityData → TenantRepo | [`TenantRepo.java:40`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/common/edqs/src/main/java/org/thingsboard/server/edqs/repo/TenantRepo.java#L40) |
| 24 | MEDIUM | Hotspot | RuleChainPageComponent: 2,913 LOC changed 17× in the last year | [`rulechain-page.component.ts:104-1979`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/pages/rulechain/rulechain-page.component.ts#L104-L1979) |
| 25 | MEDIUM | Hotspot | license-headers/check_license_headers.py: 1,499 LOC changed 30× in the last year | [`check_license_headers.py:1-1839`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/tools/src/main/python/license-headers/check_license_headers.py#L1-L1839) |
| 26 | MEDIUM | God class | services/menu.models.ts: 65 dependents, 2,562 LOC, changed 17× in the last year | [`menu.models.ts:1-2585`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/core/services/menu.models.ts#L1-L2585) |
| 27 | MEDIUM | Hotspot | DashboardWidgetSelectComponent: 1,916 LOC changed 22× in the last year | [`dashboard-widget-select.component.ts:95-946`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/dashboard-page/dashboard-widget-select.component.ts#L95-L946) |
| 28 | HIGH | God class | ModelConstants: 202 dependents, 817 LOC, changed 11× in the last year | [`ModelConstants.java:15-1172`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/dao/src/main/java/org/thingsboard/server/dao/model/ModelConstants.java#L15-L1172) |
| 29 | MEDIUM | Class cycle | 4 classes in one dependency cycle through HomeComponentsModule | [`home-components.module.ts:223`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/home-components.module.ts#L223) |
| 30 | MEDIUM | Hotspot | TbIotHubInstallDialogComponent: 681 LOC changed 44× in the last year | [`iot-hub-install-dialog.component.ts:74-415`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/iot-hub/iot-hub-install-dialog.component.ts#L74-L415) |

159 more in `findings.json`.

## LLM usage for this analysis

Model `gpt-6-luna` through the CHECK24 hackathon LLM gateway, which also prices the requests. Everything else above is computed without an LLM.

| Step | Requests | Input tokens | Output tokens (reasoning) | Cost |
|---|---:|---:|---:|---:|
| Finding assessments (medium and high) | 137 | 184,337 | 65,348 (38,073) | $0.0655 |
| Module descriptions | 19 | 24,791 | 9,638 (4,791) | $0.0095 |
| Before/after verdicts | 8 | 3,630 | 2,140 (1,537) | $0.0017 |
| Executive summary | 1 | 1,163 | 353 (222) | $0.0004 |
| Total | 165 | 213,921 | 77,479 (44,623) | $0.0770 |

Answers are cached per request, so rerunning the same commit makes no new calls.

## How this was produced

- Inventory: `scc` per file; tests, generated code, vendored and build output, assets and docs excluded.
- Dependencies: TypeScript and Java imports parsed with tree-sitter and resolved to files; JavaScript, Python matched by unique class and function names.
- LLM text: an assessment per medium or high finding (its facts and at most 60 code lines), the summary in In short (measured facts only) and one sentence per module (class names, roles and dependencies only).
- History: one `git log --numstat` pass, renames followed.
- Score: severity weight × (1 + ln(1 + LOC/1000)) × (1 + ln(1 + recent commits/10)); the top 10 holds only high or medium findings, at most 2 module cycles, 2 layer violations and 3 of each other type.
- Every number in an assessment is checked against the facts and code lines the model was given; any that are not found are listed under the assessment. Cited lines are checked the same way.
- Rerunning on the same commit gives the same report.
