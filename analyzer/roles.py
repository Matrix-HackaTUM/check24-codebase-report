import re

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


GENERIC_MARKERS = (
    ({"route", "get", "post", "put", "delete", "patch", "api_view", "action", "websocket", "apicontroller",
      "controller", "restcontroller", "httpget", "httppost", "httpput", "httpdelete", "requestmapping",
      "getmapping", "postmapping", "putmapping", "deletemapping", "path", "endpoint"}, "web"),
    ({"service", "injectable", "component"}, "service"),
    ({"repository"}, "repository"),
    ({"entity", "table", "document", "embeddable"}, "domain"),
    ({"configuration", "configurationproperties"}, "config"),
)
GENERIC_BASES = (
    ({"controller", "controllerbase", "apiview", "view", "viewset", "modelviewset", "genericapiview", "resource",
      "methodview", "basecontroller", "apicontroller"}, "web"),
    ({"dbcontext", "repository", "crudrepository", "jparepository", "baserepository"}, "repository"),
    ({"model", "declarativebase", "document", "entity", "aggregateroot"}, "domain"),
    ({"basemodel", "schema", "serializer", "modelserializer", "dataclass"}, "dto"),
    ({"basesettings", "appconfig"}, "config"),
)
GENERIC_NAMES = (
    (("controller", "controllers", "handler", "handlers", "view", "views", "router", "routes", "routers", "endpoint",
      "endpoints", "resource", "resources"), "web"),
    (("service", "services", "usecase", "usecases", "interactor"), "service"),
    (("repository", "repositories", "repo", "repos", "dao", "store", "stores"), "repository"),
    (("model", "models", "entity", "entities", "domain"), "domain"),
    (("dto", "dtos", "schema", "schemas", "serializer", "serializers"), "dto"),
    (("config", "configs", "settings", "configuration"), "config"),
)
GENERIC_FOLDERS = (
    ({"controllers", "handlers", "views", "routes", "routers", "endpoints", "delivery", "http", "rest", "web"}, "web"),
    ({"services", "service", "usecase", "usecases", "application"}, "service"),
    ({"repositories", "repository", "repo", "dao", "persistence", "store", "storage"}, "repository"),
    ({"models", "model", "entities", "entity", "domain"}, "domain"),
    ({"dto", "dtos", "schemas", "serializers"}, "dto"),
    ({"config", "configs", "settings", "configuration"}, "config"),
)
FOLDER_DEPTH = 2
WORD = re.compile(r"[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])")


def role_of(lang: str, path: str, primary: dict | None, package: str, markers: list[str] = (),
            types: list[dict] = ()) -> str:
    annotations = set(primary.get("annotations", [])) if primary else set()
    if lang == "java":
        return _java_role(path, primary, annotations, package)
    if lang == "ts":
        return _ts_role(path, primary, annotations)
    return _generic_role(path, markers, types)


def _generic_role(path: str, markers, types) -> str:
    marks = {m.rsplit(".", 1)[-1].lower() for m in markers}
    for names, role in GENERIC_MARKERS:
        if marks & names:
            return role
    bases = {b.rsplit(".", 1)[-1].lower() for t in types for b in t.get("extends", [])}
    for names, role in GENERIC_BASES:
        if bases & names:
            return role
    stem = path.rsplit("/", 1)[-1].rsplit(".", 1)[0]
    words = [w.lower() for w in WORD.findall(stem)] or [stem.lower()]
    for suffixes, role in GENERIC_NAMES:
        if words[-1] in suffixes:
            return role
    for segment in reversed(path.lower().split("/")[:-1][-FOLDER_DEPTH:]):
        for names, role in GENERIC_FOLDERS:
            if segment in names:
                return role
    return "other"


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
