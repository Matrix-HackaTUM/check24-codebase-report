# Code quality report: keycloak/keycloak

Commit [`94ec569eb1`](https://github.com/keycloak/keycloak/commit/94ec569eb1fb59aa79f5a2dbd5d55621c9436717) from 2026-11-27 · 6,506 files · 529,764 lines of code · 125 modules · 37,915 dependencies · 7.4% duplicated code (1108 clones) · 26% of public methods documented in the 491 most-used classes (23% overall) · 1,162 endpoints, authorization checked in code (no annotation convention)

Findings come from static analysis and git history and are ranked by severity, size and recent change activity. Only the assessment paragraphs are written by an LLM, from the facts and code lines shown.

## In short

Keycloak is a 529,764-line codebase across 6,506 files and 125 modules, primarily Java with a substantial TypeScript codebase. Its main structural risk is extensive dependency cycles: they make changes harder to isolate and can cause changes in one area to affect many others. Start with finding #1: a cycle involving 71 Java modules, where the cheapest identified cut is one import from representations to services. Since 2025-03-01, the measurements are a signal of deterioration rather than proof: the largest module cycle grew from 60 to 71 modules, with 12 changes judged degradations versus 8 improvements.

Written by gpt-6-luna from the measured facts in this report; 11 numbers checked against the facts.

## Fix first

### 1. 71 Java modules in one dependency cycle; cheapest cut: representations → services (1 import)

**HIGH** · Module cycle · score 150.9

- 71 of 96 java modules form one dependency cycle (351,567 LOC, 81.8% of java code)
- 141 module pairs import each other in both directions
- cheapest cut: `java/representations` → `java/services` has only 1 import, while `java/services` → `java/representations` has 368 (other use dependency)
- cheapest cut: `java/provider` → `java/services` has only 1 import, while `java/services` → `java/provider` has 204 (other use dependency)
- cheapest cut: `java/representations` → `java/models` has only 1 import, while `java/models` → `java/representations` has 134 (other use dependency)

> **Assessment (gpt-6-luna):** The evidence points to a large, tightly coupled module cycle: 71 Java modules participate, with 141 bidirectional module pairs. This makes changes harder to isolate and more likely to require coordinated edits; the first step is to trace and remove the measured single-import representations → services dependency, though the excerpt does not establish whether the shown `ClientResourceTypeProvider` import is that specific edge. [The excerpt shows a direct reference to a services type][`ClientPersistedFieldResolver.java:6`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/rest/admin-v2/services/src/main/java/org/keycloak/representations/admin/v2/validators/ClientPersistedFieldResolver.java#L6).
>
> Checked: 1 cited line range exists in the code it was shown; the named class exists; all 2 numbers found in the facts or code.
>
> Cited: `ClientPersistedFieldResolver.java:6`

Code: [`ClientPersistedFieldResolver.java:6`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/rest/admin-v2/services/src/main/java/org/keycloak/representations/admin/v2/validators/ClientPersistedFieldResolver.java#L6), [`ProviderManager.java:28`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/provider/ProviderManager.java#L28), [`ClientPersistedFieldResolver.java:4`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/rest/admin-v2/services/src/main/java/org/keycloak/representations/admin/v2/validators/ClientPersistedFieldResolver.java#L4) and 2 more

### 2. 352 classes in one dependency cycle; shortest loop OIDCLoginProtocol → FrontChannelLogoutHandler → OIDCLoginProtocol

**HIGH** · Class cycle · score 93.6

- 352 classes depend on each other in a cycle across 10 modules (67,869 LOC)
- shortest cycle through the most used class: OIDCLoginProtocol → FrontChannelLogoutHandler → OIDCLoginProtocol
- most used classes in the cycle: OIDCLoginProtocol (128 dependents), AuthenticationManager (79 dependents), Urls (69 dependents), TokenManager (61 dependents), ErrorResponse (50 dependents)
- modules involved: `java/protocol` (140), `java/services` (129), `java/authentication` (32), `java/authorization` (19), `java/broker` (13), `java/organization` (11)
- 1,366 dependencies inside the cycle: 92 inheritance, 22 interface implementation, 48 injection, 46 field, 1,158 other use

> **Assessment (gpt-6-luna):** The evidence points to a large, cross-module dependency cycle, with a direct two-class cycle between `OIDCLoginProtocol` and `FrontChannelLogoutHandler` [`OIDCLoginProtocol.java:522-540`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/protocol/oidc/OIDCLoginProtocol.java#L522-L540); [`FrontChannelLogoutHandler.java:43`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/protocol/oidc/FrontChannelLogoutHandler.java#L43). This makes changes harder to isolate because dependencies can propagate across many classes and modules; a concrete first step is to move the shared `ISSUER` note key out of `OIDCLoginProtocol` so the handler no longer depends on that protocol class.
>
> Checked: 2 cited line ranges exist in the code it was shown; all 3 named classes and members exist; no numbers to check.
>
> Cited: `OIDCLoginProtocol.java:522-540`, `FrontChannelLogoutHandler.java:43`

Code: [`OIDCLoginProtocol.java:522`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/protocol/oidc/OIDCLoginProtocol.java#L522), [`FrontChannelLogoutHandler.java:43`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/protocol/oidc/FrontChannelLogoutHandler.java#L43)

### 3. 21 TypeScript modules in one dependency cycle; cheapest cut: apps/admin-ui/components → apps/admin-ui/clients (1 import)

**HIGH** · Module cycle · score 86.2

- 21 of 24 ts modules form one dependency cycle (76,917 LOC, 83.5% of ts code)
- 45 module pairs import each other in both directions
- cheapest cut: `ts/apps/admin-ui/components` → `ts/apps/admin-ui/clients` has only 1 import, while `ts/apps/admin-ui/clients` → `ts/apps/admin-ui/components` has 142 (other use dependency)
- cheapest cut: `ts/apps/admin-ui/components` → `ts/apps/admin-ui/groups` has only 1 import, while `ts/apps/admin-ui/groups` → `ts/apps/admin-ui/components` has 9 (other use dependency)
- cheapest cut: `ts/apps/admin-ui` → `ts/apps/admin-ui/workflows` has only 1 import, while `ts/apps/admin-ui/workflows` → `ts/apps/admin-ui` has 6 (other use dependency)

> **Assessment (gpt-6-luna):** The evidence points to a tightly coupled module cycle across admin UI feature areas: 21 modules participate, and the excerpt shows components importing from both groups and clients. This makes changes harder to isolate and increases the risk of ripple effects; first, remove the narrow components-to-clients dependency by examining the `PermissionDetails` import and moving the shared responsibility to a neutral module if appropriate.
>
> Checked: 2 cited line ranges exist in the code it was shown; the named class exists; 1 number, found in the facts or code.
>
> Cited: `PermissionTab.tsx:29`, `GroupBreadCrumbs.tsx:7`

Code: [`PermissionTab.tsx:29`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/js/apps/admin-ui/src/components/permission-tab/PermissionTab.tsx#L29), [`GroupBreadCrumbs.tsx:7`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/js/apps/admin-ui/src/components/bread-crumb/GroupBreadCrumbs.tsx#L7), [`routes.tsx:22`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/js/apps/admin-ui/src/routes.tsx#L22) and 2 more

### 4. 347 classes in one dependency cycle; shortest loop src/routes.tsx → authentication/routes.ts → src/routes.tsx

**HIGH** · Class cycle · score 73.4

- 347 classes depend on each other in a cycle across 19 modules (48,290 LOC)
- shortest cycle through the most used class: src/routes.tsx → authentication/routes.ts → src/routes.tsx
- most used classes in the cycle: src/routes.tsx (116 dependents), clients/ClientDetails.tsx (31 dependents), dynamic/components.ts (27 dependents), routable-tabs/RoutableTabs.tsx (20 dependents), routes/IdentityProvider.tsx (20 dependents)
- modules involved: `ts/apps/admin-ui/clients` (86), `ts/apps/admin-ui/realm-settings` (53), `ts/apps/admin-ui/identity-providers` (36), `ts/apps/admin-ui/components` (31), `ts/apps/admin-ui/user-federation` (20), `ts/apps/admin-ui/permissions-configuration` (19)
- 921 dependencies inside the cycle: 1 field, 748 other use, 172 type-only

> **Assessment (gpt-6-luna):** The evidence points to broad cyclic coupling: 347 classes across 19 modules participate in a dependency cycle, including a direct route cycle where the authentication routes import a type from the main routes and the main routes import the authentication routes. This makes changes to routing contracts more likely to ripple across modules; the first concrete step is to move the shared `AppRouteObject` contract to a dependency-neutral module so the authentication routes no longer depend on `src/routes.tsx`.
>
> Checked: 2 cited line ranges exist in the code it was shown; all 4 named classes and members exist; all 2 numbers found in the facts or code.
>
> Cited: `routes.ts:1`, `routes.tsx:6`

Code: [`routes.tsx:6`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/js/apps/admin-ui/src/routes.tsx#L6), [`routes.ts:1`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/js/apps/admin-ui/src/authentication/routes.ts#L1)

### 5. 57 service classes depend on the web layer

**HIGH** · Layer violation · score 42.9

- 57 of 313 service classes (18%) depend on the web layer, through 121 dependencies
- kind of dependency: 1 interface implementation, 36 injection, 3 field, 81 other use
- most affected: OIDCLoginProtocolService (8), DefaultPermissions (8), SecureParContentsExecutor (7), AccountRestService (6), Urls (5)
- most used across the boundary: AdminAuth (14), AdminPermissionEvaluator (13), AdminEventBuilder (12), Resource (9), AuthorizationEndpointRequest (9)
- modules: `java/services` (36), `java/authorization` (16), `java/protocol` (3), `java/scim` (1), `java/ssf` (1)

> **Assessment (gpt-6-luna):** The evidence points to a broad service-to-web layer violation: 57 service classes have 121 dependencies on web-layer types, including `DefaultPermissions` using `AdminAuth` and `RolesService` injecting `AdminEventBuilder` [`DefaultPermissions.java:14-152`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/services/DefaultPermissions.java#L14-L152); [`RolesService.java:6-14`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/rest/admin-v2/services/src/main/java/org/keycloak/services/RolesService.java#L6-L14). This coupling means changes to web APIs can ripple into service code and make the layer boundary harder to evolve; the exact change impact is uncertain without tracing how these types are used. Start by reviewing the most-used boundary types and define service-owned abstractions for those that services need, migrating callers incrementally.
>
> Checked: 2 cited line ranges exist in the code it was shown; all 4 named classes and members exist; all 2 numbers found in the facts or code.
>
> Cited: `DefaultPermissions.java:14-152`, `RolesService.java:6-14`

Code: [`OIDCLoginProtocolService.java:42`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/protocol/oidc/OIDCLoginProtocolService.java#L42), [`DefaultPermissions.java:14`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/services/DefaultPermissions.java#L14), [`SecureParContentsExecutor.java:33`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/services/clientpolicy/executor/SecureParContentsExecutor.java#L33) and 9 more

### 6. 85 classes in one dependency cycle; shortest loop Configuration → Picocli → Configuration

**HIGH** · Class cycle · score 40.7

- 85 classes depend on each other in a cycle across 1 module (9,402 LOC)
- shortest cycle through the most used class: Configuration → Picocli → Configuration
- most used classes in the cycle: Configuration (47 dependents), PropertyMapper (35 dependents), Environment (30 dependents), PropertyMapperGrouping (25 dependents), Picocli (21 dependents)
- 344 dependencies inside the cycle: 18 inheritance, 24 interface implementation, 15 field, 287 other use

> **Assessment (gpt-6-luna):** The evidence points to a dependency-direction problem: Picocli calls Configuration, while Configuration imports Picocli’s ARG_PREFIX, creating the reported reciprocal dependency [`Picocli.java:52`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/quarkus/runtime/src/main/java/org/keycloak/quarkus/runtime/cli/Picocli.java#L52), [`Picocli.java:225`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/quarkus/runtime/src/main/java/org/keycloak/quarkus/runtime/cli/Picocli.java#L225), [`Configuration.java:34`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/quarkus/runtime/src/main/java/org/keycloak/quarkus/runtime/configuration/Configuration.java#L34). This makes changes to configuration and CLI behavior more likely to require coordinated edits within a large cycle. First, move ARG_PREFIX into a dependency-neutral location and have both classes depend on it instead of each other.
>
> Checked: 3 cited line ranges exist in the code it was shown; no numbers to check.
>
> Cited: `Picocli.java:52`, `Picocli.java:225`, `Configuration.java:34`

Code: [`Configuration.java:34`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/quarkus/runtime/src/main/java/org/keycloak/quarkus/runtime/configuration/Configuration.java#L34), [`Picocli.java:52`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/quarkus/runtime/src/main/java/org/keycloak/quarkus/runtime/cli/Picocli.java#L52)

### 7. 26 domain classes depend on services, repositories or the web layer

**HIGH** · Layer violation · score 29.7

- 26 of 698 domain classes (4%) depend on services, repositories or the web layer, through 44 dependencies
- kind of dependency: 2 inheritance, 4 interface implementation, 2 injection, 3 field, 33 other use
- most affected: UserCoreModelSchema (7), GroupCoreModelSchema (5), AbstractUserModelSchema (3), UserExtensionModelSchema (3), ResourceAdapter (2)
- most used across the boundary: Resource (9), Attribute (6), InResource (3), Scim (3), User (3)
- modules: `java/models` (11), `java/scim` (6), `java/forms` (5), `java/authorization` (3), `java/admin` (1)

> **Assessment (gpt-6-luna):** The evidence points to an upward-layer dependency: `UserCoreModelSchema` directly calls the SCIM resource API, so changes to that API can require coordinated changes in model/schema code [`UserCoreModelSchema.java:23-40`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/scim/model/src/main/java/org/keycloak/scim/model/user/UserCoreModelSchema.java#L23-L40). Start by isolating that schema lookup behind a domain-owned contract or moving schema assembly out of the domain; the excerpt does not show enough implementation detail to determine the best boundary.
>
> Checked: 1 cited line range exists in the code it was shown; the named class exists; no numbers to check.
>
> Cited: `UserCoreModelSchema.java:23-40`

Code: [`UserCoreModelSchema.java:23`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/scim/model/src/main/java/org/keycloak/scim/model/user/UserCoreModelSchema.java#L23), [`GroupCoreModelSchema.java:24`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/scim/model/src/main/java/org/keycloak/scim/model/group/GroupCoreModelSchema.java#L24), [`AbstractUserModelSchema.java:13`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/scim/model/src/main/java/org/keycloak/scim/model/user/AbstractUserModelSchema.java#L13) and 9 more

### 8. OID4VCIssuerEndpoint: 1,451 LOC changed 72× in the last year

**HIGH** · Hotspot · score 17.7

- changed in 72 commits in the last 12 months (2,891 lines touched)
- 1,451 lines of code, cyclomatic complexity 334
- 26 authors over its lifetime, used by 6 classes
- part of the 352-class dependency cycle through OIDCLoginProtocol
- hotspot #1 of 6,316 files (changes × size)
- most complex of its 53 functions: requestCredential (complexity 45, lines 781–1112); createCredentialOffer (complexity 23, lines 463–626); validateRequestEncryption (complexity 20, lines 1120–1207)
- 13 of its 72 changes in the last year were bug fixes (18%, by commit message)
- has a class doc comment; 9 of its 9 public methods are documented (100%, overrides and lifecycle hooks not counted)
- methods share little state: 26% of method pairs use a common field (TCC); 4 of 6 fields are used by at most 2 of 47 methods
- 1 of its 1 injected dependencies serve at most 2 methods: timeProvider only in createCredentialOffer, getVCToSign
- usually changes together with PreAuthorizedCodeGrantType (24×), OID4VCAuthorizationDetailsProcessor (18×), OID4VCIssuerWellKnownProvider (12×)

> **Assessment (gpt-6-luna):** The evidence points to a low-cohesion endpoint class combining offer creation, credential-request processing, encryption, proof validation, and signing; the large request flow and separate encryption helpers illustrate that breadth [`OID4VCIssuerEndpoint.java:466-626`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/protocol/oid4vc/issuance/OID4VCIssuerEndpoint.java#L466-L626); [`OID4VCIssuerEndpoint.java:785-1207`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/protocol/oid4vc/issuance/OID4VCIssuerEndpoint.java#L785-L1207). With high change frequency and complexity, modifying one flow risks unintended effects on others and makes behavior harder to isolate. First, extract request validation and encryption into a focused component, keeping the endpoint responsible for HTTP orchestration.
>
> Checked: 2 cited line ranges exist in the code it was shown; no numbers to check.
>
> Cited: `OID4VCIssuerEndpoint.java:466-626`, `OID4VCIssuerEndpoint.java:785-1207`

Code: [`OID4VCIssuerEndpoint.java:161-2048`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/protocol/oid4vc/issuance/OID4VCIssuerEndpoint.java#L161-L2048), [`OID4VCIssuerEndpoint.java:781-1112`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/protocol/oid4vc/issuance/OID4VCIssuerEndpoint.java#L781-L1112), [`OID4VCIssuerEndpoint.java:463-626`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/protocol/oid4vc/issuance/OID4VCIssuerEndpoint.java#L463-L626) and 1 more

### 9. AuthenticationManager: 79 dependents, 1,396 LOC, changed 28× in the last year

**HIGH** · God class · score 13.1

- 79 classes depend on it, from 10 modules
- 1,396 lines of code, cyclomatic complexity 369
- depends on 92 classes itself (instability 0.538)
- changed in 28 commits in the last 12 months by 67 authors overall
- part of the 352-class dependency cycle through OIDCLoginProtocol
- also hotspot #4 of 6,316 files (changes × size)
- crosses the layering (1 dependency): depends on the web layer
- most complex of its 74 functions: createOrJoinLogoutSession (complexity 21, lines 414–482); verifyIdentityToken (complexity 16, lines 1639–1737); executeAction (complexity 11, lines 1428–1495)
- 6 of its 28 changes in the last year were bug fixes (21%, by commit message)
- has a class doc comment; 14 of its 52 public methods are documented (27%, overrides and lifecycle hooks not counted)
- usually changes together with TokenManager (87×), LoginActionsService (83×), OIDCLoginProtocolService (63×)

> **Assessment (gpt-6-luna):** The evidence points to a highly coupled god class combining logout orchestration, required-action processing, and identity-token verification rather than a narrowly focused authentication manager [`AuthenticationManager.java:306-612`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/services/managers/AuthenticationManager.java#L306-L612); [`AuthenticationManager.java:1233-1639`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/services/managers/AuthenticationManager.java#L1233-L1639). With 79 dependents across 10 modules and participation in a large dependency cycle, changes here have a broad regression surface; the first concrete step is to extract the logout orchestration into a focused collaborator, starting with the backchannel logout flow.
>
> Checked: 2 cited line ranges exist in the code it was shown; all 2 numbers found in the facts or code.
>
> Cited: `AuthenticationManager.java:306-612`, `AuthenticationManager.java:1233-1639`

Code: [`AuthenticationManager.java:143-1924`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/services/managers/AuthenticationManager.java#L143-L1924), [`AuthenticationManager.java:414-482`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/services/managers/AuthenticationManager.java#L414-L482), [`AuthenticationManager.java:1639-1737`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/services/managers/AuthenticationManager.java#L1639-L1737) and 1 more

### 10. KeycloakProcessor: 1,046 LOC changed 31× in the last year

**HIGH** · Hotspot · score 12.4

- changed in 31 commits in the last 12 months (791 lines touched)
- 1,046 lines of code, cyclomatic complexity 198
- 30 authors over its lifetime, used by 1 class
- hotspot #7 of 6,316 files (changes × size)
- most complex of its 64 functions: produceUserDefinedPersistenceUnits (complexity 24, lines 516–587); enlistMappingFileEntities (complexity 17, lines 589–639); loadDeployedScriptProviders (complexity 10, lines 1126–1160)
- 9 of its 31 changes in the last year were bug fixes (29%, by commit message)
- usually changes together with KeycloakRecorder (54×), PropertyMappers (35×), Picocli (22×)

> **Assessment (gpt-6-luna):** The evidence points to a high-churn, overburdened processor that combines distinct concerns, including datasource configuration and persistence-unit mapping [`KeycloakProcessor.java:378-477`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/quarkus/deployment/src/main/java/org/keycloak/quarkus/deployment/KeycloakProcessor.java#L378-L477); [`KeycloakProcessor.java:589-641`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/quarkus/deployment/src/main/java/org/keycloak/quarkus/deployment/KeycloakProcessor.java#L589-L641). With high complexity and repeated changes, edits across these responsibilities are harder to reason about and may increase regression risk. First, extract persistence-unit handling into a focused component, starting with mapping-file entity enlistment.
>
> Checked: 2 cited line ranges exist in the code it was shown; no numbers to check.
>
> Cited: `KeycloakProcessor.java:378-477`, `KeycloakProcessor.java:589-641`

Code: [`KeycloakProcessor.java:200-1315`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/quarkus/deployment/src/main/java/org/keycloak/quarkus/deployment/KeycloakProcessor.java#L200-L1315), [`KeycloakProcessor.java:516-587`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/quarkus/deployment/src/main/java/org/keycloak/quarkus/deployment/KeycloakProcessor.java#L516-L587), [`KeycloakProcessor.java:589-639`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/quarkus/deployment/src/main/java/org/keycloak/quarkus/deployment/KeycloakProcessor.java#L589-L639) and 1 more

## Start here

Where a newcomer should look first, per language. Core modules are used by the most other modules and depend on few themselves (instability ≤ 0.5).

**Java**: 96 modules, 5,457 files, 429,727 lines of code

- Core, used by the most other modules:
  - `java/models`, used by 67 modules: Defines core Keycloak models, sessions, factories, and model utilities.
  - `java/keycloak`, used by 64 modules: Provides core token, OAuth, and authorization-context types, constants, and utilities.
  - `java/common`, used by 62 modules: Provides shared utilities for time, collections, encoding, cryptography, URIs, and client connections.
  - `java/provider`, used by 62 modules: Defines provider interfaces, factories, configuration properties, and provider event-related contracts.
- Largest feature modules:
  - `java/services`, 49,712 LOC: Provides service, web, and component classes for authentication, administration, client policies, and related Keycloak services.
  - `java/protocol`, 46,150 LOC: Implements login protocols, token management, and protocol mappers for OIDC and SAML.
  - `java/authentication`, 21,318 LOC: This module provides authentication flows, authenticators, and required-action components.
  - `java/storage`, 20,304 LOC: Provides user-storage and LDAP providers, models, queries, and related classes.
- Web API: `java/admin` (577 endpoints), `java/services` (378 endpoints), `java/authorization` (51 endpoints)
- Most changed in the last year: `java/protocol` (1,186 file changes), `java/models` (974 file changes), `java/services` (828 file changes)
- Strongest connections: `java/services` → `java/models` (1,350 imports), `java/protocol` → `java/models` (1,265 imports), `java/authentication` → `java/models` (708 imports)

**TypeScript**: 24 modules, 841 files, 92,163 lines of code

- Core, used by the most other modules:
  - `ts/apps/admin-ui`, used by 20 modules: Provides the admin UI application shell, routes, shared navigation, page headers, environment configuration, and help URLs.
  - `ts/apps/admin-ui/context`, used by 20 modules: Provides admin UI context components and utilities for realms, access, server information, and identity providers.
  - `ts/apps/admin-ui/utils`, used by 20 modules: Provides shared admin UI utility functions and hooks for paths, parameters, localization, formatting, permissions, and resource sorting.
  - `ts/apps/admin-ui/components`, used by 18 modules: Provides shared admin UI components for forms, dialogs, controls, navigation, role mapping, and inputs.
- Largest feature modules:
  - `ts/apps/admin-ui/clients`, 19,036 LOC: Provides admin UI components for managing clients, permissions, policies, scopes, authentication, and keys.
  - `ts/apps/admin-ui/realm-settings`, 14,037 LOC: Provides administration screens for realm and client settings, user profiles, attributes, themes, and key providers.
  - `ts/apps/admin-ui/identity-providers`, 6,191 LOC: Provides administration screens for identity providers, their settings, credential options, and mapper configuration.
  - `ts/libs/keycloak-admin-client`, 5,980 LOC: Provides the Keycloak admin client and representation types for users, roles, resources, policies, and identity providers.
- Most changed in the last year: `ts/apps/admin-ui/clients` (147 file changes), `ts/apps/admin-ui/realm-settings` (120 file changes), `ts/apps/admin-ui/identity-providers` (101 file changes)
- Strongest connections: `ts/apps/admin-ui/clients` → `ts/apps/admin-ui/components` (142 imports), `ts/apps/admin-ui/clients` → `ts/apps/admin-ui` (108 imports), `ts/apps/admin-ui/realm-settings` → `ts/apps/admin-ui/components` (86 imports)

**JavaScript**: 5 modules, 18 files, 1,597 lines of code (dependencies matched by unique class and function names, not by resolving imports)

- Largest feature modules:
  - `javascript/themes`, 871 LOC: Provides theme scripts for user profiles, authentication, WebAuthn, passwords, and number formatting.
  - `javascript/misc`, 404 LOC: Provides a script for migrating login themes from PF5 to PF6.
  - `javascript/js/apps`, 256 LOC: Provides scripts for creating Keycloak themes and starting a server.
  - `javascript/js/themes-vendor`, 55 LOC: Provides a web crypto shim and a script for rewriting imports.
- Most changed in the last year: `javascript/themes` (10 file changes), `javascript/js/apps` (5 file changes), `javascript/js/themes-vendor` (2 file changes)
- Strongest connections: `javascript/js/apps` → `javascript/misc` (1 imports)

## Main modules

The 15 largest of 125 modules. Depends on / used by count other modules; instability is depends-on / (depends-on + used-by), 0 = stable core, 1 = leaf. Documented is the share of public methods with a doc comment (overrides and lifecycle hooks not counted).

| Module | What it does | Files | LOC | Depends on | Used by | Instability | Commits (12 mo) | Documented |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `java/models` | Defines core Keycloak models, sessions, factories, and model utilities. | 757 | 66,036 | 42 | 67 | 0.39 | 974 | 18% |
| `java/services` | Provides service, web, and component classes for authentication, administration, client policies, and related Keycloak services. | 486 | 49,712 | 60 | 37 | 0.62 | 828 | 31% |
| `java/protocol` | Implements login protocols, token management, and protocol mappers for OIDC and SAML. | 532 | 46,150 | 42 | 18 | 0.70 | 1,186 | 13% |
| `java/authentication` | This module provides authentication flows, authenticators, and required-action components. | 221 | 21,318 | 39 | 16 | 0.71 | 280 | 26% |
| `java/storage` | Provides user-storage and LDAP providers, models, queries, and related classes. | 195 | 20,304 | 32 | 21 | 0.60 | 167 | 21% |
| `ts/apps/admin-ui/clients` | Provides admin UI components for managing clients, permissions, policies, scopes, authentication, and keys. | 128 | 19,036 | 10 | 11 | 0.48 | 147 |  |
| `java/authorization` | This module provides authorization components for resources, scopes, policies, and permissions. | 180 | 16,414 | 21 | 12 | 0.64 | 172 | 35% |
| `java/saml` | Provides SAML parsing, processing utilities, constants, and supporting components. | 180 | 15,602 | 3 | 10 | 0.23 | 41 | 54% |
| `java/quarkus` | Provides configuration mapping, environment and command support, persisted configuration, and a Quarkus session factory. | 159 | 14,800 | 32 | 0 | 1.00 | 316 | 12% |
| `java/representations` | Provides representations for tokens and client, realm, policy, resource, protocol-mapper, and role data. | 224 | 14,550 | 11 | 39 | 0.22 | 156 | 2% |
| `ts/apps/admin-ui/realm-settings` | Provides administration screens for realm and client settings, user profiles, attributes, themes, and key providers. | 94 | 14,037 | 10 | 4 | 0.71 | 120 |  |
| `java/broker` | This module provides identity-provider components and configuration for brokered identities, including OAuth2 and social providers. | 118 | 12,322 | 28 | 11 | 0.72 | 225 | 13% |
| `java/ssf` | Provides SSF stream configuration, event, security-token, and transmitter classes and components. | 154 | 12,264 | 25 | 0 | 1.00 | 148 | 29% |
| `java/client` | This module provides command-line client utilities, configuration, and client-type handling. | 109 | 9,769 | 7 | 2 | 0.78 | 74 | 2% |
| `java/admin` | This module provides administrative APIs and web resources for realms, clients, and role mappings. | 145 | 8,931 | 13 | 3 | 0.81 | 156 | 21% |

Module descriptions are written by an LLM from class names, roles and dependencies only.

## Change activity

Monthly averages for the 24 months before 2025-03-01 and the 21 months since. Details and drift analysis on the bonus page.

| | Before | Since |
|---|---:|---:|
| Commits per month | 257 | 255 |
| Code lines added per month | 9,790 | 13,809 |
| Test lines added per month | 6,149 | 21,531 |
| Commit size, 90th percentile (lines) | 310 | 278 |
| Commits over 1,000 lines per month | 3.3 | 2.3 |

185 of 28,090 commits name an AI tool in their metadata (copilot 162, claude 22, cursor 3). That is a lower bound: most AI-assisted commits carry no marker.
Agent instruction files: 6, the first (`.github/copilot-instructions.md`) added 2026-07-14.

## Before and after 2025-03-01

Same analysis on `cc4a413` (2025-02-28) and `94ec569` (2026-11-27): 407,397 → 523,487 lines of code, 111 → 125 modules, 29,914 → 37,915 dependencies. Signals, not proof; code is described as changed since the cutoff, never as written by AI.

| Change | Measured | Against the pull requests' goals |
|---|---|---|
| `java/protocol` grew from 30,674 to 46,150 LOC (+50%) | Neutral | **Improvement**: The added protocol code supports client authentication and pre-authorized-code tracking for OID4VCI, while also addressing session-takeover and replay-related security issues. Although the 50% LOC increase alone is neutral evidence, these stated goals make the growth look like a sensible step rather than a warning sign. ([#54942](https://github.com/keycloak/keycloak/pull/54942), [#54236](https://github.com/keycloak/keycloak/pull/54236), [#54083](https://github.com/keycloak/keycloak/pull/54083)) |
| `java/models` grew from 52,976 to 66,036 LOC (+25%) | Neutral | **Unclear**: The package grew substantially and is used by more modules, but those measurements alone do not show whether the architectural change is beneficial. The listed PRs address realm-correct lookups, caching, and Quarkus 4 entity joins, which are targeted changes but do not establish the net effect of the growth. ([#55555](https://github.com/keycloak/keycloak/pull/55555), [#55240](https://github.com/keycloak/keycloak/pull/55240), [#55198](https://github.com/keycloak/keycloak/pull/55198)) |
| New module `java/ssf`: 12,264 LOC since the cutoff | Neutral |  |
| `java/services` grew from 40,689 to 49,712 LOC (+22%) | Neutral |  |
| New module `java/scim`: 6,498 LOC since the cutoff | Neutral |  |
| `java/broker` grew from 7,606 to 12,322 LOC (+62%) | Neutral |  |
| New dependency `java/ssf` → `java/models` (150 imports) | Neutral | **Unclear**: The 150 new imports indicate substantially more coupling from java/ssf to java/models, but the facts do not show whether that dependency is necessary or creates problematic architectural costs. The cited SSF changes address receiver subject authorization and ignored subjects (PR #53765, PR #54297), but their goals alone do not establish whether this dependency shift is a sensible tradeoff. ([#54297](https://github.com/keycloak/keycloak/pull/54297), [#54138](https://github.com/keycloak/keycloak/pull/54138), [#53765](https://github.com/keycloak/keycloak/pull/53765)) |
| New dependency `java/scim` → `java/models` (93 imports) | Neutral | **Improvement**: The new dependency is consistent with the stated effort to reuse SCIM type-provider logic and keep shared framework behavior separate from REST-layer concerns. The 93 imports indicate a substantial change, but the available facts do not show whether it introduces problematic coupling. ([#52304](https://github.com/keycloak/keycloak/pull/52304), [#51910](https://github.com/keycloak/keycloak/pull/51910), [#50887](https://github.com/keycloak/keycloak/pull/50887)) |
| New dependency `java/spi` → `java/connections` (42 imports) | Degradation |  |
| New dependency `java/ssf` → `java/events` (30 imports) | Neutral |  |
| New dependency `java/sdjwt` → `java/keycloak` (27 imports) | Neutral |  |
| New dependency `java/ssf` → `java/services` (23 imports) | Neutral |  |
| Dependency `ts/apps/account-ui` → `ts/libs/ui-shared` removed (9 imports) | Improvement |  |
| Dependency `java/federation` → (removed code) removed (8 imports) | Improvement |  |
| Dependency `java/protocol` → `java/component` removed (6 imports) | Improvement |  |
| Largest module cycle: 60 → 71 modules | Degradation | **Degradation**: The largest module cycle grew from 60 to 71 modules and now includes additional modules, which is a warning sign for dependency structure. Although PRs #52304 and #51910 aim to remove ClientService and move logic into the type provider, the measured cycle growth does not look like progress toward that goal. ([#52304](https://github.com/keycloak/keycloak/pull/52304), [#51910](https://github.com/keycloak/keycloak/pull/51910), [#50887](https://github.com/keycloak/keycloak/pull/50887)) |
| Largest class cycle: 383 → 352 classes | Improvement | **Improvement**: The largest strongly connected set of classes decreased from 383 to 352, indicating a smaller class-cycle problem. This is a positive signal, though the evidence alone does not establish the broader architectural impact. |
| Core module `java/representations`: instability 0.16 → 0.22 | Degradation | **Degradation**: The increase in instability from 0.16 to 0.22 and dependencies from 6 to 11 is a warning sign for a module used by 39 others, since it may be harder to change safely. PR #52304 aimed to simplify the API layer and separate framework concerns from REST layers, but the stated goal does not offset the measured increase in dependencies. ([#52304](https://github.com/keycloak/keycloak/pull/52304), [#50276](https://github.com/keycloak/keycloak/pull/50276), [#50160](https://github.com/keycloak/keycloak/pull/50160)) |
| SecurityEventTokenMapper: new file, now hotspot #26 | Degradation | **Improvement**: The new mapper supports the stated SSF goal of turning session-deletion admin events into session-specific CaepSessionRevoked events, a concrete capability that was previously missing. Its 710 changed lines and hotspot status indicate substantial churn, but the listed goals make that complexity look purposeful; the evidence does not establish how well it works in practice. ([#54138](https://github.com/keycloak/keycloak/pull/54138), [#53630](https://github.com/keycloak/keycloak/pull/53630)) |
| UserResourceTypeProvider: new file, now hotspot #34 | Degradation | **Degradation**: The new provider centralizes logic in line with the refactoring goals in PRs #52304 and #51910, but becoming a hotspot after 274 LOC changed across 33 commits is a warning sign of concentrated churn. PR #51910 also describes changed delete-permission behavior and a potential resource-existence disclosure, so the evidence suggests risk despite the intended reuse and simplification. ([#52304](https://github.com/keycloak/keycloak/pull/52304), [#51910](https://github.com/keycloak/keycloak/pull/51910), [#50887](https://github.com/keycloak/keycloak/pull/50887)) |
| DefaultWorkflowProvider: new file, now hotspot #38 | Degradation |  |
| SsfAdminResource: new file, now hotspot #48 | Degradation |  |
| Attribute: new file, now hotspot #49 | Degradation |  |
| OID4VCLoginProtocolFactory: hotspot rank 585 → 44 | Degradation |  |
| DatabasePropertyMappers: hotspot rank 368 → 22 | Degradation |  |
| details/ScopeForm.tsx: hotspot rank 304 → 10 | Degradation |  |
| Commits per month: 257 → 255 | Neutral |  |
| Code lines added per month: 9,790 → 13,809 | Neutral |  |
| Commit size, 90th percentile (lines): 310 → 278 | Improvement |  |
| Commits over 1,000 lines per month: 3.3 → 2.3 | Improvement |  |
| Test lines added per code line: 0.63 → 1.56 | Improvement |  |
| Commits naming an AI tool: 0.0% → 3.5% | Neutral |  |
| Commits that fix bugs (by message): 12.6% → 17.3% | Degradation |  |
| 45 of the 319 largest files (≥ 282 LOC) were created after 2025-03-01 | Neutral |  |
| Duplicated code: 8.6% → 7.4% | Improvement |  |
| Documented public methods in the most-used classes: 25.0% → 25.5% | Neutral |  |
| Endpoints: 979 → 1,162, authorization checked in code | Neutral |  |

## More findings

74 × Class cycle, 15 × Duplication, 24 × God class, 20 × Hotspot, 1 × Layer violation, 1 × Module cycle.

| # | Severity | Type | Finding | Where |
|---|---|---|---|---|
| 11 | HIGH | Class cycle | 30 classes in one dependency cycle; shortest loop AuthorizationProvider → AdminPermissionsSchema → AuthorizationProvider | [`AuthorizationProvider.java:29`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/server-spi-private/src/main/java/org/keycloak/authorization/AuthorizationProvider.java#L29) |
| 12 | HIGH | Class cycle | 40 classes in one dependency cycle; shortest loop RealmCacheManager → RealmCacheSession → RealmCacheManager | [`RealmCacheManager.java:59`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/model/infinispan/src/main/java/org/keycloak/models/cache/infinispan/RealmCacheManager.java#L59) |
| 13 | HIGH | Class cycle | 70 classes in one dependency cycle; shortest loop KeycloakSession → KeycloakSessionFactory → KeycloakSession | [`KeycloakSession.java:94`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/server-spi/src/main/java/org/keycloak/models/KeycloakSession.java#L94) |
| 14 | HIGH | Class cycle | 36 classes in one dependency cycle; shortest loop LDAPStorageProvider → LDAPStorageProviderFactory → LDAPStorageProvider | [`LDAPStorageProvider.java:129`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/federation/ldap/src/main/java/org/keycloak/storage/ldap/LDAPStorageProvider.java#L129) |
| 15 | HIGH | Class cycle | 9 classes in one dependency cycle; shortest loop UserStoragePrivateUtil → DefaultDatastoreProvider → UserStorageManager → UserStoragePrivateUtil | [`UserStoragePrivateUtil.java:26`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/model/storage-private/src/main/java/org/keycloak/storage/UserStoragePrivateUtil.java#L26) |
| 16 | HIGH | Class cycle | 23 classes in one dependency cycle; shortest loop KeycloakAdminClient → Agent → KeycloakAdminClient | [`client.ts:1`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/js/libs/keycloak-admin-client/src/client.ts#L1) |
| 17 | MEDIUM | Module cycle | 2 Java modules in one dependency cycle; cheapest cut: dom → saml (4 imports) | [`DSAKeyValueType.java:28`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/saml-core-api/src/main/java/org/keycloak/dom/xmlsec/w3/xmldsig/DSAKeyValueType.java#L28) |
| 18 | HIGH | Class cycle | 12 classes in one dependency cycle through InfinispanChangelogBasedTransaction | [`InfinispanChangelogBasedTransaction.java:178`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/model/infinispan/src/main/java/org/keycloak/models/sessions/infinispan/changes/InfinispanChangelogBasedTransaction.java#L178) |
| 19 | HIGH | Class cycle | 31 classes in one dependency cycle through KeycloakModelUtils | [`KeycloakModelUtils.java:53`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/server-spi-private/src/main/java/org/keycloak/models/utils/KeycloakModelUtils.java#L53) |
| 20 | HIGH | Class cycle | 27 classes in one dependency cycle; shortest loop KcAdmMain → KcAdmCmd → KcAdmMain | [`KcAdmMain.java:23`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/integration/client-cli/admin-cli/src/main/java/org/keycloak/client/admin/cli/KcAdmMain.java#L23) |
| 21 | HIGH | Hotspot | DefaultExportImportManager: 1,634 LOC changed 20× in the last year | [`DefaultExportImportManager.java:169-1919`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/model/storage-private/src/main/java/org/keycloak/storage/datastore/DefaultExportImportManager.java#L169-L1919) |
| 22 | HIGH | Hotspot | IdentityBrokerService: 1,298 LOC changed 22× in the last year | [`IdentityBrokerService.java:146-1646`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/services/resources/IdentityBrokerService.java#L146-L1646) |
| 23 | HIGH | Hotspot | JpaUserProvider: 1,156 LOC changed 23× in the last year | [`JpaUserProvider.java:102-1418`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/model/jpa/src/main/java/org/keycloak/models/jpa/JpaUserProvider.java#L102-L1418) |
| 24 | HIGH | God class | KeycloakModelUtils: 214 dependents, 962 LOC, changed 21× in the last year | [`KeycloakModelUtils.java:112-1501`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/server-spi-private/src/main/java/org/keycloak/models/utils/KeycloakModelUtils.java#L112-L1501) |
| 25 | MEDIUM | God class | TokenManager: 61 dependents, 1,428 LOC, changed 51× in the last year | [`TokenManager.java:165-1798`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/services/src/main/java/org/keycloak/protocol/oidc/TokenManager.java#L165-L1798) |
| 26 | MEDIUM | Class cycle | 13 classes in one dependency cycle; shortest loop SsfTransmitterProvider → StreamService → SsfTransmitterProvider | [`SsfTransmitterProvider.java:21`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/ssf/transmitter/src/main/java/org/keycloak/ssf/transmitter/SsfTransmitterProvider.java#L21) |
| 27 | MEDIUM | Class cycle | 12 classes in one dependency cycle; shortest loop ContextUtils → UpdateType → KeycloakDeploymentDependentResource → ContextUtils | [`ContextUtils.java:26`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/operator/src/main/java/org/keycloak/operator/ContextUtils.java#L26) |
| 28 | HIGH | Class cycle | 24 classes in one dependency cycle; shortest loop StoreFactoryCacheManager → StoreFactoryCacheSession → StoreFactoryCacheManager | [`StoreFactoryCacheManager.java:59`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/model/infinispan/src/main/java/org/keycloak/models/cache/infinispan/authorization/StoreFactoryCacheManager.java#L59) |
| 29 | MEDIUM | God class | RepresentationToModel: 45 dependents, 1,592 LOC, changed 30× in the last year | [`RepresentationToModel.java:153-2021`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/server-spi-private/src/main/java/org/keycloak/models/utils/RepresentationToModel.java#L153-L2021) |
| 30 | MEDIUM | Layer violation | 3 DTO classes depend on services, repositories or the web layer | [`ResourceTypeRepresentation.java:19`](https://github.com/keycloak/keycloak/blob/94ec569eb1fb59aa79f5a2dbd5d55621c9436717/scim/core/src/main/java/org/keycloak/scim/resource/ResourceTypeRepresentation.java#L19) |

115 more in `findings.json`.

## LLM usage for this analysis

Model `gpt-6-luna` through the CHECK24 hackathon LLM gateway, which also prices the requests. Everything else above is computed without an LLM.

| Step | Requests | Input tokens | Output tokens (reasoning) | Cost |
|---|---:|---:|---:|---:|
| Finding assessments (medium and high) | 111 | 178,683 | 54,706 (32,320) | $0.0583 |
| Module descriptions | 13 | 16,144 | 6,918 (3,690) | $0.0065 |
| Before/after verdicts | 9 | 4,277 | 2,499 (1,724) | $0.0020 |
| Executive summary | 1 | 1,140 | 329 (188) | $0.0004 |
| Total | 134 | 200,244 | 64,452 (37,922) | $0.0673 |

Answers are cached per request, so rerunning the same commit makes no new calls.

## How this was produced

- Inventory: `scc` per file; tests, generated code, vendored and build output, assets and docs excluded.
- Dependencies: Java and TypeScript imports parsed with tree-sitter and resolved to files; JavaScript matched by unique class and function names.
- LLM text: an assessment per medium or high finding (its facts and at most 60 code lines), the summary in In short (measured facts only) and one sentence per module (class names, roles and dependencies only).
- History: one `git log --numstat` pass, renames followed.
- Score: severity weight × (1 + ln(1 + LOC/1000)) × (1 + ln(1 + recent commits/10)); the top 10 holds only high or medium findings, at most 2 module cycles, 2 layer violations and 3 of each other type.
- Every number in an assessment is checked against the facts and code lines the model was given; any that are not found are listed under the assessment. Cited lines are checked the same way.
- Rerunning on the same commit gives the same report.
