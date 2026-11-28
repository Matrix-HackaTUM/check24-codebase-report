# Code quality report: ls1intum/Artemis

Commit [`d8fc451956`](https://github.com/ls1intum/Artemis/commit/d8fc4519563de28366e80edd77d2020a2c7a5157) from 2026-11-27 · 8,399 files · 681,086 lines of code · 76 modules · 41,050 dependencies

Findings come from static analysis and git history and are ranked by severity, size and recent change activity. Only the assessment paragraphs are written by an LLM, from the facts and code lines shown.

## Fix first

### 1. 33 Java modules in one dependency cycle; cheapest cut: core → text (1 import)

**HIGH** · Module cycle · score 151.0

- 33 of 37 java modules form one dependency cycle (305,627 LOC, 99.9% of java code)
- 152 module pairs import each other in both directions
- cheapest cut: java/core → java/text has only 1 import, while java/text → java/core has 122 (field dependency)
- cheapest cut: java/programming → java/jenkins has only 1 import, while java/jenkins → java/programming has 59 (other use dependency)
- cheapest cut: java/account → java/assessment has only 1 import, while java/assessment → java/account has 53 (other use dependency)

> **Assessment (gpt-6-luna):** The evidence points to pervasive module-level cyclic coupling: 33 modules participate in one cycle, and the excerpt shows core importing a text DTO directly (src/main/java/de/tum/cit/aet/artemis/core/service/agent/AgentToolArguments.java:18-18). This makes changes harder to isolate because changes across module boundaries can ripple through the cycle; start by removing the measured single core→text import, for example by moving the DTO to an appropriate shared boundary or inverting the dependency.
>
> Cited: `AgentToolArguments.java:18`

Code: [`AgentToolArguments.java:18`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/core/service/agent/AgentToolArguments.java#L18), [`ProgrammingExerciseExportService.java:4`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/programming/service/ProgrammingExerciseExportService.java#L4), [`AssessmentDataCleanupRepository.java:16`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/account/repository/cleanup/AssessmentDataCleanupRepository.java#L16) and 2 more

### 2. 34 TypeScript modules in one dependency cycle; cheapest cut: foundation → exam (1 import)

**HIGH** · Module cycle · score 135.7

- 34 of 39 ts modules form one dependency cycle (225,697 LOC, 95.3% of ts code)
- 119 module pairs import each other in both directions
- cheapest cut: ts/foundation → ts/exam has only 1 import, while ts/exam → ts/foundation has 441 (field dependency)
- cheapest cut: ts/foundation → ts/admin has only 1 import, while ts/admin → ts/foundation has 345 (other use dependency)
- cheapest cut: ts/foundation → ts/communication has only 1 import, while ts/communication → ts/foundation has 271 (field dependency)

> **Assessment (gpt-6-luna):** This points to tangled module boundaries: `foundation` depends on exam and communication types, and the measured cycle spans 34 modules; the excerpt does not show the reverse imports. That coupling means changes to feature types can affect shared foundation code and make changes harder to isolate. First, break the single `foundation` → `exam` import edge by moving the needed contract to a dependency-neutral module or inverting the dependency, starting with `StudentExam`.
>
> Cited: `sidebar.ts:6-7`, `sidebar.ts:141`

Code: [`sidebar.ts:7`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/foundation/types/sidebar.ts#L7), [`base-api-http.service.ts:1`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/foundation/service/base-api-http.service.ts#L1), [`sidebar.ts:6`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/foundation/types/sidebar.ts#L6) and 2 more

### 3. 1,052 classes in one dependency cycle; shortest loop User → CompetencyProgress → User

**HIGH** · Class cycle · score 110.1

- 1,052 classes depend on each other in a cycle across 27 modules (102,789 LOC)
- shortest cycle through the most used class: User → CompetencyProgress → User
- most used classes in the cycle: User (493 dependents), Course (373 dependents), Exercise (293 dependents), UserRepository (284 dependents), ProgrammingExercise (246 dependents)
- modules involved: java/exercise (130), java/exam (106), java/quiz (105), java/programming (93), java/iris (82), java/assessment (78)
- 5,053 dependencies inside the cycle: 97 inheritance, 65 interface implementation, 1,242 injection, 768 field, 2,881 other use

> **Assessment (gpt-6-luna):** The evidence points to broad cross-module cyclic coupling, visible in the direct entity relationship between `User` and `CompetencyProgress` [src/main/java/de/tum/cit/aet/artemis/account/domain/User.java:223; src/main/java/de/tum/cit/aet/artemis/atlas/domain/competency/CompetencyProgress.java:49]. With 1,052 classes in the cycle, changes can have a wide and difficult-to-predict impact; a concrete first step is to define ownership of this relationship and remove one side’s direct navigation, using a query or repository where needed.
>
> Cited: `User.java:223`, `CompetencyProgress.java:49`

Code: [`User.java:44`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/account/domain/User.java#L44), [`CompetencyProgress.java:25`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/atlas/domain/competency/CompetencyProgress.java#L25)

### 4. 51 classes in one dependency cycle; shortest loop Exercise → ExampleSubmission → Exercise

**HIGH** · Class cycle · score 21.5

- 51 classes depend on each other in a cycle across 12 modules (3,177 LOC)
- shortest cycle through the most used class: Exercise → ExampleSubmission → Exercise
- most used classes in the cycle: Exercise (322 dependents), Course (228 dependents), ProgrammingExercise (136 dependents), Submission (91 dependents), Result (86 dependents)
- modules involved: ts/exercise (12), ts/assessment (7), ts/communication (7), ts/exam (6), ts/tutorialgroup (6), ts/atlas (4)
- 141 dependencies inside the cycle: 11 inheritance, 7 injection, 107 field, 16 other use

> **Assessment (gpt-6-luna):** The evidence points to a large, cross-module dependency cycle, with a direct bidirectional dependency between Exercise and ExampleSubmission shown by their imports and fields (src/webapp/app/assessment/shared/entities/example-submission.model.ts:2-10; src/webapp/app/exercise/shared/entities/exercise/exercise.model.ts:7-116). This makes changes to either model more likely to affect code across the cycle, increasing the risk and effort of maintenance. First, break this direct cycle by replacing one side’s object reference with an ID or a narrower shared contract, then verify the dependency graph is acyclic.
>
> Cited: `example-submission.model.ts:2-10`, `exercise.model.ts:7-116`

Code: [`exercise.model.ts:7`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/exercise/shared/entities/exercise/exercise.model.ts#L7), [`example-submission.model.ts:2`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/assessment/shared/entities/example-submission.model.ts#L2)

### 5. 19 domain classes depend on services, repositories or the web layer

**HIGH** · Layer violation · score 18.2

- 19 of 486 domain classes (4%) depend on services, repositories or the web layer, through 21 dependencies
- kind of dependency: 2 injection, 2 field, 17 other use
- most affected: ProgrammingExercise (3), BonusStrategy (1), IBonusStrategy (1), ParticipantScore (1), Result (1)
- most used across the boundary: LocalVCRepositoryUri (3), GradingScaleRepository (2), FileService (2), ExerciseDateService (2), SubmissionPolicyService (2)
- modules: java/programming (8), java/assessment (4), java/core (1), java/exam (1), java/exercise (1)

> **Assessment (gpt-6-luna):** This points to upward coupling from domain classes into repositories, services, and web components, contrary to a clean layer boundary; for example, BonusStrategy exposes a repository in its domain method signature (src/main/java/de/tum/cit/aet/artemis/assessment/domain/BonusStrategy.java:9-17). Changes to those infrastructure APIs can therefore force changes in domain types and make them harder to evolve independently. Start by moving the grading-scale lookup out of BonusStrategy and have the strategy receive the data it needs instead.
>
> Cited: `BonusStrategy.java:9-17`

Code: [`ProgrammingExercise.java:53`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/programming/domain/ProgrammingExercise.java#L53), [`BonusStrategy.java:9`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/assessment/domain/BonusStrategy.java#L9), [`IBonusStrategy.java:4`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/assessment/domain/IBonusStrategy.java#L4) and 9 more

### 6. 7 classes in one dependency cycle through CodeEditorRepositoryService

**HIGH** · Class cycle · score 17.2

- 7 classes depend on each other in a cycle across 4 modules (2,215 LOC)
- shortest cycle through the most used class: CodeEditorRepositoryService → BuildLogService → BuildLogEntryArray → CodeEditorMonacoComponent → CodeEditorRepositoryService
- most used classes in the cycle: CodeEditorRepositoryService (11 dependents), MonacoEditorComponent (7 dependents), CodeEditorMonacoComponent (5 dependents), BuildLogEntryArray (3 dependents), ReviewCommentWidgetManager (2 dependents)
- modules involved: ts/programming (4), ts/editor (1), ts/exercise (1), ts/localci (1)
- 10 dependencies inside the cycle: 3 injection, 1 field, 2 template use, 4 other use

> **Assessment (gpt-6-luna):** The evidence points to a cross-module dependency cycle, including a localci build-log model importing `Annotation` from a UI component and the component depending on the repository service that leads back to build-log services. This makes changes harder to isolate and increases the risk of ripple effects across the involved modules; first, move `Annotation` into a shared, UI-independent type module and update the build-log model to import it there.
>
> Cited: `build-log.model.ts:3`, `code-editor-monaco.component.ts:35`, `code-editor-repository.service.ts:17`

Code: [`code-editor-repository.service.ts:17`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/programming/shared/code-editor/services/code-editor-repository.service.ts#L17), [`build-log.service.ts:4`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/programming/shared/services/build-log.service.ts#L4), [`build-log.model.ts:3`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/localci/shared/entities/build-log.model.ts#L3) and 1 more

### 7. 12 model classes depend on components or services

**HIGH** · Layer violation · score 14.1

- 12 of 377 model classes (3%) depend on components or services, through 13 dependencies
- kind of dependency: 4 field, 9 other use
- most affected: activity-tray/hyperion-activity.model.ts (2), ProfileInfo (1), entities/course-content-response.dto.ts (1), TextEditorAction (1), UpdateFileUploadExerciseDto (1)
- most used across the boundary: ExerciseService (5), FeatureToggleService (1), ArtemisIntelligenceService (1), HyperionJobRegistryService (1), ExerciseVariantWebsocketService (1)
- modules: ts/shared-ui (2), ts/core (1), ts/course (1), ts/editor (1), ts/fileupload (1)

> **Assessment (gpt-6-luna):** The model layer has a boundary violation: model/DTO code depends on services and UI components, including service calls embedded in model updates at course-content-response.dto.ts:500 and update-file-upload-exercise-dto.ts:55. This coupling makes model changes depend on UI/service implementations; first, extract the exercise parsing and constraint helpers used by these models into a layer-neutral utility and update the callers.
>
> Cited: `course-content-response.dto.ts:500`, `update-file-upload-exercise-dto.ts:55`

Code: [`hyperion-activity.model.ts:1`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/hyperion/activity-tray/hyperion-activity.model.ts#L1), [`profile-info.model.ts:3`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/core/layouts/profiles/profile-info.model.ts#L3), [`course-content-response.dto.ts:14`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/course/shared/entities/course-content-response.dto.ts#L14) and 9 more

### 8. ProgrammingExerciseUpdateComponent: 1,435 LOC changed 29× in the last year

**HIGH** · Hotspot · score 13.4

- changed in 29 commits in the last 12 months (761 lines touched)
- 1,435 lines of code, cyclomatic complexity 473
- 67 authors over its lifetime, used by 1 class
- hotspot #1 of 6,730 files (changes × size)
- methods share little state: 5% of method pairs use a common field (TCC); 67 of 101 fields are used by at most 2 of 85 methods
- 15 of its 21 injected dependencies serve at most 2 methods: calendarService only in onSaveSuccess; destroyRef only in revalidateGenerationContents; exerciseService only in loadCourseExerciseCategories
- usually changes together with ProgrammingExercise (32×), ProgrammingExerciseService (28×), ModelingExerciseUpdateComponent (25×)

> **Assessment (gpt-6-luna):** The evidence points to a low-cohesion component combining distinct responsibilities, including saving and validation, consistent with the reported low shared-state and high complexity metrics. Because this large, frequently changed class is likely to make changes across those responsibilities harder to isolate and verify, edits risk unintended effects beyond the feature being changed. First, extract the validation routines into a focused validator and test that boundary before splitting other responsibilities.
>
> Cited: `programming-exercise-update.component.ts:899-913`, `programming-exercise-update.component.ts:1337-1376`

Code: [`programming-exercise-update.component.ts:125-1815`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/programming/manage/update/programming-exercise-update.component.ts#L125-L1815)

### 9. IrisBaseChatbotComponent: 1,216 LOC changed 34× in the last year

**HIGH** · Hotspot · score 13.4

- changed in 34 commits in the last 12 months (2,761 lines touched)
- 1,216 lines of code, cyclomatic complexity 376
- 17 authors over its lifetime, used by 5 classes
- hotspot #2 of 6,730 files (changes × size)
- methods share little state: 5% of method pairs use a common field (TCC); 44 of 146 fields are used by at most 2 of 70 methods
- 6 of its 12 injected dependencies serve at most 2 methods: alertService only in onDeleteSession; clipboard only in fallbackCopy; confirmationService only in onDeleteSession
- methods fall into 7 groups that share no fields (LCOM4 16): 30 methods using aboutIrisModalVisible, acceptButton, accountService; 17 methods using anchoredMessageId, displayedLiveAssistantDraftText, draftSwapScrollRafId; 6 methods using clipboard, copiedMessageKey, copyResetTimeoutId
- usually changes together with IrisChatService (21×), AbstractIrisChatSessionService (8×), ChatHistoryItemComponent (7×)

> **Assessment (gpt-6-luna):** The evidence points to a low-cohesion, oversized component combining largely independent responsibilities, including chat behavior, clipboard handling, and live-draft animation and scrolling【src/webapp/app/iris/overview/base-chatbot/iris-base-chatbot.component.ts:1002-1025】【src/webapp/app/iris/overview/base-chatbot/iris-base-chatbot.component.ts:1063-1190】. With frequent changes and high complexity, edits can require navigating unrelated behavior and make regressions harder to contain; first extract the live-draft animation and anchored-scrolling behavior into a focused collaborator.

Code: [`iris-base-chatbot.component.ts:150-1557`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/iris/overview/base-chatbot/iris-base-chatbot.component.ts#L150-L1557)

### 10. StudentParticipationRepository: 61 dependents, 1,676 LOC, changed 23× in the last year

**HIGH** · God class · score 13.1

- 61 classes depend on it, from 16 modules
- 1,676 lines of code, cyclomatic complexity 20
- depends on 24 classes itself (instability 0.282)
- changed in 23 commits in the last 12 months by 48 authors overall
- part of the 1,052-class dependency cycle through User
- also hotspot #3 of 6,730 files (changes × size)
- usually changes together with ParticipationService (43×), ParticipationResource (30×), ExamService (22×)

> **Assessment (gpt-6-luna):** This points to a catch-all repository: its API spans participation queries as well as course/exam grading and feedback concerns, alongside the measured 61 dependents across 16 modules. That breadth and frequent co-change make modifications more likely to affect unrelated callers and harder to validate; the excerpt does not establish the exact dependency paths. First, inventory callers and extract a focused grading/overview repository, moving that query group out of this interface.
>
> Cited: `StudentParticipationRepository.java:160-460`, `StudentParticipationRepository.java:1372`, `StudentParticipationRepository.java:2041-2128`

Code: [`StudentParticipationRepository.java:61-2382`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/exercise/repository/StudentParticipationRepository.java#L61-L2382)

## Main modules

The 15 largest of 76 modules. Depends on / used by count other modules; instability is depends-on / (depends-on + used-by), 0 = stable core, 1 = leaf.

| Module | What it does | Files | LOC | Depends on | Used by | Instability | Commits (12 mo) |
|---|---|---:|---:|---:|---:|---:|---:|
| `java/hyperion` | Provides services and data structures for generation jobs, prompts, and specification-fidelity and agent-verification reports. | 411 | 41,906 | 19 | 4 | 0.83 | 365 |
| `java/core` | Provides shared domain types, configuration, services, repositories, and exceptions. | 530 | 28,613 | 25 | 33 | 0.43 | 579 |
| `java/programming` | Manages programming exercises, submissions, participations, repositories, build configurations, and test cases. | 267 | 24,740 | 21 | 22 | 0.49 | 549 |
| `ts/exercise` | Provides exercise, submission, participation, result, and team models, services, and user interfaces. | 204 | 22,147 | 22 | 26 | 0.46 | 402 |
| `ts/programming` | Supports programming exercises and submissions, including exercise configuration, test cases, code editing, repository operations, and updates. | 195 | 21,804 | 20 | 17 | 0.54 | 393 |
| `ts/course` | Provides course models, management services, and course interface components. | 158 | 20,530 | 30 | 26 | 0.54 | 402 |
| `java/exercise` | Manages exercises, participation, submissions, teams, and their related services and data transfer objects. | 248 | 19,985 | 24 | 27 | 0.47 | 447 |
| `ts/exam` | Provides exam models, management and participation services, and interfaces for managing and taking exams. | 139 | 16,182 | 18 | 14 | 0.56 | 244 |
| `ts/communication` | Provides models, services, and components for conversations, chats, and posts. | 119 | 16,166 | 15 | 9 | 0.62 | 215 |
| `java/assessment` | Models assessment results, feedback, grading criteria and scales, example submissions, and related repositories, services, and web endpoints. | 216 | 15,987 | 17 | 22 | 0.44 | 273 |
| `java/atlas` | Manages course competencies, taxonomies, prerequisites, learning-object links and progress through domain models, APIs, repositories, and services. | 216 | 15,010 | 15 | 17 | 0.47 | 361 |
| `java/exam` | Manages exams, exercise groups, student exams, related APIs, repositories, services, and data transfer objects. | 201 | 14,024 | 18 | 19 | 0.49 | 383 |
| `java/iris` | Manages Iris chat sessions and messages, settings, and API interactions. | 261 | 12,300 | 16 | 12 | 0.57 | 429 |
| `java/lecture` | Models lectures and lecture units, with related services, APIs, and repositories. | 149 | 12,234 | 11 | 19 | 0.37 | 322 |
| `ts/lecture` | Provides lecture and lecture-unit models, services, and interfaces for course lecture content. | 81 | 12,124 | 14 | 7 | 0.67 | 208 |

Module descriptions are written by an LLM from class names, roles and dependencies only.

## Change activity

Monthly averages for the 24 months before 2025-03-01 and the 21 months since. Details and drift analysis on the bonus page.

| | Before | Since |
|---|---:|---:|
| Commits per month | 120 | 152 |
| Code lines added per month | 16,431 | 47,329 |
| Test lines added per month | 10,712 | 45,951 |
| Commit size, 90th percentile (lines) | 763 | 1,454 |
| Commits over 1,000 lines per month | 5.9 | 16.4 |

96 of 12,703 commits name an AI tool in their metadata (claude 84, copilot 7, coderabbit 4, jules 2, cursor 1). That is a lower bound: most AI-assisted commits carry no marker.
Agent instruction files: 16, the first (`AGENTS.md`) added 2025-12-12.

## More findings

35 × Class cycle, 23 × God class, 34 × Hotspot, 4 × Layer violation.

| # | Severity | Type | Finding | Where |
|---|---|---|---|---|
| 11 | LOW | Layer violation | Most web classes (70%) use repositories directly, bypassing services | [`ProgrammingExerciseRetrievalResource.java:24`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/programming/web/ProgrammingExerciseRetrievalResource.java#L24) |
| 12 | HIGH | God class | UserRepository: 284 dependents, 1,144 LOC, changed 33× in the last year | [`UserRepository.java:73-1891`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/account/repository/UserRepository.java#L73-L1891) |
| 13 | HIGH | Class cycle | 35 classes in one dependency cycle; shortest loop CourseNotification → AllActivityUserCourseNotificationSettingPreset → AddedToChannelNotification → CourseNotification | [`CourseNotification.java:10`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/notification/domain/course_notifications/CourseNotification.java#L10) |
| 14 | HIGH | Hotspot | IrisChatService: 1,038 LOC changed 28× in the last year | [`iris-chat.service.ts:55-1446`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/iris/overview/services/iris-chat.service.ts#L55-L1446) |
| 15 | HIGH | Hotspot | ExamService: 1,258 LOC changed 22× in the last year | [`ExamService.java:140-1910`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/exam/service/ExamService.java#L140-L1910) |
| 16 | HIGH | Hotspot | ExamResource: 999 LOC changed 25× in the last year | [`ExamResource.java:159-1720`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/exam/web/ExamResource.java#L159-L1720) |
| 17 | HIGH | Hotspot | NavbarComponent: 904 LOC changed 23× in the last year | [`navbar.component.ts:100-1092`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/core/navbar/navbar.component.ts#L100-L1092) |
| 18 | HIGH | Hotspot | ExamParticipationComponent: 1,002 LOC changed 20× in the last year | [`exam-participation.component.ts:105-1466`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/exam/overview/exam-participation/exam-participation.component.ts#L105-L1466) |
| 19 | HIGH | Hotspot | CodeEditorInstructorAndEditorContainerComponent: 914 LOC changed 21× in the last year | [`code-editor-instructor-and-editor-container.component.ts:124-1129`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/programming/manage/code-editor/instructor-and-editor-container/code-editor-instructor-and-editor-container.component.ts#L124-L1129) |
| 20 | HIGH | Hotspot | QuizParticipationComponent: 919 LOC changed 20× in the last year | [`quiz-participation.component.ts:90-1266`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/quiz/overview/participation/quiz-participation.component.ts#L90-L1266) |
| 21 | HIGH | Hotspot | CourseUpdateComponent: 781 LOC changed 23× in the last year | [`course-update.component.ts:148-1129`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/course/manage/update/course-update.component.ts#L148-L1129) |
| 22 | HIGH | Hotspot | QuizExerciseUpdateComponent: 808 LOC changed 22× in the last year | [`quiz-exercise-update.component.ts:125-1039`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/quiz/manage/update/quiz-exercise-update.component.ts#L125-L1039) |
| 23 | MEDIUM | Class cycle | 6 classes in one dependency cycle; shortest loop CourseLectureDetailsComponent → LectureUnitService → CourseLectureDetailsComponent | [`course-lecture-details.component.ts:20`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/lecture/overview/course-lectures/details/course-lecture-details.component.ts#L20) |
| 24 | MEDIUM | Class cycle | 6 classes in one dependency cycle; shortest loop AtlasAgentService → AtlasAgentToolsService → AtlasAgentService | [`AtlasAgentService.java:122`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/atlas/service/AtlasAgentService.java#L122) |
| 25 | HIGH | God class | ProgrammingExerciseRepository: 107 dependents, 789 LOC, changed 20× in the last year | [`ProgrammingExerciseRepository.java:55-1415`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/programming/repository/ProgrammingExerciseRepository.java#L55-L1415) |
| 26 | HIGH | Class cycle | 4 classes in one dependency cycle; shortest loop AdminUserService → UserManagementComponent → AdminUserService | [`admin-user.service.ts:9`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/account/user/shared/admin-user.service.ts#L9) |
| 27 | MEDIUM | Layer violation | 6 service classes depend on the web layer | [`AccountService.java:21`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/account/service/AccountService.java#L21) |
| 28 | MEDIUM | Class cycle | 19 classes in one dependency cycle; shortest loop GenerationWorkspace → ExerciseIntegrityGate → GenerationWorkspace | [`GenerationWorkspace.java:31`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/hyperion/service/worker/toolchain/javagradle/workspace/GenerationWorkspace.java#L31) |
| 29 | HIGH | God class | ExerciseRepository: 90 dependents, 630 LOC, changed 14× in the last year | [`ExerciseRepository.java:41-996`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/exercise/repository/ExerciseRepository.java#L41-L996) |
| 30 | HIGH | God class | Exercise: 293 dependents, 620 LOC, changed 14× in the last year | [`Exercise.java:75-960`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/exercise/domain/Exercise.java#L75-L960) |

76 more in `findings.json`.

## LLM usage for this analysis

Model `gpt-6-luna` through the CHECK24 gateway. Everything else above is computed without an LLM.

| Step | Requests | Input tokens | Output tokens (reasoning) | Cost |
|---|---:|---:|---:|---:|
| Headline assessments | 10 | 14,471 | 4,399 (2,621) | $0.0047 |
| Module descriptions | 8 | 10,929 | 4,513 (2,460) | $0.0043 |
| Total | 18 | 25,400 | 8,912 (5,081) | $0.0090 |

Answers are cached per request, so rerunning the same commit makes no new calls.

## How this was produced

- Inventory: `scc` per file; tests, generated code, vendored and build output, assets and docs excluded.
- Dependencies: tree-sitter parse of Java and TypeScript imports, resolved to files.
- Module descriptions: one sentence per module by an LLM, from class names, roles and dependencies only.
- History: one `git log --numstat` pass, renames followed.
- Score: severity weight × (1 + ln(1 + LOC/1000)) × (1 + ln(1 + recent commits/10)); the top 10 holds only high or medium findings, at most 2 module cycles, 2 layer violations and 3 of each other type.
- Every number in an assessment is checked against the facts and code lines the model was given; any that are not found are listed under the assessment. Cited lines are checked the same way.
- Rerunning on the same commit gives the same report.
