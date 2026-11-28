# Code quality report: ls1intum/Artemis

Commit [`d8fc451956`](https://github.com/ls1intum/Artemis/commit/d8fc4519563de28366e80edd77d2020a2c7a5157) from 2026-11-27 · 8,397 files · 681,049 lines of code · 74 modules · 41,050 dependencies · 0.7% duplicated code (221 clones) · 49% of public methods documented in the 577 most-used classes (56% overall) · 1,194 of 1,202 endpoints declare authorization

Findings come from static analysis and git history and are ranked by severity, size and recent change activity. Only the assessment paragraphs are written by an LLM, from the facts and code lines shown.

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

- 34 of 38 ts modules form one dependency cycle (332,537 LOC, 96.0% of ts code)
- 119 module pairs import each other in both directions
- cheapest cut: `ts/foundation` → `ts/exam` has only 1 import, while `ts/exam` → `ts/foundation` has 441 (field dependency)
- cheapest cut: `ts/foundation` → `ts/admin` has only 1 import, while `ts/admin` → `ts/foundation` has 345 (other use dependency)
- cheapest cut: `ts/foundation` → `ts/communication` has only 1 import, while `ts/communication` → `ts/foundation` has 271 (field dependency)

> **Assessment (gpt-6-luna):** The evidence points to a highly cyclic module structure in which the foundation layer depends on feature-level modules; for example, its sidebar types import and expose `StudentExam` from exam [`sidebar.ts:6-7`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/foundation/types/sidebar.ts#L6-L7), [`sidebar.ts:141`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/foundation/types/sidebar.ts#L141). This coupling makes changes harder to isolate because modifying a feature contract can affect foundation and participate in the wider dependency cycle. Start by tracing the single foundation → exam import and assess how to remove that boundary dependency, such as by relocating the shared contract to an appropriately neutral module.
>
> Checked: 2 cited line ranges exist in the code it was shown; the named class exists; no numbers to check.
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
- hotspot #1 of 6,728 files (changes × size)
- most complex of its 71 functions: constructor (complexity 60, lines 523–795); handleKey (complexity 13, lines 1275–1308); filterSessionsBetween (complexity 12, lines 1477–1503)
- 3 of its 35 changes in the last year were bug fixes (9%, by commit message)
- has no class doc comment; 11 of its 32 public methods are documented (34%, overrides and lifecycle hooks not counted)
- methods share little state: 5% of method pairs use a common field (TCC); 44 of 146 fields are used by at most 2 of 70 methods
- 6 of its 12 injected dependencies serve at most 2 methods: alertService only in onDeleteSession; clipboard only in fallbackCopy; confirmationService only in onDeleteSession
- methods fall into 7 groups that share no fields (LCOM4 16): 30 methods using aboutIrisModalVisible, acceptButton, accountService; 17 methods using anchoredMessageId, displayedLiveAssistantDraftText, draftSwapScrollRafId; 6 methods using clipboard, copiedMessageKey, copyResetTimeoutId
- usually changes together with IrisChatService (21×), AbstractIrisChatSessionService (8×), ChatHistoryItemComponent (7×)

> **Assessment (gpt-6-luna):** This is a high-churn, low-cohesion component combining distinct responsibilities, including live-draft animation and scrolling, alongside chat and session handling; its large constructor and high complexity add to the change risk. Because these concerns change independently, modifying one can require navigating unrelated logic and increase the chance of regressions; first extract the live-draft animation and anchoring behavior into a focused unit.
>
> Checked: 2 cited line ranges exist in the code it was shown; no numbers to check.
>
> Cited: `iris-base-chatbot.component.ts:523-800`, `iris-base-chatbot.component.ts:1063-1190`

Code: [`iris-base-chatbot.component.ts:150-1557`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/iris/overview/base-chatbot/iris-base-chatbot.component.ts#L150-L1557), [`iris-base-chatbot.component.ts:523-795`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/iris/overview/base-chatbot/iris-base-chatbot.component.ts#L523-L795), [`iris-base-chatbot.component.ts:1275-1308`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/iris/overview/base-chatbot/iris-base-chatbot.component.ts#L1275-L1308) and 1 more

### 8. ProgrammingExerciseUpdateComponent: 1,566 LOC changed 33× in the last year

**HIGH** · Hotspot · score 14.3

- changed in 33 commits in the last 12 months (782 lines touched)
- 1,566 lines of code, cyclomatic complexity 473
- 67 authors over its lifetime, used by 1 class
- hotspot #2 of 6,728 files (changes × size)
- most complex of its 93 functions: ngOnInit (complexity 27, lines 603–699); validateExercisePackageName (complexity 17, lines 1541–1598); persistExercise (complexity 15, lines 946–1001)
- 4 of its 33 changes in the last year were bug fixes (12%, by commit message)
- has no class doc comment; 15 of its 34 public methods are documented (44%, overrides and lifecycle hooks not counted)
- methods share little state: 5% of method pairs use a common field (TCC); 67 of 101 fields are used by at most 2 of 85 methods
- 15 of its 21 injected dependencies serve at most 2 methods: calendarService only in onSaveSuccess; destroyRef only in revalidateGenerationContents; exerciseService only in loadCourseExerciseCategories
- usually changes together with ProgrammingExercise (32×), ProgrammingExerciseService (28×), ModelingExerciseUpdateComponent (25×)

> **Assessment (gpt-6-luna):** The evidence points to a low-cohesion, high-complexity component combining initialization, persistence, and validation responsibilities, with the validation methods forming a clear extraction candidate [`programming-exercise-update.component.ts:603`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/programming/manage/update/programming-exercise-update.component.ts#L603); [`programming-exercise-update.component.ts:946`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/programming/manage/update/programming-exercise-update.component.ts#L946); [`programming-exercise-update.component.ts:1337-1691`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/programming/manage/update/programming-exercise-update.component.ts#L1337-L1691). Because this large, frequently changed component has complex behavior, changes risk interacting with unrelated responsibilities and introducing regressions; start by extracting the validation methods into a focused validator and test that boundary.
>
> Checked: 3 cited line ranges exist in the code it was shown; no numbers to check.
>
> Cited: `programming-exercise-update.component.ts:603`, `programming-exercise-update.component.ts:946`, `programming-exercise-update.component.ts:1337-1691`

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
- hotspot #3 of 6,728 files (changes × size)
- most complex of its 53 functions: ngOnInit (complexity 19, lines 306–490); save (complexity 17, lines 648–702)
- 4 of its 25 changes in the last year were bug fixes (16%, by commit message)
- has no class doc comment; 26 of its 38 public methods are documented (68%, overrides and lifecycle hooks not counted)
- methods share little state: 21% of method pairs use a common field (TCC); 44 of 73 fields are used by at most 2 of 51 methods
- 14 of its 15 injected dependencies serve at most 2 methods: accountService only in ngOnInit; activatedRoute only in ngOnInit; competencyOrchestrationApiService only in ngOnInit
- usually changes together with Course (25×), Course (22×), Constants (11×)

> **Assessment (gpt-6-luna):** This points to a low-cohesion, oversized component: it combines form handling and validation with save orchestration and organization synchronization, while the measured method pairs share little state (lines 558–620 and 648–759). Because it is also large, complex, and frequently changed, edits are harder to isolate and more likely to interact; first extract the save and organization-synchronization flow into a dedicated service, leaving the component to coordinate the UI.
>
> Checked: 2 cited line ranges exist in the code it was shown; all 2 numbers found in the facts or code.
>
> Cited: `course-update.component.ts:558-620`, `course-update.component.ts:648-759`

Code: [`course-update.component.ts:148-1129`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/course/manage/update/course-update.component.ts#L148-L1129), [`course-update.component.ts:306-490`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/course/manage/update/course-update.component.ts#L306-L490), [`course-update.component.ts:648-702`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/course/manage/update/course-update.component.ts#L648-L702)

## Start here

Where a newcomer should look first, per language. Core modules are used by the most other modules and depend on few themselves (instability ≤ 0.5).

**TypeScript**: 38 modules, 2,422 files, 346,419 lines of code

- Core, used by the most other modules:
  - `ts/foundation`, used by 33 modules: Provides shared utilities, UI elements, services, and models.
  - `ts/packages/tum-aet-ui`, used by 33 modules: Provides reusable buttons, tooltips, inputs, messages, tables, dialogs, and related UI components.
  - `ts/core`, used by 31 modules: Provides account and profile services, shared application services, models, components, and routes.
  - `ts/exercise`, used by 26 modules: Provides exercise, submission, result, and participation models, services, and components.
- Largest feature modules:
  - `ts/course`, 31,209 LOC: Provides course models, management services, course navigation, and course components.
  - `ts/programming`, 29,705 LOC: Supports programming exercises and submissions, including code editing, tests, build configuration, and participation services.
  - `ts/exam`, 24,895 LOC: Provides exam and participation models, management services, and exam components.
  - `ts/communication`, 23,092 LOC: Provides conversation and post models, communication services, and chat components.
- Most changed in the last year: `ts/course` (500 file changes), `ts/exercise` (490 file changes), `ts/programming` (462 file changes)
- Strongest connections: `ts/admin` → `ts/packages/tum-aet-ui` (510 imports), `ts/course` → `ts/foundation` (474 imports), `ts/exercise` → `ts/foundation` (471 imports)

**Java**: 36 modules, 4,306 files, 305,934 lines of code

- Core, used by the most other modules:
  - `java/core`, used by 33 modules: Provides shared domain, repository, service, configuration, and DTO infrastructure, including authorization and feature-usage types.
  - `java/course`, used by 28 modules: Manages course domain types, configuration, services, repositories, and course-related DTOs and web endpoints.
  - `java/account`, used by 27 modules: Manages users, organizations, authorities, user preferences, account creation, login, and user activity.
  - `java/exercise`, used by 27 modules: Provides exercise, participation, submission, and team types, with related repositories, services, DTOs, and web endpoints.
- Largest feature modules:
  - `java/hyperion`, 41,906 LOC: Provides Hyperion generation, prompt, chat, verification, and job services with related configuration, domain types, and DTOs.
  - `java/programming`, 24,740 LOC: Provides programming exercises, submissions, repositories, and related services, web endpoints, and data transfer objects.
  - `java/assessment`, 15,987 LOC: Models and manages assessment results, feedback, grading criteria, grading scales, and complaints.
  - `java/atlas`, 15,010 LOC: Models and manages course competencies, prerequisites, learning-object links, and competency progress.
- Web API: `java/programming` (153 endpoints), `java/admin` (100 endpoints), `java/exam` (93 endpoints)
- Most changed in the last year: `java/core` (579 file changes), `java/programming` (549 file changes), `java/exercise` (447 file changes)
- Strongest connections: `java/programming` → `java/core` (601 imports), `java/assessment` → `java/core` (396 imports), `java/exercise` → `java/core` (366 imports)

## Main modules

The 15 largest of 74 modules. Depends on / used by count other modules; instability is depends-on / (depends-on + used-by), 0 = stable core, 1 = leaf. Documented is the share of public methods with a doc comment (overrides and lifecycle hooks not counted).

| Module | What it does | Files | LOC | Depends on | Used by | Instability | Commits (12 mo) | Documented |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `java/hyperion` | Provides Hyperion generation, prompt, chat, verification, and job services with related configuration, domain types, and DTOs. | 411 | 41,906 | 19 | 4 | 0.83 | 365 | 56% |
| `ts/course` | Provides course models, management services, course navigation, and course components. | 158 | 31,209 | 30 | 26 | 0.54 | 500 | 39% |
| `ts/exercise` | Provides exercise, submission, result, and participation models, services, and components. | 204 | 29,808 | 22 | 26 | 0.46 | 490 | 61% |
| `ts/programming` | Supports programming exercises and submissions, including code editing, tests, build configuration, and participation services. | 195 | 29,705 | 20 | 17 | 0.54 | 462 | 56% |
| `java/core` | Provides shared domain, repository, service, configuration, and DTO infrastructure, including authorization and feature-usage types. | 530 | 28,613 | 25 | 33 | 0.43 | 579 | 67% |
| `ts/exam` | Provides exam and participation models, management services, and exam components. | 139 | 24,895 | 18 | 14 | 0.56 | 329 | 57% |
| `java/programming` | Provides programming exercises, submissions, repositories, and related services, web endpoints, and data transfer objects. | 267 | 24,740 | 21 | 22 | 0.49 | 549 | 59% |
| `ts/communication` | Provides conversation and post models, communication services, and chat components. | 119 | 23,092 | 15 | 9 | 0.62 | 280 | 47% |
| `ts/quiz` | Supports quiz exercises, question and answer models, submissions, and quiz-related components. | 115 | 21,057 | 14 | 7 | 0.67 | 253 | 76% |
| `java/exercise` | Provides exercise, participation, submission, and team types, with related repositories, services, DTOs, and web endpoints. | 248 | 19,985 | 24 | 27 | 0.47 | 447 | 60% |
| `ts/admin` | Provides administration models, services, components, and routes. | 127 | 18,327 | 15 | 10 | 0.60 | 247 | 65% |
| `ts/lecture` | Manages lectures, lecture units, attachments, and related UI. | 81 | 17,590 | 14 | 7 | 0.67 | 237 | 42% |
| `java/assessment` | Models and manages assessment results, feedback, grading criteria, grading scales, and complaints. | 216 | 15,987 | 17 | 22 | 0.44 | 273 | 52% |
| `java/atlas` | Models and manages course competencies, prerequisites, learning-object links, and competency progress. | 216 | 15,010 | 15 | 17 | 0.47 | 361 | 55% |
| `ts/hyperion` | Provides services, models, and components for exercise and quiz question generation. | 64 | 14,844 | 14 | 8 | 0.64 | 82 | 55% |

Module descriptions are written by an LLM from class names, roles and dependencies only.

## Change activity

Monthly averages for the 24 months before 2025-03-01 and the 21 months since. Details and drift analysis on the bonus page.

| | Before | Since |
|---|---:|---:|
| Commits per month | 120 | 152 |
| Code lines added per month | 16,431 | 47,326 |
| Test lines added per month | 10,712 | 45,954 |
| Commit size, 90th percentile (lines) | 763 | 1,454 |
| Commits over 1,000 lines per month | 5.9 | 16.4 |

96 of 12,703 commits name an AI tool in their metadata (claude 84, copilot 7, coderabbit 4, jules 2, cursor 1). That is a lower bound: most AI-assisted commits carry no marker.
Agent instruction files: 16, the first (`AGENTS.md`) added 2025-12-12.

## Before and after 2025-03-01

Same analysis on `93eba08` (2025-02-28) and `d8fc451` (2026-11-27): 346,505 → 652,353 lines of code, 52 → 74 modules, 20,558 → 41,050 dependencies. Signals, not proof; code is described as changed since the cutoff, never as written by AI.

| Change | Measured | Against the pull requests' goals |
|---|---|---|
| New module `java/hyperion`: 41,906 LOC since the cutoff | Neutral | **Unclear**: A new 41,906-LOC module used by four modules but depending on 19 could represent useful consolidation or a tightly coupled component. The stated goals of PRs #14726 and #14656 concern LLM configuration and cost tracking, and PR #14417 adds agent access, but the evidence does not show how Hyperion relates to those goals or whether its dependencies are appropriate. ([#14726](https://github.com/ls1intum/Artemis/pull/14726), [#14656](https://github.com/ls1intum/Artemis/pull/14656), [#14417](https://github.com/ls1intum/Artemis/pull/14417)) |
| `java/core` grew from 11,464 to 28,613 LOC (+150%) | Neutral | **Unclear**: Core now serves 8 more modules, and the cited work adds agent and VCS capabilities plus library-maintenance changes that could reasonably account for some growth (#14810, #14809, #14785). But 150% LOC growth alongside only modest increases in module use and dependencies does not reveal whether the expanded functionality is well-factored or whether core has accumulated excess responsibility. ([#14810](https://github.com/ls1intum/Artemis/pull/14810), [#14809](https://github.com/ls1intum/Artemis/pull/14809), [#14785](https://github.com/ls1intum/Artemis/pull/14785)) |
| `ts/hyperion` grew from 105 to 14,844 LOC | Neutral |  |
| New module `ts/packages/tum-aet-ui`: 13,679 LOC since the cutoff | Neutral |  |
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
| AttachmentVideoUnitComponent: hotspot rank 598 → 20 | Degradation |  |
| ExamStudentsComponent: hotspot rank 286 → 34 | Degradation |  |
| IrisChatService: hotspot rank 221 → 10 | Degradation |  |
| CodeEditorInstructorAndEditorContainerComponent: hotspot rank 171 → 11 | Degradation |  |
| Commits per month: 120 → 152 | Neutral |  |
| Code lines added per month: 16,431 → 47,326 | Neutral |  |
| Commit size, 90th percentile (lines): 763 → 1,454 | Degradation |  |
| Commits over 1,000 lines per month: 5.9 → 16.4 | Degradation |  |
| Test lines added per code line: 0.65 → 0.97 | Improvement |  |
| Commits naming an AI tool: 0.0% → 3.0% | Neutral |  |
| Commits that fix bugs (by message): 26.0% → 23.7% | Neutral |  |
| 137 of the 339 largest files (≥ 381 LOC) were created after 2025-03-01 | Neutral |  |
| Duplicated code: 2.6% → 0.7% | Improvement |  |
| Documented public methods in the most-used classes: 44.6% → 49.1% | Improvement |  |
| Endpoints with no declared authorization: 0.0% → 0.2% | Neutral |  |

## More findings

35 × Class cycle, 5 × Duplication, 2 × Endpoint authorization, 21 × God class, 37 × Hotspot, 4 × Layer violation.

| # | Severity | Type | Finding | Where |
|---|---|---|---|---|
| 11 | LOW | Layer violation | Most web classes (70%) use repositories directly, bypassing services | [`ProgrammingExerciseRetrievalResource.java:24`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/programming/web/ProgrammingExerciseRetrievalResource.java#L24) |
| 12 | HIGH | Hotspot | QuizExerciseUpdateComponent: 1,662 LOC changed 25× in the last year | [`quiz-exercise-update.component.ts:125-1039`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/quiz/manage/update/quiz-exercise-update.component.ts#L125-L1039) |
| 13 | HIGH | Hotspot | NavbarComponent: 1,411 LOC changed 28× in the last year | [`navbar.component.ts:100-1092`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/core/navbar/navbar.component.ts#L100-L1092) |
| 14 | HIGH | God class | StudentParticipationRepository: 61 dependents, 1,676 LOC, changed 23× in the last year | [`StudentParticipationRepository.java:61-2382`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/exercise/repository/StudentParticipationRepository.java#L61-L2382) |
| 15 | HIGH | God class | UserRepository: 284 dependents, 1,144 LOC, changed 33× in the last year | [`UserRepository.java:73-1891`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/account/repository/UserRepository.java#L73-L1891) |
| 16 | HIGH | Class cycle | 35 classes in one dependency cycle; shortest loop CourseNotification → AllActivityUserCourseNotificationSettingPreset → AddedToChannelNotification → CourseNotification | [`CourseNotification.java:10`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/notification/domain/course_notifications/CourseNotification.java#L10) |
| 17 | HIGH | Hotspot | ExamParticipationComponent: 1,367 LOC changed 25× in the last year | [`exam-participation.component.ts:105-1466`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/exam/overview/exam-participation/exam-participation.component.ts#L105-L1466) |
| 18 | HIGH | Hotspot | QuizParticipationComponent: 1,404 LOC changed 24× in the last year | [`quiz-participation.component.ts:90-1266`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/quiz/overview/participation/quiz-participation.component.ts#L90-L1266) |
| 19 | HIGH | Class cycle | 4 classes in one dependency cycle; shortest loop AdminUserService → UserManagementComponent → AdminUserService | [`admin-user.service.ts:9`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/account/user/shared/admin-user.service.ts#L9) |
| 20 | HIGH | Hotspot | IrisChatService: 1,038 LOC changed 28× in the last year | [`iris-chat.service.ts:55-1446`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/iris/overview/services/iris-chat.service.ts#L55-L1446) |
| 21 | HIGH | Hotspot | CodeEditorInstructorAndEditorContainerComponent: 1,260 LOC changed 23× in the last year | [`code-editor-instructor-and-editor-container.component.ts:124-1129`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/programming/manage/code-editor/instructor-and-editor-container/code-editor-instructor-and-editor-container.component.ts#L124-L1129) |
| 22 | MEDIUM | Class cycle | 6 classes in one dependency cycle; shortest loop CourseLectureDetailsComponent → LectureUnitService → CourseLectureDetailsComponent | [`course-lecture-details.component.ts:20`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/lecture/overview/course-lectures/details/course-lecture-details.component.ts#L20) |
| 23 | HIGH | Hotspot | ExamService: 1,258 LOC changed 22× in the last year | [`ExamService.java:140-1910`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/exam/service/ExamService.java#L140-L1910) |
| 24 | HIGH | Hotspot | DragAndDropQuestionEditComponent: 1,916 LOC changed 14× in the last year | [`drag-and-drop-question-edit.component.ts:107-1135`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/webapp/app/quiz/manage/drag-and-drop-question/drag-and-drop-question-edit.component.ts#L107-L1135) |
| 25 | MEDIUM | Class cycle | 6 classes in one dependency cycle; shortest loop AtlasAgentService → AtlasAgentToolsService → AtlasAgentService | [`AtlasAgentService.java:122`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/atlas/service/AtlasAgentService.java#L122) |
| 26 | HIGH | God class | ProgrammingExerciseRepository: 107 dependents, 789 LOC, changed 20× in the last year | [`ProgrammingExerciseRepository.java:55-1415`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/programming/repository/ProgrammingExerciseRepository.java#L55-L1415) |
| 27 | MEDIUM | Layer violation | 6 service classes depend on the web layer | [`AccountService.java:21`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/account/service/AccountService.java#L21) |
| 28 | MEDIUM | Class cycle | 19 classes in one dependency cycle; shortest loop GenerationWorkspace → ExerciseIntegrityGate → GenerationWorkspace | [`GenerationWorkspace.java:31`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/hyperion/service/worker/toolchain/javagradle/workspace/GenerationWorkspace.java#L31) |
| 29 | HIGH | God class | ExerciseRepository: 90 dependents, 630 LOC, changed 14× in the last year | [`ExerciseRepository.java:41-996`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/exercise/repository/ExerciseRepository.java#L41-L996) |
| 30 | HIGH | God class | Exercise: 293 dependents, 620 LOC, changed 14× in the last year | [`Exercise.java:75-960`](https://github.com/ls1intum/Artemis/blob/d8fc4519563de28366e80edd77d2020a2c7a5157/src/main/java/de/tum/cit/aet/artemis/exercise/domain/Exercise.java#L75-L960) |

84 more in `findings.json`.

## LLM usage for this analysis

Model `gpt-6-luna` through the CHECK24 gateway. Everything else above is computed without an LLM.

| Step | Requests | Input tokens | Output tokens (reasoning) | Cost |
|---|---:|---:|---:|---:|
| Headline assessments | 10 | 13,392 | 4,680 (2,740) | $0.0047 |
| Module descriptions | 8 | 10,873 | 4,106 (2,164) | $0.0041 |
| Before/after verdicts | 8 | 5,475 | 2,974 (2,259) | $0.0024 |
| Total | 26 | 29,740 | 11,760 (7,163) | $0.0112 |

Answers are cached per request, so rerunning the same commit makes no new calls.

## How this was produced

- Inventory: `scc` per file; tests, generated code, vendored and build output, assets and docs excluded.
- Dependencies: tree-sitter parse of Java and TypeScript imports, resolved to files.
- Module descriptions: one sentence per module by an LLM, from class names, roles and dependencies only.
- History: one `git log --numstat` pass, renames followed.
- Score: severity weight × (1 + ln(1 + LOC/1000)) × (1 + ln(1 + recent commits/10)); the top 10 holds only high or medium findings, at most 2 module cycles, 2 layer violations and 3 of each other type.
- Every number in an assessment is checked against the facts and code lines the model was given; any that are not found are listed under the assessment. Cited lines are checked the same way.
- Rerunning on the same commit gives the same report.
