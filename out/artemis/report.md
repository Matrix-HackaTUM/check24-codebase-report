# Code quality report: ls1intum/Artemis

Commit [`d8fc451956`](https://github.com/ls1intum/Artemis/commit/d8fc4519563de28366e80edd77d2020a2c7a5157) from 2026-11-27 · 8,376 files · 678,868 lines of code · 96 modules · 41,143 dependencies · 0.7% duplicated code (230 clones) · 49% of public methods documented in the 578 most-used classes (56% overall) · 1,194 of 1,202 endpoints declare authorization

Findings come from static analysis and git history and are ranked by severity, size and recent change activity. Only the assessment paragraphs are written by an LLM, from the facts and code lines shown.

## In short

Artemis is a large software codebase with 678,868 lines of code across 8,376 files, 96 modules, and 41,143 dependencies. Its main structural risk is extensive circular dependency: 33 Java modules and 34 TypeScript modules each form a cycle, making changes harder to isolate and increasing the risk that changes ripple across modules. Start with finding #1: the Java module cycle, whose cheapest reported cut is one import from core to text. Since 2025-03-01, the signals lean worse rather than better—6 changes were judged improvements and 12 degradations, while the largest module cycle grew from 26 to 34 modules and the largest class cycle from 677 to 1,052 classes; these are signals, not proof.

Written by gpt-6-luna from the measured facts in this report; 15 numbers checked against the facts.

## Fix first

### 1. 33 Java modules in one dependency cycle; cheapest cut: core → text (1 import)

**HIGH** · Module cycle · score 151.0

- 33 of 36 java modules form one dependency cycle (305,627 LOC, 99.9% of java code)
- 152 module pairs import each other in both directions
- cheapest cut: `java/core` → `java/text` has only 1 import, while `java/text` → `java/core` has 122 (field dependency)
- cheapest cut: `java/programming` → `java/jenkins` has only 1 import, while `java/jenkins` → `java/programming` has 59 (other use dependency)
- cheapest cut: `java/account` → `java/assessment` has only 1 import, while `java/assessment` → `java/account` has 53 (other use dependency)

> **Assessment (gpt-6-luna):** The evidence points to a highly coupled module architecture: 33 of 36 Java modules are in one dependency cycle, and `core` directly imports a text-module DTO【[`AgentToolArguments.java:18`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/core/service/agent/AgentToolArguments.java#L18)】. Changes can therefore cross module boundaries and make affected modules harder to change independently; start by examining `AgentToolArguments.TextExerciseArguments` and removing its direct dependency on `UpdateTextExerciseDTO` through a boundary-neutral contract【[`AgentToolArguments.java:153`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/core/service/agent/AgentToolArguments.java#L153)】.
>
> Checked: 1 cited line range exists in the code it was shown; 1 citation outside that code removed; all 4 named classes and members exist; all 2 numbers found in the facts or code.
>
> Cited: `AgentToolArguments.java:18`

Code: [`AgentToolArguments.java:18`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/core/service/agent/AgentToolArguments.java#L18), [`ProgrammingExerciseExportService.java:4`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/programming/service/ProgrammingExerciseExportService.java#L4), [`AssessmentDataCleanupRepository.java:16`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/account/repository/cleanup/AssessmentDataCleanupRepository.java#L16) and 2 more

### 2. 34 TypeScript modules in one dependency cycle; cheapest cut: foundation → exam (1 import)

**HIGH** · Module cycle · score 147.3

- 34 of 36 ts modules form one dependency cycle (332,537 LOC, 96.0% of ts code)
- 119 module pairs import each other in both directions
- cheapest cut: `ts/foundation` → `ts/exam` has only 1 import, while `ts/exam` → `ts/foundation` has 441 (field dependency)
- cheapest cut: `ts/foundation` → `ts/admin` has only 1 import, while `ts/admin` → `ts/foundation` has 345 (other use dependency)
- cheapest cut: `ts/foundation` → `ts/communication` has only 1 import, while `ts/communication` → `ts/foundation` has 271 (field dependency)

> **Assessment (gpt-6-luna):** The evidence points to a highly entangled module-level dependency cycle, with foundation depending on feature modules such as exam and communication (for example, `sidebar.ts` imports `StudentExam` and `ConversationDTO` at lines 6–7). This makes changes harder to isolate because dependencies cross module boundaries in both directions; the metrics show that 34 of 36 modules participate in the cycle. Start by inspecting and removing foundation’s single exam import—likely the `StudentExam` dependency in `sidebar.ts`—by replacing it with a contract in a dependency-neutral module; the excerpt does not confirm that this is the measured single import.
>
> Checked: 2 cited line ranges exist in the code it was shown; all 3 named classes and members exist; all 2 numbers found in the facts or code.
>
> Cited: `sidebar.ts:6-7`, `sidebar.ts:141`

Code: [`sidebar.ts:7`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/foundation/types/sidebar.ts#L7), [`base-api-http.service.ts:1`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/foundation/service/base-api-http.service.ts#L1), [`sidebar.ts:6`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/foundation/types/sidebar.ts#L6) and 2 more

### 3. 1,052 classes in one dependency cycle; shortest loop User → CompetencyProgress → User

**HIGH** · Class cycle · score 110.1

- 1,052 classes depend on each other in a cycle across 27 modules (102,789 LOC)
- shortest cycle through the most used class: User → CompetencyProgress → User
- most used classes in the cycle: User (493 dependents), Course (373 dependents), Exercise (293 dependents), UserRepository (284 dependents), ProgrammingExercise (246 dependents)
- modules involved: `java/exercise` (130), `java/exam` (106), `java/quiz` (105), `java/programming` (93), `java/iris` (82), `java/assessment` (78)
- 5,053 dependencies inside the cycle: 97 inheritance, 65 interface implementation, 1,242 injection, 768 field, 2,881 other use

> **Assessment (gpt-6-luna):** The evidence points to broad cross-module cyclic coupling, visible in the direct entity relationship between `User` and `CompetencyProgress` [[`User.java:223`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/account/domain/User.java#L223); [`CompetencyProgress.java:49`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/atlas/domain/competency/CompetencyProgress.java#L49)]. With 1,052 classes in the cycle, changes can have a wide and difficult-to-predict impact; a concrete first step is to define ownership of this relationship and remove one side’s direct navigation, using a query or repository where needed.
>
> Checked: 2 cited line ranges exist in the code it was shown; all 2 named classes and members exist; 1 number, found in the facts or code.
>
> Cited: `User.java:223`, `CompetencyProgress.java:49`

Code: [`User.java:44`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/account/domain/User.java#L44), [`CompetencyProgress.java:25`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/atlas/domain/competency/CompetencyProgress.java#L25)

### 4. 51 classes in one dependency cycle; shortest loop Exercise → ExampleSubmission → Exercise

**HIGH** · Class cycle · score 21.5

- 51 classes depend on each other in a cycle across 12 modules (3,177 LOC)
- shortest cycle through the most used class: Exercise → ExampleSubmission → Exercise
- most used classes in the cycle: Exercise (322 dependents), Course (228 dependents), ProgrammingExercise (136 dependents), Submission (91 dependents), Result (86 dependents)
- modules involved: `ts/exercise` (12), `ts/assessment` (7), `ts/communication` (7), `ts/exam` (6), `ts/tutorialgroup` (6), `ts/atlas` (4)
- 141 dependencies inside the cycle: 11 inheritance, 7 injection, 107 field, 16 other use

> **Assessment (gpt-6-luna):** The evidence points to a large, cross-module dependency cycle, with a direct bidirectional dependency between Exercise and ExampleSubmission shown by their imports and fields [`example-submission.model.ts:2-10`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/webapp/app/assessment/shared/entities/example-submission.model.ts#L2-L10); [`exercise.model.ts:7-116`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/webapp/app/exercise/shared/entities/exercise/exercise.model.ts#L7-L116). This makes changes to either model more likely to affect code across the cycle, increasing the risk and effort of maintenance. First, break this direct cycle by replacing one side’s object reference with an ID or a narrower shared contract, then verify the dependency graph is acyclic.
>
> Checked: 2 cited line ranges exist in the code it was shown; the named class exists; no numbers to check.
>
> Cited: `example-submission.model.ts:2-10`, `exercise.model.ts:7-116`

Code: [`exercise.model.ts:7`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/exercise/shared/entities/exercise/exercise.model.ts#L7), [`example-submission.model.ts:2`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/assessment/shared/entities/example-submission.model.ts#L2)

### 5. 7 classes in one dependency cycle through CodeEditorRepositoryService

**HIGH** · Class cycle · score 18.3

- 7 classes depend on each other in a cycle across 4 modules (2,422 LOC)
- shortest cycle through the most used class: CodeEditorRepositoryService → BuildLogService → BuildLogEntryArray → CodeEditorMonacoComponent → CodeEditorRepositoryService
- most used classes in the cycle: CodeEditorRepositoryService (11 dependents), MonacoEditorComponent (7 dependents), CodeEditorMonacoComponent (5 dependents), BuildLogEntryArray (3 dependents), ReviewCommentWidgetManager (2 dependents)
- modules involved: `ts/programming` (4), `ts/editor` (1), `ts/exercise` (1), `ts/localci` (1)
- 10 dependencies inside the cycle: 3 injection, 1 field, 2 template use, 4 other use

> **Assessment (gpt-6-luna):** The evidence points to a cross-module dependency cycle: the build-log model imports `Annotation` from the Monaco component, which imports the repository service, which imports `BuildLogService` (and the reported cycle continues through the build-log model) [`build-log.model.ts:3`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/localci/shared/entities/build-log.model.ts#L3); [`code-editor-monaco.component.ts:35`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/programming/shared/code-editor/monaco/code-editor-monaco.component.ts#L35); [`code-editor-repository.service.ts:17`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/programming/shared/code-editor/services/code-editor-repository.service.ts#L17). With seven classes coupled across four modules, changes to build logs or the editor can require coordinated changes across those boundaries and make regressions harder to isolate. First, move the `Annotation` contract into a neutral shared module and update the model and component imports to remove the model’s dependency on the UI component.
>
> Checked: 3 cited line ranges exist in the code it was shown; all 2 named classes and members exist; no numbers to check.
>
> Cited: `build-log.model.ts:3`, `code-editor-monaco.component.ts:35`, `code-editor-repository.service.ts:17`

Code: [`code-editor-repository.service.ts:17`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/programming/shared/code-editor/services/code-editor-repository.service.ts#L17), [`build-log.service.ts:4`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/programming/shared/services/build-log.service.ts#L4), [`build-log.model.ts:3`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/localci/shared/entities/build-log.model.ts#L3) and 1 more

### 6. 19 domain classes depend on services, repositories or the web layer

**HIGH** · Layer violation · score 18.2

- 19 of 486 domain classes (4%) depend on services, repositories or the web layer, through 21 dependencies
- kind of dependency: 2 injection, 2 field, 17 other use
- most affected: ProgrammingExercise (3), BonusStrategy (1), IBonusStrategy (1), ParticipantScore (1), Result (1)
- most used across the boundary: LocalVCRepositoryUri (3), GradingScaleRepository (2), FileService (2), ExerciseDateService (2), SubmissionPolicyService (2)
- modules: `java/programming` (8), `java/assessment` (4), `java/core` (1), `java/exam` (1), `java/exercise` (1)

> **Assessment (gpt-6-luna):** This points to upward coupling from domain classes into repositories, services, and web components, contrary to a clean layer boundary; for example, BonusStrategy exposes a repository in its domain method signature [`BonusStrategy.java:9-17`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/assessment/domain/BonusStrategy.java#L9-L17). Changes to those infrastructure APIs can therefore force changes in domain types and make them harder to evolve independently. Start by moving the grading-scale lookup out of BonusStrategy and have the strategy receive the data it needs instead.
>
> Checked: 1 cited line range exists in the code it was shown; the named class exists; no numbers to check.
>
> Cited: `BonusStrategy.java:9-17`

Code: [`ProgrammingExercise.java:53`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/programming/domain/ProgrammingExercise.java#L53), [`BonusStrategy.java:9`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/assessment/domain/BonusStrategy.java#L9), [`IBonusStrategy.java:4`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/assessment/domain/IBonusStrategy.java#L4) and 9 more

### 7. IrisBaseChatbotComponent: 2,359 LOC changed 35× in the last year

**HIGH** · Hotspot · score 16.6

- changed in 35 commits in the last 12 months (4,608 lines touched)
- 2,359 lines of code, cyclomatic complexity 376
- 17 authors over its lifetime, used by 5 classes
- hotspot #1 of 6,858 files (changes × size)
- most complex of its 71 functions: constructor (complexity 60, lines 523–795); handleKey (complexity 13, lines 1275–1308); filterSessionsBetween (complexity 12, lines 1477–1503)
- 3 of its 35 changes in the last year were bug fixes (9%, by commit message)
- has no class doc comment; 11 of its 32 public methods are documented (34%, overrides and lifecycle hooks not counted)
- methods share little state: 5% of method pairs use a common field (TCC); 44 of 146 fields are used by at most 2 of 70 methods
- 6 of its 12 injected dependencies serve at most 2 methods: alertService only in onDeleteSession; clipboard only in fallbackCopy; confirmationService only in onDeleteSession
- methods fall into 7 groups that share no fields (LCOM4 16): 30 methods using aboutIrisModalVisible, acceptButton, accountService; 17 methods using anchoredMessageId, displayedLiveAssistantDraftText, draftSwapScrollRafId; 6 methods using clipboard, copiedMessageKey, copyResetTimeoutId
- usually changes together with IrisChatService (21×), AbstractIrisChatSessionService (8×), ChatHistoryItemComponent (7×)

> **Assessment (gpt-6-luna):** The evidence points to a high-churn, oversized component with weak cohesion: unrelated behaviors such as live-draft animation and session-history handling sit alongside a highly complex constructor. This makes changes harder to isolate and increases the risk of regressions; first extract the live-draft behavior and its state into a focused collaborator, then test it independently.
>
> Checked: 3 cited line ranges exist in the code it was shown; no numbers to check.
>
> Cited: `iris-base-chatbot.component.ts:523`, `iris-base-chatbot.component.ts:1063-1150`, `iris-base-chatbot.component.ts:1407-1477`

Code: [`iris-base-chatbot.component.ts:150-1557`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/iris/overview/base-chatbot/iris-base-chatbot.component.ts#L150-L1557), [`iris-base-chatbot.component.ts:523-795`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/iris/overview/base-chatbot/iris-base-chatbot.component.ts#L523-L795), [`iris-base-chatbot.component.ts:1275-1308`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/iris/overview/base-chatbot/iris-base-chatbot.component.ts#L1275-L1308) and 1 more

### 8. ProgrammingExerciseUpdateComponent: 1,566 LOC changed 33× in the last year

**HIGH** · Hotspot · score 14.3

- changed in 33 commits in the last 12 months (782 lines touched)
- 1,566 lines of code, cyclomatic complexity 473
- 67 authors over its lifetime, used by 1 class
- hotspot #2 of 6,858 files (changes × size)
- most complex of its 93 functions: ngOnInit (complexity 27, lines 603–699); validateExercisePackageName (complexity 17, lines 1541–1598); persistExercise (complexity 15, lines 946–1001)
- 4 of its 33 changes in the last year were bug fixes (12%, by commit message)
- has no class doc comment; 15 of its 34 public methods are documented (44%, overrides and lifecycle hooks not counted)
- methods share little state: 5% of method pairs use a common field (TCC); 67 of 101 fields are used by at most 2 of 85 methods
- 15 of its 21 injected dependencies serve at most 2 methods: calendarService only in onSaveSuccess; destroyRef only in revalidateGenerationContents; exerciseService only in loadCourseExerciseCategories
- usually changes together with ProgrammingExercise (32×), ProgrammingExerciseService (28×), ModelingExerciseUpdateComponent (25×)

> **Assessment (gpt-6-luna):** The evidence points to a low-cohesion, oversized update component: it combines lifecycle setup, persistence, and many validation routines, while its methods share little state. Because this hotspot changes frequently and has high complexity, edits to one concern are harder to isolate and may make unrelated behavior riskier to change; first, extract the validation routines into a focused validator and test that boundary.
>
> Checked: 2 cited line ranges exist in the code it was shown; no numbers to check.
>
> Cited: `programming-exercise-update.component.ts:603-946`, `programming-exercise-update.component.ts:1337-1691`

Code: [`programming-exercise-update.component.ts:125-1815`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/programming/manage/update/programming-exercise-update.component.ts#L125-L1815), [`programming-exercise-update.component.ts:603-699`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/programming/manage/update/programming-exercise-update.component.ts#L603-L699), [`programming-exercise-update.component.ts:1541-1598`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/programming/manage/update/programming-exercise-update.component.ts#L1541-L1598) and 1 more

### 9. 12 model classes depend on components or services

**HIGH** · Layer violation · score 14.1

- 12 of 377 model classes (3%) depend on components or services, through 13 dependencies
- kind of dependency: 4 field, 9 other use
- most affected: activity-tray/hyperion-activity.model.ts (2), ProfileInfo (1), entities/course-content-response.dto.ts (1), TextEditorAction (1), UpdateFileUploadExerciseDto (1)
- most used across the boundary: ExerciseService (5), FeatureToggleService (1), ArtemisIntelligenceService (1), HyperionJobRegistryService (1), ExerciseVariantWebsocketService (1)
- modules: `ts/shared-ui` (2), `ts/core` (1), `ts/course` (1), `ts/editor` (1), `ts/fileupload` (1)

> **Assessment (gpt-6-luna):** The model layer has a boundary violation: model/DTO code depends on services and UI components, including service calls embedded in model updates at course-content-response.dto.ts:500 and update-file-upload-exercise-dto.ts:55. This coupling makes model changes depend on UI/service implementations; first, extract the exercise parsing and constraint helpers used by these models into a layer-neutral utility and update the callers.
>
> Checked: 2 cited line ranges exist in the code it was shown; no numbers to check.
>
> Cited: `course-content-response.dto.ts:500`, `update-file-upload-exercise-dto.ts:55`

Code: [`hyperion-activity.model.ts:1`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/hyperion/activity-tray/hyperion-activity.model.ts#L1), [`profile-info.model.ts:3`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/core/layouts/profiles/profile-info.model.ts#L3), [`course-content-response.dto.ts:14`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/course/shared/entities/course-content-response.dto.ts#L14) and 9 more

### 10. CourseUpdateComponent: 1,822 LOC changed 25× in the last year

**HIGH** · Hotspot · score 13.8

- changed in 25 commits in the last 12 months (2,542 lines touched)
- 1,822 lines of code, cyclomatic complexity 139
- 55 authors over its lifetime, used by 1 class
- hotspot #3 of 6,858 files (changes × size)
- most complex of its 53 functions: ngOnInit (complexity 19, lines 306–490); save (complexity 17, lines 648–702)
- 4 of its 25 changes in the last year were bug fixes (16%, by commit message)
- has no class doc comment; 26 of its 38 public methods are documented (68%, overrides and lifecycle hooks not counted)
- methods share little state: 21% of method pairs use a common field (TCC); 44 of 73 fields are used by at most 2 of 51 methods
- 14 of its 15 injected dependencies serve at most 2 methods: accountService only in ngOnInit; activatedRoute only in ngOnInit; competencyOrchestrationApiService only in ngOnInit
- usually changes together with Course (25×), Course (22×), Constants (11×)

> **Assessment (gpt-6-luna):** The evidence points to a large, low-cohesion component combining initialization, form handling, persistence, and other course-management behaviors; its many injected dependencies and complex save flow are consistent with that design problem [`course-update.component.ts:148-161`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/course/manage/update/course-update.component.ts#L148-L161), [`course-update.component.ts:648`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/course/manage/update/course-update.component.ts#L648). This matters because frequent changes to a complex component can make a focused change harder to isolate and increase the risk of regressions in unrelated behavior. Start by extracting the save orchestration, including completion and organization synchronization, behind a focused unit [`course-update.component.ts:719-737`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/course/manage/update/course-update.component.ts#L719-L737).
>
> Checked: 3 cited line ranges exist in the code it was shown; no numbers to check.
>
> Cited: `course-update.component.ts:148-161`, `course-update.component.ts:648`, `course-update.component.ts:719-737`

Code: [`course-update.component.ts:148-1129`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/course/manage/update/course-update.component.ts#L148-L1129), [`course-update.component.ts:306-490`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/course/manage/update/course-update.component.ts#L306-L490), [`course-update.component.ts:648-702`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/course/manage/update/course-update.component.ts#L648-L702)

## Start here

Where a newcomer should look first, per language. Core modules are used by the most other modules and depend on few themselves (instability ≤ 0.5).

**TypeScript**: 36 modules, 2,417 files, 346,255 lines of code

- Core, used by the most other modules:
  - `ts/foundation`, used by 33 modules: Provides shared utilities, UI elements, and services for application features.
  - `ts/packages/tum-aet-ui`, used by 33 modules: Provides TUM AET UI components, directives, services, and related exports.
  - `ts/core`, used by 31 modules: Provides shared account, profile, routing, error handling, theme, and search services and components.
  - `ts/exercise`, used by 26 modules: Provides exercise, participation, submission, and result models, services, and components.
- Largest feature modules:
  - `ts/course`, 31,209 LOC: Manages courses, course navigation, storage, participation, and related components and services.
  - `ts/programming`, 29,705 LOC: Provides programming exercise, submission, participation, and code-editor models, services, and components.
  - `ts/exam`, 24,895 LOC: Manages exams, exercise groups, student participation, submissions, and exam results.
  - `ts/communication`, 23,092 LOC: Manages conversations, chats, posts, and related components and services.
- Most changed in the last year: `ts/course` (500 file changes), `ts/exercise` (490 file changes), `ts/programming` (462 file changes)
- Strongest connections: `ts/admin` → `ts/packages/tum-aet-ui` (510 imports), `ts/course` → `ts/foundation` (474 imports), `ts/exercise` → `ts/foundation` (471 imports)

**Java**: 36 modules, 4,306 files, 305,934 lines of code

- Core, used by the most other modules:
  - `java/core`, used by 33 modules: Provides shared domain types, configuration, services, repositories, and exceptions.
  - `java/course`, used by 28 modules: Manages courses, their configuration, repositories, services, and related data transfer objects.
  - `java/account`, used by 27 modules: Manages user accounts, user-related services, repositories, preferences, and authentication data.
  - `java/exercise`, used by 27 modules: Manages exercises, participation, submissions, teams, and their related services and data transfer objects.
- Largest feature modules:
  - `java/hyperion`, 41,906 LOC: Provides services and data structures for generation jobs, prompts, and specification-fidelity and agent-verification reports.
  - `java/programming`, 24,740 LOC: Manages programming exercises, submissions, participations, repositories, build configurations, and test cases.
  - `java/assessment`, 15,987 LOC: Models and manages assessment results, feedback, grading criteria, scales, and complaints.
  - `java/atlas`, 15,010 LOC: Manages course competencies, prerequisites, learning-object links, and competency progress through domain, service, and API types.
- Web API: `java/programming` (153 endpoints), `java/admin` (100 endpoints), `java/exam` (93 endpoints)
- Most changed in the last year: `java/core` (579 file changes), `java/programming` (549 file changes), `java/exercise` (447 file changes)
- Strongest connections: `java/programming` → `java/core` (601 imports), `java/assessment` → `java/core` (396 imports), `java/exercise` → `java/core` (366 imports)

**JavaScript**: 12 modules, 78 files, 11,176 lines of code (dependencies matched by unique class and function names, not by resolving imports)

- Core, used by the most other modules:
  - `javascript/config/eslint`, used by 3 modules: Provides custom ESLint rules.
  - `javascript/supporting_scripts/code-coverage`, used by 2 modules: Provides code-coverage utilities, checks, and badge computation.
- Largest feature modules:
  - `javascript/supporting_scripts/course-scripts`, 2,676 LOC: Provides HTTP-client-based scripts for course setup and course-related resources and activities.
  - `javascript/supporting_scripts/client`, 2,111 LOC: Provides client scripts for builds, affected tests, dependency checks, UI-import migration, and style comparisons.
  - `javascript/supporting_scripts`, 727 LOC: Provides repository support scripts for client-version syncing, SBOM processing, UI reference pages, and change-detection analysis.
  - `javascript/supporting_scripts/chunk-eager-loading`, 584 LOC: Discovers route entries and analyzes and compares eager-loading chunks.
- Most changed in the last year: `javascript/supporting_scripts/code-coverage` (38 file changes), `javascript/config/eslint` (34 file changes), `javascript/supporting_scripts/client` (15 file changes)
- Strongest connections: `javascript/supporting_scripts/client` → `javascript/config/eslint` (2 imports), `javascript/config/eslint` → `javascript/supporting_scripts/code-coverage` (1 imports), `javascript/packages` → `javascript/config/eslint` (1 imports)

**Python**: 11 modules, 56 files, 10,451 lines of code (dependencies matched by unique class and function names, not by resolving imports)

- Core, used by the most other modules:
  - `python/supporting_scripts`, used by 4 modules: Provides scripts for repository checks, documentation and reference analysis, module selection, and architecture diagrams.
- Largest feature modules:
  - `python/liquibase`, 1,588 LOC: Provides scripts for database schema state, verification, and baseline handling.
  - `python/hyperion`, 1,350 LOC: Provides scripts for benchmarking consistency checks across exercises, courses, and merge requests.
  - `python/exercise_images`, 924 LOC: Provides scripts for exercise image assembly, offline use, phases, and synchronization checks.
  - `python/course-scripts/quick-course-setup`, 526 LOC: Provides scripts for creating and managing courses, users, programming exercises, and results.
- Most changed in the last year: `python/supporting_scripts` (26 file changes), `python/hyperion` (25 file changes), `python/exercise_images` (19 file changes)
- Strongest connections: `python/supporting_scripts` → `python/exercise_images` (2 imports), `python/code-coverage` → `python/supporting_scripts` (1 imports), `python/database_approval_check` → `python/course-scripts/quick-course-setup` (1 imports)

**Groovy**: 1 modules, 1 files, 3 lines of code (dependencies matched by unique class and function names, not by resolving imports)

- Largest feature modules:
  - `groovy/jenkins`, 3 LOC: Disables CSRF in Jenkins.

## Main modules

The 15 largest of 96 modules. Depends on / used by count other modules; instability is depends-on / (depends-on + used-by), 0 = stable core, 1 = leaf. Documented is the share of public methods with a doc comment (overrides and lifecycle hooks not counted).

| Module | What it does | Files | LOC | Depends on | Used by | Instability | Commits (12 mo) | Documented |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `java/hyperion` | Provides services and data structures for generation jobs, prompts, and specification-fidelity and agent-verification reports. | 411 | 41,906 | 19 | 4 | 0.83 | 365 | 56% |
| `ts/course` | Manages courses, course navigation, storage, participation, and related components and services. | 158 | 31,209 | 30 | 26 | 0.54 | 500 | 39% |
| `ts/exercise` | Provides exercise, participation, submission, and result models, services, and components. | 204 | 29,808 | 22 | 26 | 0.46 | 490 | 61% |
| `ts/programming` | Provides programming exercise, submission, participation, and code-editor models, services, and components. | 195 | 29,705 | 20 | 17 | 0.54 | 462 | 56% |
| `java/core` | Provides shared domain types, configuration, services, repositories, and exceptions. | 530 | 28,613 | 25 | 33 | 0.43 | 579 | 67% |
| `ts/exam` | Manages exams, exercise groups, student participation, submissions, and exam results. | 139 | 24,895 | 18 | 14 | 0.56 | 329 | 57% |
| `java/programming` | Manages programming exercises, submissions, participations, repositories, build configurations, and test cases. | 267 | 24,740 | 21 | 22 | 0.49 | 549 | 59% |
| `ts/communication` | Manages conversations, chats, posts, and related components and services. | 119 | 23,092 | 15 | 9 | 0.62 | 280 | 47% |
| `ts/quiz` | Provides quiz exercises, question and answer models, services, routes, and components. | 115 | 21,057 | 14 | 7 | 0.67 | 253 | 76% |
| `java/exercise` | Manages exercises, participation, submissions, teams, and their related services and data transfer objects. | 248 | 19,985 | 24 | 27 | 0.47 | 447 | 60% |
| `ts/admin` | Provides administrative interfaces and services for organizations, metrics, feature usage, notifications, and legal documents. | 127 | 18,327 | 15 | 10 | 0.60 | 247 | 65% |
| `ts/lecture` | Manages lectures, lecture units, attachments, and course lecture views. | 81 | 17,590 | 14 | 7 | 0.67 | 237 | 42% |
| `java/assessment` | Models and manages assessment results, feedback, grading criteria, scales, and complaints. | 216 | 15,987 | 17 | 22 | 0.44 | 273 | 52% |
| `java/atlas` | Manages course competencies, prerequisites, learning-object links, and competency progress through domain, service, and API types. | 216 | 15,010 | 15 | 17 | 0.47 | 361 | 55% |
| `ts/hyperion` | Provides services and components for AI-assisted exercise and quiz generation. | 64 | 14,844 | 14 | 8 | 0.64 | 82 | 55% |

Module descriptions are written by an LLM from class names, roles and dependencies only.

## Change activity

Monthly averages for the 24 months before 2025-03-01 and the 21 months since. Details and drift analysis on the bonus page.

| | Before | Since |
|---|---:|---:|
| Commits per month | 120 | 152 |
| Code lines added per month | 16,440 | 47,125 |
| Test lines added per month | 10,718 | 46,037 |
| Commit size, 90th percentile (lines) | 773 | 1,487 |
| Commits over 1,000 lines per month | 5.8 | 16.4 |

96 of 12,703 commits name an AI tool in their metadata (claude 84, copilot 7, coderabbit 4, jules 2, cursor 1). That is a lower bound: most AI-assisted commits carry no marker.
Agent instruction files: 16, the first (`AGENTS.md`) added 2025-12-12.

## Before and after 2025-03-01

Same analysis on `93eba08` (2025-02-28) and `d8fc451` (2026-11-27): 348,061 → 673,819 lines of code, 60 → 96 modules, 20,573 → 41,143 dependencies. Signals, not proof; code is described as changed since the cutoff, never as written by AI.

| Change | Measured | Against the pull requests' goals |
|---|---|---|
| New module `java/hyperion`: 41,906 LOC since the cutoff | Neutral | **Unclear**: A new 41,906-LOC module used by four modules but depending on 19 could represent useful consolidation or a tightly coupled component. The stated goals of PRs #14726 and #14656 concern LLM configuration and cost tracking, and PR #14417 adds agent access, but the evidence does not show how Hyperion relates to those goals or whether its dependencies are appropriate. ([#14726](https://github.com/ls1intum/Artemis/pull/14726), [#14656](https://github.com/ls1intum/Artemis/pull/14656), [#14417](https://github.com/ls1intum/Artemis/pull/14417)) |
| `java/core` grew from 11,464 to 28,613 LOC (+150%) | Neutral | **Unclear**: Core now serves 8 more modules, and the cited work adds agent and VCS capabilities plus library-maintenance changes that could reasonably account for some growth (#14810, #14809, #14785). But 150% LOC growth alongside only modest increases in module use and dependencies does not reveal whether the expanded functionality is well-factored or whether core has accumulated excess responsibility. ([#14810](https://github.com/ls1intum/Artemis/pull/14810), [#14809](https://github.com/ls1intum/Artemis/pull/14809), [#14785](https://github.com/ls1intum/Artemis/pull/14785)) |
| `ts/hyperion` grew from 105 to 14,844 LOC | Neutral |  |
| New module `ts/packages/tum-aet-ui`: 13,613 LOC since the cutoff | Neutral |  |
| `ts/course` grew from 17,636 to 31,209 LOC (+77%) | Neutral |  |
| `ts/exercise` grew from 17,364 to 29,808 LOC (+72%) | Neutral |  |
| New dependency `ts/admin` → `ts/packages/tum-aet-ui` (510 imports) | Neutral | **Improvement**: The new imports align with the goal of replacing duplicated controls with shared TUM AET UI components, and per-component entry points address the package’s earlier bundle-size cost (PR #14294, PR #14808). The 510 imports are a substantial dependency shift, but the stated goals make it a sensible step rather than evidence of harm (PR #14569). ([#14808](https://github.com/ls1intum/Artemis/pull/14808), [#14569](https://github.com/ls1intum/Artemis/pull/14569), [#14294](https://github.com/ls1intum/Artemis/pull/14294)) |
| New dependency `ts/course` → `ts/packages/tum-aet-ui` (355 imports) | Neutral | **Improvement**: The 355 new imports increase the connection between `ts/course` and the UI package, but PR #14808 introduces per-component entry points to avoid downloading unused components and reduce the initial payload. That makes this dependency change a sensible step toward the stated bundle-size goal, though it is only a signal of improvement. ([#14808](https://github.com/ls1intum/Artemis/pull/14808), [#14776](https://github.com/ls1intum/Artemis/pull/14776), [#14770](https://github.com/ls1intum/Artemis/pull/14770)) |
| New dependency `ts/exercise` → `ts/packages/tum-aet-ui` (350 imports) | Neutral |  |
| New dependency `ts/programming` → `ts/packages/tum-aet-ui` (348 imports) | Neutral |  |
| New dependency `ts/exam` → `ts/packages/tum-aet-ui` (345 imports) | Neutral |  |
| New dependency `ts/atlas` → `ts/packages/tum-aet-ui` (250 imports) | Neutral |  |
| Dependency `ts/app` → `ts/tutorialgroup` removed (53 imports) | Improvement |  |
| Dependency `ts/app` → `ts/communication` removed (39 imports) | Improvement |  |
| Dependency `ts/app` → `ts/editor` removed (37 imports) | Improvement |  |
| Largest module cycle: 26 → 34 modules | Degradation | **Degradation**: The largest module cycle grew from 26 to 34 modules, with additional TypeScript modules joining, which is a warning sign of broader cyclic coupling. The listed PRs focus on UI entry points, CSS, and usability rather than cycle reduction, so the evidence does not establish that they caused the change or whether it is an architectural improvement overall. ([#14808](https://github.com/ls1intum/Artemis/pull/14808), [#14776](https://github.com/ls1intum/Artemis/pull/14776), [#14765](https://github.com/ls1intum/Artemis/pull/14765)) |
| Largest class cycle: 677 → 1,052 classes | Degradation | **Degradation**: The largest strongly connected set grew from 677 to 1,052 classes, suggesting increased cyclic coupling. This is a warning signal, though no pull requests were found to explain the change or establish its impact. |
| GlobalSearchModalComponent: new file, now hotspot #29 | Degradation | **Degradation**: The new component’s 803 LOC across 20 commits and hotspot status suggest concentrated complexity, a warning sign for maintainability. PR #14631 aimed to migrate the global search modal off Bootstrap and PrimeNG, but the measured facts do not show that this new hotspot supports that goal without adding complexity. ([#14808](https://github.com/ls1intum/Artemis/pull/14808), [#14776](https://github.com/ls1intum/Artemis/pull/14776), [#14631](https://github.com/ls1intum/Artemis/pull/14631)) |
| CourseManagementContainerComponent: new file, now hotspot #30 | Degradation | **Degradation**: A new 761-line component becoming a hotspot is a warning sign for maintainability. The listed goals include background deletion workflows (#14535), runtime feature toggles (#14698), and a CSS migration (#14776), but the evidence does not show that concentrating these changes in this component is a sensible architectural step. ([#14776](https://github.com/ls1intum/Artemis/pull/14776), [#14698](https://github.com/ls1intum/Artemis/pull/14698), [#14535](https://github.com/ls1intum/Artemis/pull/14535)) |
| PostingReactionsBarComponent: new file, now hotspot #36 | Degradation |  |
| PdfViewerComponent: new file, now hotspot #41 | Degradation |  |
| local-pr-coverage/local-pr-coverage.mjs: new file, now hotspot #43 | Degradation |  |
| AttachmentVideoUnitComponent: hotspot rank 600 → 20 | Degradation |  |
| ExamStudentsComponent: hotspot rank 286 → 34 | Degradation |  |
| IrisChatService: hotspot rank 221 → 10 | Degradation |  |
| Commits per month: 120 → 152 | Neutral |  |
| Code lines added per month: 16,440 → 47,125 | Neutral |  |
| Commit size, 90th percentile (lines): 773 → 1,487 | Degradation |  |
| Commits over 1,000 lines per month: 5.8 → 16.4 | Degradation |  |
| Test lines added per code line: 0.65 → 0.98 | Improvement |  |
| Commits naming an AI tool: 0.0% → 3.0% | Neutral |  |
| Commits that fix bugs (by message): 26.0% → 23.7% | Neutral |  |
| 146 of the 344 largest files (≥ 386 LOC) were created after 2025-03-01 | Neutral |  |
| Duplicated code: 2.5% → 0.7% | Improvement |  |
| Documented public methods in the most-used classes: 44.6% → 49.0% | Improvement |  |
| Endpoints with no declared authorization: 0.0% → 0.2% | Neutral |  |

## More findings

35 × Class cycle, 6 × Duplication, 2 × Endpoint authorization, 21 × God class, 37 × Hotspot, 4 × Layer violation, 1 × Module cycle.

| # | Severity | Type | Finding | Where |
|---|---|---|---|---|
| 11 | LOW | Layer violation | Most web classes (70%) use repositories directly, bypassing services | [`ProgrammingExerciseRetrievalResource.java:24`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/programming/web/ProgrammingExerciseRetrievalResource.java#L24) |
| 12 | MEDIUM | Module cycle | 2 Python modules in one dependency cycle; cheapest cut: exercise_images → supporting_scripts (1 import) | [`offline.py:47`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/supporting_scripts/exercise_images/offline.py#L47) |
| 13 | HIGH | Hotspot | QuizExerciseUpdateComponent: 1,662 LOC changed 25× in the last year | [`quiz-exercise-update.component.ts:125-1039`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/quiz/manage/update/quiz-exercise-update.component.ts#L125-L1039) |
| 14 | HIGH | Hotspot | NavbarComponent: 1,411 LOC changed 28× in the last year | [`navbar.component.ts:100-1092`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/core/navbar/navbar.component.ts#L100-L1092) |
| 15 | HIGH | God class | StudentParticipationRepository: 61 dependents, 1,676 LOC, changed 23× in the last year | [`StudentParticipationRepository.java:61-2382`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/exercise/repository/StudentParticipationRepository.java#L61-L2382) |
| 16 | HIGH | God class | UserRepository: 284 dependents, 1,144 LOC, changed 33× in the last year | [`UserRepository.java:73-1891`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/account/repository/UserRepository.java#L73-L1891) |
| 17 | HIGH | Class cycle | 35 classes in one dependency cycle; shortest loop CourseNotification → AllActivityUserCourseNotificationSettingPreset → AddedToChannelNotification → CourseNotification | [`CourseNotification.java:10`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/notification/domain/course_notifications/CourseNotification.java#L10) |
| 18 | HIGH | Hotspot | ExamParticipationComponent: 1,367 LOC changed 25× in the last year | [`exam-participation.component.ts:105-1466`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/exam/overview/exam-participation/exam-participation.component.ts#L105-L1466) |
| 19 | HIGH | Hotspot | QuizParticipationComponent: 1,404 LOC changed 24× in the last year | [`quiz-participation.component.ts:90-1266`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/quiz/overview/participation/quiz-participation.component.ts#L90-L1266) |
| 20 | HIGH | Class cycle | 4 classes in one dependency cycle; shortest loop AdminUserService → UserManagementComponent → AdminUserService | [`admin-user.service.ts:9`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/account/user/shared/admin-user.service.ts#L9) |
| 21 | HIGH | Hotspot | IrisChatService: 1,038 LOC changed 28× in the last year | [`iris-chat.service.ts:55-1446`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/iris/overview/services/iris-chat.service.ts#L55-L1446) |
| 22 | HIGH | Hotspot | CodeEditorInstructorAndEditorContainerComponent: 1,260 LOC changed 23× in the last year | [`code-editor-instructor-and-editor-container.component.ts:124-1129`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/programming/manage/code-editor/instructor-and-editor-container/code-editor-instructor-and-editor-container.component.ts#L124-L1129) |
| 23 | MEDIUM | Class cycle | 6 classes in one dependency cycle; shortest loop CourseLectureDetailsComponent → LectureUnitService → CourseLectureDetailsComponent | [`course-lecture-details.component.ts:20`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/lecture/overview/course-lectures/details/course-lecture-details.component.ts#L20) |
| 24 | HIGH | Hotspot | ExamService: 1,258 LOC changed 22× in the last year | [`ExamService.java:140-1910`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/exam/service/ExamService.java#L140-L1910) |
| 25 | HIGH | Hotspot | DragAndDropQuestionEditComponent: 1,916 LOC changed 14× in the last year | [`drag-and-drop-question-edit.component.ts:107-1135`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/quiz/manage/drag-and-drop-question/drag-and-drop-question-edit.component.ts#L107-L1135) |
| 26 | HIGH | Hotspot | ModelingSubmissionComponent: 1,139 LOC changed 22× in the last year | [`modeling-submission.component.ts:78-843`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/modeling/overview/modeling-submission/modeling-submission.component.ts#L78-L843) |
| 27 | MEDIUM | Class cycle | 6 classes in one dependency cycle; shortest loop AtlasAgentService → AtlasAgentToolsService → AtlasAgentService | [`AtlasAgentService.java:122`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/atlas/service/AtlasAgentService.java#L122) |
| 28 | HIGH | God class | ProgrammingExerciseRepository: 107 dependents, 789 LOC, changed 20× in the last year | [`ProgrammingExerciseRepository.java:55-1415`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/programming/repository/ProgrammingExerciseRepository.java#L55-L1415) |
| 29 | MEDIUM | Layer violation | 6 service classes depend on the web layer | [`AccountService.java:21`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/account/service/AccountService.java#L21) |
| 30 | MEDIUM | Class cycle | 19 classes in one dependency cycle; shortest loop GenerationWorkspace → ExerciseIntegrityGate → GenerationWorkspace | [`GenerationWorkspace.java:31`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/hyperion/service/worker/toolchain/javagradle/workspace/GenerationWorkspace.java#L31) |

86 more in `findings.json`.

## LLM usage for this analysis

Model `gpt-6-luna` through the CHECK24 hackathon LLM gateway, which also prices the requests. Everything else above is computed without an LLM.

| Step | Requests | Input tokens | Output tokens (reasoning) | Cost |
|---|---:|---:|---:|---:|
| Finding assessments (medium and high) | 90 | 179,213 | 46,841 (27,940) | $0.0545 |
| Module descriptions | 10 | 13,093 | 4,994 (2,549) | $0.0049 |
| Before/after verdicts | 8 | 5,475 | 2,974 (2,259) | $0.0024 |
| Executive summary | 1 | 1,115 | 428 (258) | $0.0004 |
| Total | 109 | 198,896 | 55,237 (33,006) | $0.0622 |

Answers are cached per request, so rerunning the same commit makes no new calls.

## How this was produced

- Inventory: `scc` per file; tests, generated code, vendored and build output, assets and docs excluded.
- Dependencies: TypeScript and Java imports parsed with tree-sitter and resolved to files; JavaScript, Python, Groovy matched by unique class and function names.
- LLM text: an assessment per medium or high finding (its facts and at most 60 code lines), the summary in In short (measured facts only) and one sentence per module (class names, roles and dependencies only).
- History: one `git log --numstat` pass, renames followed.
- Score: severity weight × (1 + ln(1 + LOC/1000)) × (1 + ln(1 + recent commits/10)); the top 10 holds only high or medium findings, at most 2 module cycles, 2 layer violations and 3 of each other type.
- Every number in an assessment is checked against the facts and code lines the model was given; any that are not found are listed under the assessment. Cited lines are checked the same way.
- Rerunning on the same commit gives the same report.
