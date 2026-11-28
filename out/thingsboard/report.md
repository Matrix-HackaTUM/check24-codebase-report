# Code quality report: thingsboard/thingsboard

Commit [`43adee4989`](https://github.com/thingsboard/thingsboard/commit/43adee4989940b39fe78d45081d0e75c5be79371) from 2026-11-27 · 9,883 files · 882,860 lines of code · 177 modules · 53,843 dependencies

Findings come from static analysis and git history and are ranked by severity, size and recent change activity. Only the assessment paragraphs are written by an LLM, from the facts and code lines shown.

## Fix first

### 1. 56 Java modules in one dependency cycle; cheapest cut: dao.model → dao.sql (1 import)

**HIGH** · Module cycle · score 132.2

- 56 of 102 java modules form one dependency cycle (310,247 LOC, 80.9% of java code)
- 73 module pairs import each other in both directions
- cheapest cut: java/dao.model → java/dao.sql has only 1 import, while java/dao.sql → java/dao.model has 330 (other use dependency)
- cheapest cut: java/service.security → java/controller has only 1 import, while java/controller → java/service.security has 124 (other use dependency)
- cheapest cut: java/config → java/controller has only 1 import, while java/controller → java/config has 91 (other use dependency)

> **Assessment (gpt-6-luna):** This is a broad module-boundary problem: 56 modules participate in one dependency cycle, and the excerpt shows dependencies crossing layers, including `dao.model` importing `dao.sql` and `service.security` importing `controller` (dao/src/main/java/org/thingsboard/server/dao/model/BaseSqlEntity.java:17; application/src/main/java/org/thingsboard/server/service/security/AccessValidator.java:74). Changes can therefore propagate across otherwise distinct modules and make their dependencies harder to evolve independently. Start by removing the single `dao.model` → `dao.sql` edge, beginning with the `GeneratedId` import in `BaseSqlEntity`, and verify the dependency direction afterward (dao/src/main/java/org/thingsboard/server/dao/model/BaseSqlEntity.java:17).
>
> Cited: `BaseSqlEntity.java:17`, `AccessValidator.java:74`

Code: [`BaseSqlEntity.java:17`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/dao/src/main/java/org/thingsboard/server/dao/model/BaseSqlEntity.java#L17), [`AccessValidator.java:74`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/service/security/AccessValidator.java#L74), [`WebSocketConfiguration.java:15`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/config/WebSocketConfiguration.java#L15) and 2 more

### 2. 65 TypeScript modules in one dependency cycle; cheapest cut: shared/components → shared (1 import)

**HIGH** · Module cycle · score 129.3

- 65 of 75 ts modules form one dependency cycle (327,740 LOC, 99.2% of ts code)
- 76 module pairs import each other in both directions
- cheapest cut: ts/shared/components → ts/shared has only 1 import, while ts/shared → ts/shared/components has 166 (other use dependency)
- cheapest cut: ts/shared/models → ts/modules/home/components/widget/config has only 1 import, while ts/modules/home/components/widget/config → ts/shared/models has 154 (field dependency)
- cheapest cut: ts/core → ts/modules/home/components/widget/config has only 1 import, while ts/modules/home/components/widget/config → ts/core has 106 (field dependency)

> **Assessment (gpt-6-luna):** The evidence points to a broad module-boundary cycle, with shared code depending on home/widget configuration and shared components importing the shared module; this makes changes to either area harder to isolate and increases the risk of cascading impact. Start by examining the reported cheapest cut, the shared-components dependency on SharedModule, and replace it with a narrower dependency or move the needed declarations to a lower-level module. The excerpt shows this dependency in the entity-conflict dialog and a shared model’s dependency on widget configuration.
>
> Cited: `entity-conflict-dialog.component.ts:5-22`, `widget.models.ts:37`

Code: [`entity-conflict-dialog.component.ts:5`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/shared/components/dialog/entity-conflict-dialog/entity-conflict-dialog.component.ts#L5), [`widget.models.ts:37`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/shared/models/widget.models.ts#L37), [`widget.service.ts:29`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/core/http/widget.service.ts#L29) and 2 more

### 3. 1,041 classes in one dependency cycle; shortest loop core/core.state.ts → AuthEffects → core/core.state.ts

**HIGH** · Class cycle · score 111.4

- 1,041 classes depend on each other in a cycle across 36 modules (192,977 LOC)
- shortest cycle through the most used class: core/core.state.ts → AuthEffects → core/core.state.ts
- most used classes in the cycle: core/core.state.ts (828 dependents), core/utils.ts (687 dependents), models/entity-type.models.ts (373 dependents), WidgetSettingsComponent (365 dependents), EntityId (245 dependents)
- modules involved: ts/shared/models (230), ts/modules/home/components/widget/lib (210), ts/shared/components (148), ts/core (116), ts/modules/home/components/profile (40), ts/modules/home/components/(other) (34)
- 6,678 dependencies inside the cycle: 380 inheritance, 68 interface implementation, 877 injection, 1,420 field, 772 template use, 3,157 other use, 4 type-only

> **Assessment (gpt-6-luna):** The evidence points to a reciprocal dependency between `core.state.ts` and `AuthEffects`, within a much larger cycle spanning 36 modules. This makes changes to shared state or authentication more likely to affect a broad, tightly coupled codebase; the excerpt does not show enough to assess the wider cycle’s structure. First, break the direct cycle by moving the `AppState` contract out of `core.state.ts` into a dependency-neutral module, then have `AuthEffects` depend on that contract instead of the core state module.
>
> Cited: `auth.effects.ts:6-16`, `core.state.ts:20-37`

Code: [`core.state.ts:20`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/core/core.state.ts#L20), [`auth.effects.ts:6`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/core/auth/auth.effects.ts#L6)

### 4. 68 model classes depend on components or services

**HIGH** · Layer violation · score 44.1

- 68 of 378 model classes (18%) depend on components or services, through 191 dependencies
- kind of dependency: 14 inheritance, 13 injection, 68 field, 96 other use
- most affected: models/services.map.ts (49), WidgetContext (26), WidgetSubscriptionContext (9), EntityTableConfig (6), scheduler/scheduler-event-config.models.ts (5)
- most used across the boundary: WidgetSettingsComponent (43), UtilsService (11), UnitService (6), RuleNodeConfigurationComponent (6), TelemetryWebsocketService (5)
- modules: ts/modules/home/components/widget/lib (23), ts/shared/models (22), ts/modules/home/models (11), ts/core (2), ts/modules/home/components/scheduler (2)

> **Assessment (gpt-6-luna):** The evidence points to a model-to-UI layer violation: model code directly references services and UI components, for example `UnitService` in a widget model and `GenerateDashboardReportComponent` in scheduler configuration (ui-ngx/src/app/modules/home/components/widget/lib/analogue-gauge.models.ts:11-136; ui-ngx/src/app/modules/home/components/scheduler/scheduler-event-config.models.ts:7-57). This coupling means changing UI components or service APIs can force changes in model code, making those changes harder to isolate. Start by extracting service and component references from the most-affected `services.map.ts` into a UI-layer adapter or registry, leaving models dependent on narrower abstractions.
>
> Cited: `analogue-gauge.models.ts:11-136`, `scheduler-event-config.models.ts:7-57`, `services.map.ts:33-97`

Code: [`services.map.ts:33`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/models/services.map.ts#L33), [`widget-component.models.ts:92`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/models/widget-component.models.ts#L92), [`widget-api.models.ts:49`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/core/api/widget-api.models.ts#L49) and 9 more

### 5. 28 classes in one dependency cycle; shortest loop ActorSystemContext → CalculatedFieldException → CalculatedFieldCtx → ActorSystemContext

**HIGH** · Class cycle · score 34.5

- 28 classes depend on each other in a cycle across 3 modules (5,999 LOC)
- shortest cycle through the most used class: ActorSystemContext → CalculatedFieldException → CalculatedFieldCtx → ActorSystemContext
- most used classes in the cycle: ActorSystemContext (44 dependents), CalculatedFieldCtx (37 dependents), ArgumentEntry (23 dependents), SingleValueArgumentEntry (15 dependents), BaseCalculatedFieldState (11 dependents)
- modules involved: java/service.cf (23), java/actors (3), java/utils (2)
- 142 dependencies inside the cycle: 8 inheritance, 9 interface implementation, 7 injection, 8 field, 110 other use

> **Assessment (gpt-6-luna):** The evidence points to a cross-module dependency cycle, with the shortest loop explicitly linking actor infrastructure to calculated-field state through an exception (ActorSystemContext → CalculatedFieldException → CalculatedFieldCtx → ActorSystemContext) (application/src/main/java/org/thingsboard/server/actors/ActorSystemContext.java:39-39; application/src/main/java/org/thingsboard/server/actors/calculatedField/CalculatedFieldException.java:9-17; application/src/main/java/org/thingsboard/server/service/cf/ctx/state/CalculatedFieldCtx.java:15-15). Changes to these heavily used classes can therefore ripple across modules and make independent changes harder to isolate. First, decouple CalculatedFieldCtx from the concrete ActorSystemContext by introducing a narrower interface for the context operations it needs.
>
> Cited: `ActorSystemContext.java:39`, `CalculatedFieldException.java:9-17`, `CalculatedFieldCtx.java:15`

Code: [`ActorSystemContext.java:39`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/actors/ActorSystemContext.java#L39), [`CalculatedFieldException.java:9`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/actors/calculatedField/CalculatedFieldException.java#L9), [`CalculatedFieldCtx.java:15`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/service/cf/ctx/state/CalculatedFieldCtx.java#L15)

### 6. 45 service classes depend on the web layer

**HIGH** · Layer violation · score 32.5

- 45 of 1470 service classes (3%) depend on the web layer, through 60 dependencies
- kind of dependency: 2 interface implementation, 5 injection, 5 field, 48 other use
- most affected: TbWebSocketHandler (5), DefaultTbImageService (3), CoapTransportService (3), EdgeMsgConstructorUtils (2), DefaultTbCoreConsumerService (2)
- most used across the boundary: Resource (17), TbResource (15), TbResourceDataCache (7), ImageCacheKey (6), RestAuthenticationDetails (2)
- modules: java/service.security (9), java/dao.(other) (8), java/service.(other) (7), java/service.queue (6), java/service.sync (5)

> **Assessment (gpt-6-luna):** This indicates a service-to-web layering violation: 45 service classes have 60 dependencies across the boundary, including a service calling `BaseController.toException` directly (application/src/main/java/org/thingsboard/server/service/sync/ie/importing/csv/AbstractBulkImportService.java:226). Such coupling means web-layer changes can force service changes and makes service behavior harder to evolve independently; first, replace this call with an exception-conversion utility owned by a layer-neutral package.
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
> Cited: `BaseEdgeProcessor.java:95`, `EdgeContextComponent.java:357`, `ConverterEdgeProcessor.java:22`

Code: [`BaseEdgeProcessor.java:71`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/service/edge/rpc/processor/BaseEdgeProcessor.java#L71), [`EdgeContextComponent.java:78`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/service/edge/EdgeContextComponent.java#L78), [`ConverterEdgeProcessor.java:17`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/service/edge/rpc/processor/converter/ConverterEdgeProcessor.java#L17)

### 8. TbDeviceInstallDialogComponent: 2,369 LOC changed 95× in the last year

**HIGH** · Hotspot · score 22.3

- changed in 95 commits in the last 12 months (6,696 lines touched)
- 2,369 lines of code, cyclomatic complexity 248
- 6 authors over its lifetime, used by 2 classes
- part of the 1,041-class dependency cycle through core/core.state.ts
- hotspot #1 of 7,768 files (changes × size)
- methods share little state: 13% of method pairs use a common field (TCC); 18 of 48 fields are used by at most 2 of 120 methods
- 6 of its 17 injected dependencies serve at most 2 methods: destroyRef only in generateDashboardWithAi; dialogService only in checkConnection; resourcesService only in addDefaultConverters
- usually changes together with DefaultIotHubService (21×), iot-hub/iot-hub-installed-item.models.ts (18×), IotHubApiService (17×)

> **Assessment (gpt-6-luna):** The evidence points to a low-cohesion hotspot: this component combines wizard navigation with package planning and entity-resolution logic, while methods share little state. Because it changes frequently and has high complexity, unrelated changes are harder to isolate and regression-test; first, extract package planning and entity matching into a focused service, leaving wizard flow in the component.
>
> Cited: `device-install-dialog.component.ts:623-674`, `device-install-dialog.component.ts:1541-1670`, `device-install-dialog.component.ts:2358-2533`

Code: [`device-install-dialog.component.ts:368-2616`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/iot-hub/device-install-dialog/device-install-dialog.component.ts#L368-L2616)

### 9. DefaultIotHubService: 1,163 LOC changed 76× in the last year

**HIGH** · Hotspot · score 16.8

- changed in 76 commits in the last 12 months (3,446 lines touched)
- 1,163 lines of code, cyclomatic complexity 325
- 6 authors over its lifetime, used by 1 class
- hotspot #2 of 7,768 files (changes × size)
- methods share little state: 11% of method pairs use a common field (TCC); 13 of 26 fields are used by at most 2 of 37 methods
- 11 of its 24 injected dependencies serve at most 2 methods: accessControlService only in checkEntityGroup; assetProfileService only in setAsDefaultRuleChain; converterService only in findDevicePackageEntity
- usually changes together with TbDeviceInstallDialogComponent (21×), IotHubService (20×), IotHubApiService (17×)

> **Assessment (gpt-6-luna):** The evidence points to a low-cohesion service combining installation and update flows, device-package lifecycle operations, and install-plan orchestration; the sparse shared-field use and rarely used dependencies reinforce that these responsibilities are not strongly cohesive (application/src/main/java/org/thingsboard/server/service/iot_hub/DefaultIotHubService.java:162-407; application/src/main/java/org/thingsboard/server/service/iot_hub/DefaultIotHubService.java:863-1034). With high churn and complexity concentrated in this class, changes to one responsibility are harder to isolate and more likely to create regressions in others. First, extract install-plan resolution, execution, and rollback into a focused service (application/src/main/java/org/thingsboard/server/service/iot_hub/DefaultIotHubService.java:1089-1345).
>
> Cited: `DefaultIotHubService.java:162-407`, `DefaultIotHubService.java:863-1034`, `DefaultIotHubService.java:1089-1345`

Code: [`DefaultIotHubService.java:108-1353`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/service/iot_hub/DefaultIotHubService.java#L108-L1353)

### 10. RestClient: 5,799 LOC changed 12× in the last year

**HIGH** · Hotspot · score 15.6

- changed in 12 commits in the last 12 months (303 lines touched)
- 5,799 lines of code, cyclomatic complexity 845
- 30 authors over its lifetime, used by 3 classes
- hotspot #3 of 7,768 files (changes × size)
- methods share little state: 92% of method pairs use a common field (TCC); 8 of 11 fields are used by at most 2 of 572 methods
- 1 of its 2 injected dependencies serve at most 2 methods: loginRestTemplate only in doLogin, refreshToken
- usually changes together with EdgeController (12×), DeviceController (8×), BaseController (5×)

> **Assessment (gpt-6-luna):** The evidence points to an oversized REST facade spanning many API domains, with high change activity and complexity despite most fields being used by few methods. This makes changes harder to isolate and increases the risk of regressions across unrelated operations; the first step is to group methods by domain and extract one cohesive domain-specific client. The excerpt shows the single class declaration and methods from distinct domains, but does not show their implementations, so the precise extraction boundaries are uncertain.
>
> Cited: `RestClient.java:304-315`, `RestClient.java:617`, `RestClient.java:6386`

Code: [`RestClient.java:304-6563`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/rest-client/src/main/java/org/thingsboard/rest/client/RestClient.java#L304-L6563)

## Main modules

The 15 largest of 177 modules. Depends on / used by count other modules; instability is depends-on / (depends-on + used-by), 0 = stable core, 1 = leaf.

| Module | What it does | Files | LOC | Depends on | Used by | Instability | Commits (12 mo) |
|---|---|---:|---:|---:|---:|---:|---:|
| `ts/modules/home/components/widget/lib` | Provides shared widget-library components and models for visual settings, data keys, charts, maps, and tables. | 440 | 77,592 | 17 | 17 | 0.50 | 225 |
| `ts/shared/models` | Provides shared models for entities, security, pagination, telemetry, and widget settings. | 260 | 35,891 | 11 | 61 | 0.15 | 206 |
| `java/controller` | Provides web controllers and WebSocket message handling for application entities and operations. | 107 | 29,867 | 67 | 3 | 0.96 | 336 |
| `ts/shared/components` | Provides reusable UI components, dialogs, and related services for shared interfaces. | 182 | 27,966 | 14 | 59 | 0.19 | 125 |
| `ts/core` | Provides core application services, models, utilities, and state used by shared components and home modules. | 153 | 26,230 | 12 | 62 | 0.16 | 179 |
| `java/dao.sql` | Provides SQL repositories, execution components, and entity mappings. | 282 | 25,837 | 38 | 17 | 0.69 | 121 |
| `java/transport` | Provides transport components and services for LwM2M and MQTT device communication. | 265 | 23,118 | 14 | 2 | 0.88 | 114 |
| `java/org.thingsboard.rule` | Defines rule nodes, their contexts and configurations, message handling, save requests, and related services. | 332 | 19,694 | 36 | 18 | 0.67 | 90 |
| `java/dao.(other)` | Smaller folders grouped together because their parent folder has too many to show. | 254 | 18,096 | 38 | 40 | 0.49 | 145 |
| `java/service.(other)` | Smaller folders grouped together because their parent folder has too many to show. | 164 | 16,180 | 64 | 25 | 0.72 | 71 |
| `java/org.thingsboard.integration` | Defines integration messages, metadata, callbacks, and context, with web and service components. | 222 | 14,259 | 19 | 7 | 0.73 | 48 |
| `java/report` | Provides report data services, report components, chart utilities, and rendering support. | 112 | 14,180 | 13 | 3 | 0.81 | 6 |
| `java/service.edge` | Provides edge processing, event fetching, session management, and RPC services. | 164 | 14,087 | 48 | 5 | 0.91 | 262 |
| `java/dao.model` | Defines domain entities and related model types. | 174 | 11,383 | 23 | 14 | 0.62 | 60 |
| `java/queue` | Provides queue messages, producers, consumers, topics, partitioning, and related components and services. | 159 | 10,896 | 9 | 34 | 0.21 | 40 |

Module descriptions are written by an LLM from class names, roles and dependencies only.

## Change activity

Monthly averages for the 24 months before 2025-03-01 and the 21 months since. Details and drift analysis on the bonus page.

| | Before | Since |
|---|---:|---:|
| Commits per month | 264 | 222 |
| Code lines added per month | 24,214 | 30,582 |
| Test lines added per month | 5,730 | 11,388 |
| Commit size, 90th percentile (lines) | 330 | 265 |
| Commits over 1,000 lines per month | 5.8 | 3.1 |

78 of 20,490 commits name an AI tool in their metadata (claude 78). That is a lower bound: most AI-assisted commits carry no marker.
Agent instruction files: 1, the first (`ui-ngx/CLAUDE.md`) added 2026-03-21.

## More findings

101 × Class cycle, 36 × God class, 14 × Hotspot, 2 × Layer violation, 1 × Module cycle.

| # | Severity | Type | Finding | Where |
|---|---|---|---|---|
| 11 | HIGH | Module cycle | 14 Java modules in one dependency cycle; cheapest cut: common.data.id → common.data.(other) (1 import) | [`EntityIdFactory.java:7`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/common/data/src/main/java/org/thingsboard/server/common/data/id/EntityIdFactory.java#L7) |
| 12 | HIGH | Hotspot | SwaggerConfiguration: 1,068 LOC changed 57× in the last year | [`SwaggerConfiguration.java:88-1321`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/config/SwaggerConfiguration.java#L88-L1321) |
| 13 | HIGH | Class cycle | 57 classes in one dependency cycle; shortest loop TenantId → EntityId → TenantId | [`TenantId.java:16`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/common/data/src/main/java/org/thingsboard/server/common/data/id/TenantId.java#L16) |
| 14 | HIGH | Hotspot | DefaultSolutionService: 1,935 LOC changed 29× in the last year | [`DefaultSolutionService.java:190-2221`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/service/solutions/DefaultSolutionService.java#L190-L2221) |
| 15 | HIGH | God class | BaseController: 90 dependents, 1,496 LOC, changed 13× in the last year | [`BaseController.java:311-1776`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/controller/BaseController.java#L311-L1776) |
| 16 | MEDIUM | Class cycle | 9 classes in one dependency cycle; shortest loop DefaultActorService → AppActor → DefaultActorService | [`DefaultActorService.java:20`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/application/src/main/java/org/thingsboard/server/actors/service/DefaultActorService.java#L20) |
| 17 | MEDIUM | Class cycle | 11 classes in one dependency cycle; shortest loop MqttTransportHandler → SparkplugNodeSessionHandler → MqttTransportHandler | [`MqttTransportHandler.java:98`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/common/transport/mqtt/src/main/java/org/thingsboard/server/transport/mqtt/MqttTransportHandler.java#L98) |
| 18 | HIGH | Class cycle | 25 classes in one dependency cycle; shortest loop TransportType → TransportHealthChecker → TransportType | [`TransportType.java:7`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/monitoring/src/main/java/org/thingsboard/monitoring/config/transport/TransportType.java#L7) |
| 19 | HIGH | Class cycle | 46 classes in one dependency cycle; shortest loop TenantRepo → EntityData → TenantRepo | [`TenantRepo.java:40`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/common/edqs/src/main/java/org/thingsboard/server/edqs/repo/TenantRepo.java#L40) |
| 20 | MEDIUM | God class | services/menu.models.ts: 65 dependents, 2,562 LOC, changed 17× in the last year | [`menu.models.ts:1-2585`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/core/services/menu.models.ts#L1-L2585) |
| 21 | MEDIUM | Hotspot | TbIotHubBrowseComponent: 632 LOC changed 54× in the last year | [`iot-hub-browse.component.ts:38-724`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/iot-hub/iot-hub-browse.component.ts#L38-L724) |
| 22 | HIGH | God class | ModelConstants: 202 dependents, 817 LOC, changed 11× in the last year | [`ModelConstants.java:15-1172`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/dao/src/main/java/org/thingsboard/server/dao/model/ModelConstants.java#L15-L1172) |
| 23 | MEDIUM | Class cycle | 4 classes in one dependency cycle through HomeComponentsModule | [`home-components.module.ts:223`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/home-components.module.ts#L223) |
| 24 | HIGH | Class cycle | 23 classes in one dependency cycle; shortest loop EntityFilter → ApiUsageStateFilter → EntityFilter | [`EntityFilter.java:36`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/common/data/src/main/java/org/thingsboard/server/common/data/query/EntityFilter.java#L36) |
| 25 | MEDIUM | Hotspot | DashboardPageComponent: 1,792 LOC changed 16× in the last year | [`dashboard-page.component.ts:154-1986`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/components/dashboard-page/dashboard-page.component.ts#L154-L1986) |
| 26 | MEDIUM | Layer violation | 5 repository classes depend on services or the web layer | [`TbResourceDao.java:8`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/dao/src/main/java/org/thingsboard/server/dao/resource/TbResourceDao.java#L8) |
| 27 | MEDIUM | Class cycle | 12 classes in one dependency cycle; shortest loop ArgumentsBasedCalculatedFieldConfiguration → CalculatedFieldConfiguration → AlarmCalculatedFieldConfiguration → ArgumentsBasedCalculatedFieldConfiguration | [`ArgumentsBasedCalculatedFieldConfiguration.java:17`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/common/data/src/main/java/org/thingsboard/server/common/data/cf/configuration/ArgumentsBasedCalculatedFieldConfiguration.java#L17) |
| 28 | MEDIUM | Class cycle | 12 classes in one dependency cycle; shortest loop AiChatModelConfig → AmazonBedrockChatModelConfig → AiChatModelConfig | [`AiChatModelConfig.java:14`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/common/data/src/main/java/org/thingsboard/server/common/data/ai/model/chat/AiChatModelConfig.java#L14) |
| 29 | MEDIUM | Hotspot | RuleChainPageComponent: 2,050 LOC changed 13× in the last year | [`rulechain-page.component.ts:104-1979`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/ui-ngx/src/app/modules/home/pages/rulechain/rulechain-page.component.ts#L104-L1979) |
| 30 | HIGH | Class cycle | 33 classes in one dependency cycle; shortest loop LwM2mClient → LwM2MTransportUtil → LwM2mClient | [`LwM2mClient.java:56`](https://github.com/thingsboard/thingsboard/blob/43adee4989940b39fe78d45081d0e75c5be79371/common/transport/lwm2m/src/main/java/org/thingsboard/server/transport/lwm2m/server/client/LwM2mClient.java#L56) |

134 more in `findings.json`.

## LLM usage for this analysis

Model `gpt-6-luna` through the CHECK24 gateway. Everything else above is computed without an LLM.

| Step | Requests | Input tokens | Output tokens (reasoning) | Cost |
|---|---:|---:|---:|---:|
| Headline assessments | 10 | 14,289 | 5,305 (3,178) | $0.0052 |
| Module descriptions | 18 | 24,288 | 9,103 (4,488) | $0.0091 |
| Total | 28 | 38,577 | 14,408 (7,666) | $0.0143 |

Answers are cached per request, so rerunning the same commit makes no new calls.

## How this was produced

- Inventory: `scc` per file; tests, generated code, vendored and build output, assets and docs excluded.
- Dependencies: tree-sitter parse of Java and TypeScript imports, resolved to files.
- Module descriptions: one sentence per module by an LLM, from class names, roles and dependencies only.
- History: one `git log --numstat` pass, renames followed.
- Score: severity weight × (1 + ln(1 + LOC/1000)) × (1 + ln(1 + recent commits/10)); the top 10 holds only high or medium findings, at most 2 module cycles, 2 layer violations and 3 of each other type.
- Every number in an assessment is checked against the facts and code lines the model was given; any that are not found are listed under the assessment. Cited lines are checked the same way.
- Rerunning on the same commit gives the same report.
