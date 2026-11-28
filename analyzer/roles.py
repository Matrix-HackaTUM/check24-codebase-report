JAVA_ANNOTATION_ROLES = (
    ({"RestController", "Controller", "ControllerAdvice", "RestControllerAdvice", "Path"}, "web"),
    ({"Repository"}, "repository"),
    ({"Entity", "Embeddable", "MappedSuperclass", "Document", "Table"}, "domain"),
    ({"Service"}, "service"),
    ({"Configuration", "EnableWebSecurity"}, "config"),
    ({"Component"}, "component"),
)
JAVA_PACKAGE_ROLES = (
    ({"web", "rest", "resource", "resources", "controller", "controllers", "endpoint", "endpoints"}, "web"),
    ({"repository", "repositories"}, "repository"),
    ({"service", "services"}, "service"),
    ({"domain", "entity", "entities", "model", "models"}, "domain"),
    ({"dto", "dtos"}, "dto"),
    ({"config", "configuration"}, "config"),
)
JAVA_NAME_ROLES = (
    (("Resource", "Endpoint", "Controller"), "web"),
    (("Repository", "Dao"), "repository"),
    (("Service", "ServiceImpl"), "service"),
    (("DTO", "Dto", "Representation"), "dto"),
    (("Provider", "ProviderFactory", "Factory"), "component"),
    (("Entity",), "domain"),
)
TS_DECORATOR_ROLES = (
    ({"Component"}, "component"),
    ({"Injectable"}, "service"),
    ({"Directive", "Pipe"}, "ui"),
    ({"NgModule"}, "module"),
)
TS_SUFFIX_ROLES = (
    ((".component.ts", ".component.tsx"), "component"),
    ((".service.ts",), "service"),
    ((".model.ts", ".models.ts", ".entity.ts"), "model"),
    ((".route.ts", ".routes.ts", ".routing.ts"), "routes"),
    ((".directive.ts", ".pipe.ts"), "ui"),
    ((".module.ts",), "module"),
)

ROLES = ("web", "api", "service", "repository", "domain", "dto", "config", "component", "ui", "model", "routes", "module", "other")


def role_of(lang: str, path: str, primary: dict | None, package: str) -> str:
    annotations = set(primary.get("annotations", [])) if primary else set()
    if lang == "java":
        return _java_role(path, primary, annotations, package)
    return _ts_role(path, primary, annotations)


def _java_role(path: str, primary: dict | None, annotations: set, package: str) -> str:
    name = primary["name"] if primary else ""
    if name.endswith("Api") and "Path" not in annotations and "RestController" not in annotations:
        return "api"
    for names, role in JAVA_ANNOTATION_ROLES:
        if annotations & names:
            return role
    extends = set(primary.get("extends", [])) if primary else set()
    if primary and primary["kind"] == "interface" and any(e.endswith("Repository") for e in extends):
        return "repository"
    for suffixes, role in JAVA_NAME_ROLES:
        if name.endswith(suffixes):
            return role
    for segment in reversed(package.split(".")):
        for names, role in JAVA_PACKAGE_ROLES:
            if segment in names:
                return role
    return "other"


def _ts_role(path: str, primary: dict | None, annotations: set) -> str:
    for names, role in TS_DECORATOR_ROLES:
        if annotations & names:
            return role
    for suffixes, role in TS_SUFFIX_ROLES:
        if path.endswith(suffixes):
            return role
    filename = path.rsplit("/", 1)[-1]
    if path.endswith(".tsx") and filename[:1].isupper():
        return "component"
    if "/models/" in path or "/entities/" in path:
        return "model"
    return "other"
