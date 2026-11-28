import posixpath
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from analyzer.common import common_root
from analyzer.tsconfig import TsConfig, load_jsonc, load_tsconfig

TS_PROBE_SUFFIXES = ("", ".ts", ".tsx", ".d.ts", "/index.ts", "/index.tsx")
NODE_BUILTINS = {
    "assert", "buffer", "child_process", "crypto", "events", "fs", "http", "https", "net", "os",
    "path", "process", "readline", "stream", "tls", "url", "util", "worker_threads", "zlib",
}


class JavaResolver:
    def __init__(self, parsed: dict[str, dict], repo_paths: set[str]):
        self.classes: dict[str, str] = {}
        self.package_types: dict[str, dict[str, str]] = defaultdict(dict)
        for path, info in parsed.items():
            pkg = info["package"]
            for t in info["types"]:
                fqn = f"{pkg}.{t['name']}" if pkg else t["name"]
                self.classes.setdefault(fqn, path)
                if "." not in t["name"]:
                    self.package_types[pkg].setdefault(t["name"], path)
        self.packages = {info["package"] for info in parsed.values()}
        self.root = ".".join(common_root([info["package"].split(".") for info in parsed.values() if info["package"]]))
        self.excluded = {
            _java_fqn(p) for p in repo_paths if p.endswith(".java") and p not in parsed and _java_fqn(p)
        }

    def resolve(self, path: str, info: dict) -> list[dict]:
        edges = []
        imported = set()
        for imp in info["imports"]:
            for target, status in self._resolve_import(imp["spec"], info["refs"]):
                edges.append({**imp, "target": target, "status": status})
                if target:
                    imported.add(target)
        own = self.package_types.get(info["package"], {})
        for name, line in sorted(info["refs"].items()):
            target = own.get(name)
            if target and target != path and target not in imported:
                imported.add(target)
                edges.append({"spec": name, "line": line, "kind": "same_package", "target": target, "status": "internal"})
        return edges

    def _resolve_import(self, spec: str, refs: dict) -> list[tuple[str | None, str]]:
        if spec.endswith(".*"):
            name = spec[:-2]
            if name in self.package_types:
                hits = sorted({self.package_types[name][r] for r in refs if r in self.package_types[name]})
                return [(t, "internal") for t in hits] or [(None, "internal-unused")]
        else:
            name = spec
        parts = name.split(".")
        for i in range(len(parts), 0, -1):
            target = self.classes.get(".".join(parts[:i]))
            if target:
                return [(target, "internal")]
        for i in range(len(parts), 0, -1):
            if ".".join(parts[:i]) in self.excluded:
                return [(None, "excluded")]
        in_root = bool(self.root) and (name + ".").startswith(self.root + ".")
        if in_root and any(".".join(parts[:i]) in self.packages for i in (len(parts) - 1, len(parts) - 2)):
            return [(None, "generated" if _looks_generated(parts) else "unresolved")]
        return [(None, "external")]


def _looks_generated(parts: list[str]) -> bool:
    return (
        parts[-1].endswith("_")
        or parts[-1].endswith(("Protos", "Grpc", "OuterClass"))
        or any(p in ("gen", "generated") for p in parts[:-1])
    )


def _java_fqn(path: str) -> str | None:
    marker = "/java/"
    idx = path.find(marker)
    if idx == -1:
        return None
    return path[idx + len(marker):-len(".java")].replace("/", ".")


class TsResolver:
    def __init__(self, root: Path, parsed: set[str], repo_paths: set[str]):
        self.root = root
        self.parsed = parsed
        self.repo_paths = repo_paths
        self.config_paths = {p for p in repo_paths if p.rsplit("/", 1)[-1] == "tsconfig.json" and "node_modules/" not in p}
        self.packages: set[str] = set()
        self.workspace: dict[str, tuple[str, dict]] = {}
        self._read_package_jsons()

    def _read_package_jsons(self) -> None:
        for p in sorted(self.repo_paths):
            if p.rsplit("/", 1)[-1] != "package.json" or "node_modules/" in p:
                continue
            try:
                data = load_jsonc(self.root / p)
            except (ValueError, OSError):
                continue
            for key in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
                self.packages.update((data.get(key) or {}).keys())
            if isinstance(data.get("name"), str):
                exports = data.get("exports")
                if isinstance(exports, str):
                    exports = {".": exports}
                self.workspace.setdefault(data["name"], (posixpath.dirname(p), exports or {}))

    def _workspace_target(self, spec: str) -> str | None:
        name = _package_name(spec)
        if name not in self.workspace:
            return None
        pkg_dir, exports = self.workspace[name]
        subpath = "." + spec[len(name):]
        for key, value in exports.items():
            captured = _export_match(key, subpath)
            if captured is None:
                continue
            target = _export_target(value)
            if target:
                hit = self._probe(posixpath.normpath(posixpath.join(pkg_dir, target.replace("*", captured))))
                if hit:
                    return hit
        return self._probe(posixpath.normpath(posixpath.join(pkg_dir, subpath)))

    @lru_cache(maxsize=None)
    def config_for(self, directory: str) -> TsConfig | None:
        candidate = posixpath.join(directory, "tsconfig.json") if directory else "tsconfig.json"
        if candidate in self.config_paths:
            return load_tsconfig(self.root, candidate)
        if not directory:
            return None
        return self.config_for(posixpath.dirname(directory))

    def resolve(self, path: str, info: dict) -> list[dict]:
        return [{**imp, **self._resolve(path, imp["spec"])} for imp in info["imports"]]

    def _resolve(self, path: str, spec: str) -> dict:
        if spec.startswith("."):
            base = posixpath.normpath(posixpath.join(posixpath.dirname(path), spec))
            return self._probe_result(base)
        cfg = self.config_for(posixpath.dirname(path))
        matched, candidates = False, []
        if cfg:
            matched, candidates = cfg.alias_candidates(spec)
            for candidate in candidates:
                hit = self._probe(candidate)
                if hit:
                    return self._status(hit)
            if not matched and cfg.base_url:
                hit = self._probe(posixpath.normpath(posixpath.join(cfg.base_url, spec)))
                if hit:
                    return self._status(hit)
        hit = self._workspace_target(spec)
        if hit:
            return self._status(hit)
        if matched and all("node_modules/" in c for c in candidates):
            return {"target": None, "status": "external"}
        if matched:
            return {"target": None, "status": "unresolved"}
        if _package_name(spec) in self.packages or spec.startswith("node:") or spec in NODE_BUILTINS:
            return {"target": None, "status": "external"}
        return {"target": None, "status": "undeclared"}

    def _probe_result(self, base: str) -> dict:
        hit = self._probe(base)
        return self._status(hit) if hit else {"target": None, "status": "unresolved"}

    def _probe(self, base: str) -> str | None:
        for suffix in TS_PROBE_SUFFIXES:
            if base + suffix in self.repo_paths:
                return base + suffix
        if base.endswith(".js") and base[:-3] + ".ts" in self.repo_paths:
            return base[:-3] + ".ts"
        return None

    def _status(self, target: str) -> dict:
        return {"target": target, "status": "internal" if target in self.parsed else "excluded"}


def _package_name(spec: str) -> str:
    parts = spec.split("/")
    return "/".join(parts[:2]) if spec.startswith("@") else parts[0]


def _export_match(key: str, subpath: str) -> str | None:
    if "*" not in key:
        return "" if key == subpath else None
    prefix, suffix = key.split("*", 1)
    if subpath.startswith(prefix) and subpath.endswith(suffix):
        return subpath[len(prefix):len(subpath) - len(suffix)]
    return None


def _export_target(value) -> str | None:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        for condition in ("source", "import", "default", "types", "require"):
            if condition in value:
                return _export_target(value[condition])
    return None
