import re

VENDOR_DIRS = {"node_modules", "vendor", "third_party", "bower_components"}
BUILD_DIRS = {"build", "dist", "target", "out", "coverage", ".gradle", ".angular", ".next", ".nuxt", ".cache"}
TEST_DIRS = {
    "test", "tests", "__tests__", "__mocks__", "e2e", "cypress", "playwright", "testfixtures", "jmh",
    "testsuite", "test-framework", "testframework", "integration-tests", "test-utils", "testutils",
    "semgrep",
}
ASSET_DIRS = {"assets", "fonts", "images", "img"}
DOC_DIRS = {"docs", "documentation"}
EXAMPLE_DIRS = {"examples", "example", "samples", "sample", "demo", "demos"}
GENERATED_DIRS = {"generated", "__generated__"}
CI_DIRS = {".github", ".gitlab", ".circleci"}
TEMPLATE_PATHS = ("src/main/resources/templates/",)
PRODUCTION_ROOT = "src/main/"

TEST_FILE = re.compile(
    r"(\.(spec|test)\.[cm]?[jt]sx?$)|((Test|Tests|IT|TestCase)\.(java|kt|cs|scala|swift|php)$)"
    r"|(_test\.(go|py|rb|c|cc|cpp|exs?)$)|(^test_.+\.py$)|(_spec\.rb$)|(^conftest\.py$)"
)
GENERATED_FILE = re.compile(r"(\.min\.(js|css)$)|(\.generated\.\w+$)|(_pb2\.py$)|(\.pb\.go$)")
TOOL_CONFIG = re.compile(
    r"^(eslint|prettier|webpack|vite|vitest|rollup|jest|karma|babel|postcss|tailwind|stylelint|commitlint|"
    r"playwright|cypress|esbuild|tsup|lint-staged|metro|gulpfile|gruntfile)([.-][\w.-]*)?\.[cm]?[jt]s$",
    re.IGNORECASE,
)

NON_CODE_LANGUAGES = {
    "JSON", "JSONL", "YAML", "XML", "XML Schema", "SVG", "Markdown", "Plain Text", "Text", "CSV",
    "License", "gitignore", "Docker ignore", "Properties File", "ReStructuredText", "AsciiDoc",
    "TOML", "Jupyter", "Patch", "INI", "Batch", "Gemfile", "Lockfile",
}

DIR_RULES = (
    ("vendor", VENDOR_DIRS),
    ("build", BUILD_DIRS),
    ("generated", GENERATED_DIRS),
    ("test", TEST_DIRS),
    ("asset", ASSET_DIRS),
    ("docs", DOC_DIRS),
    ("example", EXAMPLE_DIRS),
    ("ci", CI_DIRS),
)


def exclusion_reason(path: str, language: str) -> str | None:
    if path.startswith(TEMPLATE_PATHS):
        return "template"
    production = path.startswith(PRODUCTION_ROOT) or f"/{PRODUCTION_ROOT}" in path
    parts = [p.lower() for p in path.split("/")[:-1]]
    module_parts = parts[:_source_root(parts)] if production else parts
    for reason, dirs in DIR_RULES:
        scope = module_parts if reason in ("build", "test", "example") else parts
        if any(p in dirs for p in scope):
            return reason
    filename = path.rsplit("/", 1)[-1]
    if not production and any("template" in p for p in parts):
        return "template"
    if TEST_FILE.search(filename) and not (production and filename.endswith(".java")):
        return "test"
    if GENERATED_FILE.search(filename):
        return "generated"
    if TOOL_CONFIG.match(filename):
        return "build"
    if language in NON_CODE_LANGUAGES:
        return "non-code"
    return None


def _source_root(parts: list[str]) -> int:
    for i in range(len(parts) - 1):
        if parts[i] == "src" and parts[i + 1] == "main":
            return i
    return len(parts)


def scc_exclude_dirs() -> list[str]:
    return sorted(VENDOR_DIRS)
