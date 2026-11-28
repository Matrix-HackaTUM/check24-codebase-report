import re

from tree_sitter import Language, Parser

from analyzer import generic

JAVA_TYPES = {
    "class_declaration": "class",
    "interface_declaration": "interface",
    "enum_declaration": "enum",
    "record_declaration": "record",
    "annotation_type_declaration": "annotation",
}
JAVA_NO_DESCEND = {"method_declaration", "constructor_declaration", "block", "lambda_expression"}

TS_TYPES = {
    "class_declaration": "class",
    "abstract_class_declaration": "class",
    "interface_declaration": "interface",
    "enum_declaration": "enum",
    "type_alias_declaration": "type",
}

INJECT_ANNOTATIONS = {"Autowired", "Inject", "Resource"}
NARROW_FIELD_METHODS = 2
ENDPOINT_VERBS = {
    "GetMapping": "GET", "PostMapping": "POST", "PutMapping": "PUT", "DeleteMapping": "DELETE",
    "PatchMapping": "PATCH", "RequestMapping": "ANY",
    "GET": "GET", "POST": "POST", "PUT": "PUT", "DELETE": "DELETE", "PATCH": "PATCH", "HEAD": "HEAD",
    "OPTIONS": "OPTIONS",
}
PATH_ANNOTATIONS = {"Path", "GetMapping", "PostMapping", "PutMapping", "DeleteMapping", "PatchMapping", "RequestMapping"}
AUTH_ANNOTATION = re.compile(r"^(?:PreAuthorize|PostAuthorize|Secured|RolesAllowed|PermitAll|DenyAll|Enforce\w+|Internal)$")
AUTH_CALL = re.compile(
    r"^(?:check|verify|enforce|assert|require|ensure)\w*"
    r"(?:Access|Permission|Auth|Role|Admin|Owner|Privilege|Allowed|Manage|View|Query|AtLeast)\w*$"
    r"|^(?:is|has)\w*(?:AtLeast|Admin|Owner|Permission|Authority|Privilege|Role)\w*$"
)
INHERITS_DOC = re.compile(r"^ng[A-Z]\w*$|^(?:equals|hashCode|toString|compareTo|run|call|close)$")
DEPENDENCY_SUFFIXES = ("Service", "Repository", "Api", "Client", "Manager", "Provider", "Gateway", "Template")
TYPE_NODES = {"type_identifier", "generic_type", "scoped_type_identifier"}

_parsers: dict[str, Parser] = {}


def parser_for(lang: str) -> Parser:
    if lang not in _parsers:
        if lang == "java":
            import tree_sitter_java as grammar

            language = Language(grammar.language())
        else:
            import tree_sitter_typescript as grammar

            language = Language(grammar.language_tsx() if lang == "tsx" else grammar.language_typescript())
        _parsers[lang] = Parser(language)
    return _parsers[lang]


def parse_file(job: tuple[str, str, str]) -> tuple[str, dict]:
    rel, abspath, lang = job
    with open(abspath, "rb") as f:
        src = f.read()
    if lang == "java":
        return rel, parse_java(src)
    if lang == "ts":
        return rel, parse_ts(src, tsx=rel.endswith(".tsx"))
    if generic.precision(lang) == "names":
        return rel, generic.parse(src, lang)
    return rel, generic.files_only()


def _text(src: bytes, node) -> str:
    return src[node.start_byte:node.end_byte].decode("utf-8", errors="replace")


def _line(node) -> int:
    return node.start_point[0] + 1


def _span(node) -> tuple[int, int]:
    return node.start_point[0] + 1, node.end_point[0] + 1


def parse_java(src: bytes) -> dict:
    root = parser_for("java").parse(src).root_node
    package = ""
    imports = []
    for node in root.children:
        if node.type == "package_declaration":
            package = "".join(_text(src, node)[len("package"):].rstrip(";").split())
        elif node.type == "import_declaration":
            imports.append(_java_import(src, node))

    types: list[dict] = []
    _java_types(src, root, "", types)
    return {"package": package, "imports": imports, "types": types, "refs": _java_refs(src, root)}


def _java_import(src: bytes, node) -> dict:
    body = _text(src, node)[len("import"):].strip().rstrip(";").strip()
    kind = "import"
    if body.startswith("static"):
        kind = "static"
        body = body[len("static"):]
    return {"spec": "".join(body.split()), "line": _line(node), "kind": kind}


def _java_types(src: bytes, node, prefix: str, out: list) -> None:
    for child in node.children:
        if child.type in JAVA_TYPES:
            name_node = child.child_by_field_name("name")
            if name_node is None:
                continue
            name = prefix + _text(src, name_node)
            start, end = _span(child)
            out.append({
                "name": name, "kind": JAVA_TYPES[child.type], "start_line": start, "end_line": end,
                **_java_type_detail(src, child),
            })
            _java_types(src, child, name + ".", out)
        elif child.type not in JAVA_NO_DESCEND:
            _java_types(src, child, prefix, out)


def _has_doc(src: bytes, node) -> bool:
    if node.parent is not None and node.parent.type == "export_statement":
        node = node.parent
    prev = node.prev_named_sibling
    while prev is not None and prev.type == "decorator":
        prev = prev.prev_named_sibling
    return prev is not None and "comment" in prev.type and src[prev.start_byte:prev.start_byte + 3] == b"/**"


def _annotation_nodes(src: bytes, modifiers) -> dict:
    found = {}
    for child in modifiers.named_children if modifiers is not None else []:
        if child.type in ("marker_annotation", "annotation"):
            name = child.child_by_field_name("name")
            if name is not None:
                found.setdefault(_text(src, name).rsplit(".", 1)[-1], child)
    return found


def _annotation_string(src: bytes, annotation) -> str | None:
    args = annotation.child_by_field_name("arguments")
    for arg in args.named_children if args is not None else []:
        if arg.type == "element_value_pair":
            key = arg.child_by_field_name("key")
            if key is None or _text(src, key) not in ("value", "path"):
                continue
            arg = arg.child_by_field_name("value")
        if arg is not None and arg.type == "element_value_array_initializer" and arg.named_child_count:
            arg = arg.named_children[0]
        if arg is not None and arg.type == "string_literal":
            return _text(src, arg).strip('"')
    return None


def _web_path(src: bytes, annotations: dict) -> str | None:
    for name in sorted(PATH_ANNOTATIONS & annotations.keys()):
        path = _annotation_string(src, annotations[name])
        if path is not None:
            return path
    return None


def _endpoint(src: bytes, member, annotations: dict) -> dict | None:
    verbs = [ENDPOINT_VERBS[n] for n in annotations if n in ENDPOINT_VERBS]
    if not verbs:
        return None
    verb = verbs[0]
    if verb == "ANY":
        args = _text(src, annotations["RequestMapping"])
        verb = next((v for v in ("GET", "POST", "PUT", "DELETE", "PATCH") if f"RequestMethod.{v}" in args), "ANY")
    checks = [
        {"call": _text(src, call.child_by_field_name("name")), "line": _line(call)}
        for call in _descendants(member.child_by_field_name("body"), ("method_invocation",))
        if AUTH_CALL.match(_text(src, call.child_by_field_name("name")))
    ]
    check = min(checks, key=lambda c: (c["line"], c["call"])) if checks else None
    start, end = _span(member)
    return {
        "name": _text(src, member.child_by_field_name("name")),
        "line": _line(member.child_by_field_name("name")),
        "start_line": start,
        "end_line": end,
        "verb": verb,
        "path": _web_path(src, annotations),
        "auth": sorted(n for n in annotations if AUTH_ANNOTATION.match(n)),
        "check": check,
    }


def _java_type_detail(src: bytes, node) -> dict:
    extends, implements, injects, fields = [], [], [], []
    modifiers = _first_child(node, "modifiers")
    annotations = _annotations(src, modifiers)
    endpoints = []
    superclass = node.child_by_field_name("superclass")
    if superclass is not None:
        extends += _head_types(src, superclass)
    extends_interfaces = _first_child(node, "extends_interfaces")
    if extends_interfaces is not None:
        extends += _head_types(src, extends_interfaces)
    interfaces = node.child_by_field_name("interfaces")
    if interfaces is not None:
        implements += _head_types(src, interfaces)
    if node.type == "record_declaration" and node.child_by_field_name("parameters") is not None:
        fields += _all_types(src, node.child_by_field_name("parameters"))

    methods = public_methods = field_count = documentable = documented = 0
    is_interface = node.type in ("interface_declaration", "annotation_type_declaration")
    body = node.child_by_field_name("body")
    members = list(body.named_children) if body is not None else []
    for member in list(members):
        if member.type == "enum_body_declarations":
            members.extend(member.named_children)
    for member in members:
        mods = _text(src, _first_child(member, "modifiers")) if _first_child(member, "modifiers") else ""
        if member.type == "field_declaration":
            field_count += 1
            types = _all_types(src, member.child_by_field_name("type"))
            fields += types
            if INJECT_ANNOTATIONS & set(_annotations(src, _first_child(member, "modifiers"))):
                injects += _head_types(src, member.child_by_field_name("type"))
        elif member.type == "method_declaration":
            methods += 1
            endpoint = _endpoint(src, member, _annotation_nodes(src, _first_child(member, "modifiers")))
            if endpoint:
                endpoints.append(endpoint)
            if "public" in mods.split() or (is_interface and "private" not in mods.split()):
                public_methods += 1
                name = _text(src, member.child_by_field_name("name"))
                if "@Override" not in mods and not INHERITS_DOC.match(name):
                    documentable += 1
                    documented += _has_doc(src, member)
        elif member.type == "constructor_declaration":
            params = member.child_by_field_name("parameters")
            if params is not None:
                for param in params.named_children:
                    if param.child_by_field_name("type") is not None:
                        injects += _head_types(src, param.child_by_field_name("type"))
    return {
        "annotations": annotations,
        "extends": _unique(extends),
        "implements": _unique(implements),
        "injects": _unique(injects),
        "fields": _unique(fields),
        "methods": methods,
        "public_methods": public_methods,
        "field_count": field_count,
        "doc": _has_doc(src, node),
        "documentable_methods": documentable,
        "documented_methods": documented,
        **({"endpoints": endpoints, "web_path": _web_path(src, _annotation_nodes(src, modifiers))} if endpoints else {}),
        **_java_members(src, node, members, is_interface),
    }


def _is_static(src: bytes, member) -> bool:
    mods = _first_child(member, "modifiers")
    return mods is not None and "static" in _text(src, mods).split()


JAVA_BRANCHES = {
    "if_statement", "for_statement", "enhanced_for_statement", "while_statement", "do_statement",
    "catch_clause", "ternary_expression", "switch_label",
}
TS_BRANCHES = {
    "if_statement", "for_statement", "for_in_statement", "while_statement", "do_statement",
    "catch_clause", "ternary_expression", "switch_case",
}
SHORT_CIRCUIT = {"&&", "||", "??"}
MAX_LISTED = 6


def _complexity(src: bytes, node, branches: set[str]) -> int:
    count = 1
    for n in _descendants(node, tuple(branches) + ("binary_expression",)):
        if n.type != "binary_expression":
            count += 1
        else:
            op = n.child_by_field_name("operator")
            if op is not None and _text(src, op) in SHORT_CIRCUIT:
                count += 1
    return count


def _function(name: str, node, complexity: int, public: bool, static: bool, uses: set, calls: set) -> dict:
    start, end = _span(node)
    return {
        "name": name,
        "start_line": start,
        "end_line": end,
        "complexity": complexity,
        "public": public,
        "static": static,
        "fields": sorted(uses)[:MAX_LISTED],
        "calls": sorted(calls)[:MAX_LISTED],
    }


def _java_members(src: bytes, node, members: list, is_interface: bool) -> dict:
    cohesion, uses, calls = _java_cohesion(src, node, members)
    functions = []
    for m in members:
        if m.type not in ("method_declaration", "constructor_declaration"):
            continue
        name_node = m.child_by_field_name("name")
        if name_node is None:
            continue
        name = _text(src, name_node)
        mods = _first_child(m, "modifiers")
        words = _text(src, mods).split() if mods is not None else []
        public = "public" in words or (is_interface and "private" not in words)
        body = m.child_by_field_name("body")
        functions.append(_function(
            name, m, _complexity(src, body, JAVA_BRANCHES) if body is not None else 1, public, "static" in words,
            uses.get(name, set()), calls.get(name, set()),
        ))
    return {"cohesion": cohesion, "functions": functions}


def _java_cohesion(src: bytes, node, members: list) -> tuple[dict | None, dict, dict]:
    fields, deps = set(), set()
    for member in members:
        if member.type == "field_declaration" and not _is_static(src, member):
            heads = _head_types(src, member.child_by_field_name("type"))
            injected = bool(INJECT_ANNOTATIONS & set(_annotations(src, _first_child(member, "modifiers"))))
            is_dep = injected or any(h.endswith(DEPENDENCY_SUFFIXES) for h in heads)
            for decl in member.children_by_field_name("declarator"):
                name = decl.child_by_field_name("name")
                if name is not None:
                    fields.add(_text(src, name))
                    if is_dep:
                        deps.add(_text(src, name))
    if node.type == "record_declaration" and node.child_by_field_name("parameters") is not None:
        for param in node.child_by_field_name("parameters").named_children:
            name = param.child_by_field_name("name")
            if name is not None:
                fields.add(_text(src, name))
    methods = [m for m in members if m.type == "method_declaration" and not _is_static(src, m)]
    names = {_text(src, m.child_by_field_name("name")) for m in methods}
    uses: dict[str, set] = {}
    calls: dict[str, set] = {}
    for method in methods:
        name = _text(src, method.child_by_field_name("name"))
        used, called = uses.setdefault(name, set()), calls.setdefault(name, set())
        body = method.child_by_field_name("body")
        for ident in _descendants(body, ("identifier",)):
            parent = ident.parent
            text = _text(src, ident)
            if parent.type == "method_invocation" and parent.child_by_field_name("name") == ident:
                target = parent.child_by_field_name("object")
                if (target is None or target.type == "this") and text in names:
                    called.add(text)
            elif text in fields:
                used.add(text)
    return _lcom4(uses, calls, fields, deps), uses, calls


def _descendants(node, types: tuple):
    if node is None:
        return
    stack = [node]
    while stack:
        current = stack.pop()
        if current.type in types:
            yield current
        stack.extend(current.children)


def _lcom4(uses: dict[str, set], calls: dict[str, set], fields: set, deps: set) -> dict | None:
    methods = sorted(uses)
    if len(methods) < 2 or not fields:
        return None
    parent = {m: m for m in methods}

    def find(m: str) -> str:
        while parent[m] != m:
            parent[m] = parent[parent[m]]
            m = parent[m]
        return m

    def union(a: str, b: str) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    owner: dict[str, str] = {}
    for m in methods:
        for f in sorted(uses[m]):
            if f in owner:
                union(m, owner[f])
            else:
                owner[f] = m
        for c in sorted(calls[m]):
            if c in parent:
                union(m, c)
    groups: dict[str, list] = {}
    for m in methods:
        groups.setdefault(find(m), []).append(m)
    described = []
    for members in groups.values():
        used = sorted(set().union(*(uses[m] for m in members)))
        described.append({"methods": sorted(members), "fields": used})
    described.sort(key=lambda g: (-len(g["methods"]), g["methods"][0]))
    stateful = [g for g in described if g["fields"]]
    pairs = len(methods) * (len(methods) - 1) // 2
    sharing = sum(1 for i, a in enumerate(methods) for b in methods[i + 1:] if uses[a] & uses[b])
    users = {f: sorted(m for m in methods if f in uses[m]) for f in sorted(fields)}
    narrow = {f: ms for f, ms in users.items() if 0 < len(ms) <= NARROW_FIELD_METHODS}
    narrow_deps = {f: ms for f, ms in narrow.items() if f in deps}
    return {
        "lcom4": len(described),
        "stateful_groups": len(stateful),
        "methods": len(methods),
        "fields": len(fields),
        "tcc": round(sharing / pairs, 3) if pairs else 1.0,
        "narrow_fields": len(narrow),
        "dependencies": len(deps & fields),
        "narrow_dependencies": len(narrow_deps),
        "narrow_examples": [
            {"field": f, "methods": ms}
            for f, ms in sorted(narrow_deps.items(), key=lambda kv: (len(kv[1]), kv[0]))[:6]
        ],
        "groups": [
            {"size": len(g["methods"]), "methods": g["methods"][:8], "fields": g["fields"][:6]}
            for g in stateful[:8]
        ],
    }


def _first_child(node, type_: str):
    for child in node.children:
        if child.type == type_:
            return child
    return None


def _annotations(src: bytes, modifiers) -> list[str]:
    if modifiers is None:
        return []
    names = []
    for child in modifiers.named_children:
        if child.type in ("marker_annotation", "annotation"):
            name = child.child_by_field_name("name")
            if name is not None:
                names.append(_text(src, name).rsplit(".", 1)[-1])
    return names


def _head_types(src: bytes, node) -> list[str]:
    if node is None:
        return []
    found, stack = [], [node]
    while stack:
        current = stack.pop()
        if current.type in TYPE_NODES:
            found.append(_type_head(src, current))
        else:
            stack.extend(reversed(current.named_children))
    return found


def _type_head(src: bytes, node) -> str:
    if node.type == "generic_type":
        node = node.named_children[0]
    return _text(src, node).rsplit(".", 1)[-1]


def _all_types(src: bytes, node) -> list[str]:
    if node is None:
        return []
    found, stack = [], [node]
    while stack:
        current = stack.pop()
        if current.type == "type_identifier":
            found.append(_text(src, current))
        elif current.type == "scoped_type_identifier":
            found.append(_text(src, current).rsplit(".", 1)[-1])
        else:
            stack.extend(current.named_children)
    return found


def _unique(items: list[str]) -> list[str]:
    return sorted(set(items))


def _java_refs(src: bytes, root) -> dict[str, int]:
    refs: dict[str, int] = {}
    stack = [root]
    while stack:
        node = stack.pop()
        if node.type in ("type_identifier", "identifier"):
            name = _text(src, node)
            if name[:1].isupper():
                line = _line(node)
                if name not in refs or line < refs[name]:
                    refs[name] = line
        elif node.type not in ("package_declaration", "import_declaration"):
            stack.extend(node.children)
    return refs


def parse_ts(src: bytes, tsx: bool = False) -> dict:
    root = parser_for("tsx" if tsx else "ts").parse(src).root_node
    imports = []
    types = []
    stack = [root]
    while stack:
        node = stack.pop()
        if node.type == "import_statement":
            _add_ts_import(src, node.child_by_field_name("source"), "import", imports, node)
        elif node.type == "export_statement" and node.child_by_field_name("source"):
            _add_ts_import(src, node.child_by_field_name("source"), "reexport", imports)
        elif node.type == "call_expression":
            fn = node.child_by_field_name("function")
            args = node.child_by_field_name("arguments")
            if fn is not None and fn.type == "import" and args is not None and args.named_child_count:
                _add_ts_import(src, args.named_children[0], "dynamic", imports)
        if node.type in TS_TYPES and _is_top_level(node):
            name_node = node.child_by_field_name("name")
            if name_node is not None:
                start, end = _span(node)
                types.append({
                    "name": _text(src, name_node), "kind": TS_TYPES[node.type], "start_line": start, "end_line": end,
                    **_ts_type_detail(src, node),
                })
        stack.extend(node.children)
    imports.sort(key=lambda i: (i["line"], i["spec"], i["kind"]))
    types.sort(key=lambda t: (t["start_line"], t["name"]))
    return {"imports": imports, "types": types, "functions": _ts_top_functions(src, root)}


def _ts_top_functions(src: bytes, root) -> list[dict]:
    functions = []
    for node in root.named_children:
        decl = node.child_by_field_name("declaration") if node.type == "export_statement" else node
        if decl is None:
            continue
        if decl.type == "function_declaration":
            name = decl.child_by_field_name("name")
            if name is not None:
                functions.append(_function(_text(src, name), node, _complexity(src, decl, TS_BRANCHES),
                                           node.type == "export_statement", False, set(), set()))
        elif decl.type == "lexical_declaration":
            for d in decl.named_children:
                value = d.child_by_field_name("value")
                name = d.child_by_field_name("name")
                if value is not None and name is not None and value.type in ("arrow_function", "function_expression"):
                    functions.append(_function(_text(src, name), node, _complexity(src, value, TS_BRANCHES),
                                               node.type == "export_statement", False, set(), set()))
    return functions


def _add_ts_import(src: bytes, source, kind: str, out: list, statement=None) -> None:
    if source is None or source.type not in ("string", "template_string"):
        return
    spec = _text(src, source)[1:-1]
    if "${" in spec:
        return
    entry = {"spec": spec, "line": _line(source), "kind": kind}
    if statement is not None:
        entry["names"] = _ts_import_names(src, statement)
        entry["type_only"] = any(child.type == "type" for child in statement.children)
    out.append(entry)


def _ts_import_names(src: bytes, statement) -> list[str]:
    clause = _first_child(statement, "import_clause")
    if clause is None:
        return []
    names = []
    for child in clause.named_children:
        if child.type == "identifier":
            names.append(_text(src, child))
        elif child.type == "named_imports":
            for spec in child.named_children:
                local = spec.child_by_field_name("alias") or spec.child_by_field_name("name")
                original = spec.child_by_field_name("name")
                if local is not None:
                    names.append(_text(src, local))
                if original is not None and original is not local:
                    names.append(_text(src, original))
    return _unique(names)


def _ts_type_detail(src: bytes, node) -> dict:
    if node.type == "type_alias_declaration":
        return {}
    decorators = [d for d in node.children if d.type == "decorator"]
    if node.parent is not None and node.parent.type == "export_statement":
        decorators += [d for d in node.parent.children if d.type == "decorator"]
    extends, implements, injects, fields = [], [], [], []
    for clause in _walk_types(node, ("extends_clause", "implements_clause", "extends_type_clause"), stop="class_body"):
        if clause.type == "extends_clause":
            value = clause.child_by_field_name("value")
            if value is not None:
                extends.append(_text(src, value).rsplit(".", 1)[-1])
        elif clause.type == "implements_clause":
            implements += _head_types(src, clause)
        else:
            extends += _head_types(src, clause)

    methods = public_methods = field_count = documentable = documented = 0
    body = node.child_by_field_name("body")
    for member in body.named_children if body is not None else []:
        if member.type in ("public_field_definition", "property_signature"):
            field_count += 1
            fields += _all_types(src, member.child_by_field_name("type"))
            value = member.child_by_field_name("value")
            if value is not None and value.type == "call_expression":
                injects += _inject_call(src, value)
        elif member.type in ("method_definition", "method_signature"):
            name = member.child_by_field_name("name")
            if name is not None and _text(src, name) == "constructor":
                params = member.child_by_field_name("parameters")
                for param in params.named_children if params is not None else []:
                    injects += _head_types(src, param.child_by_field_name("type"))
                continue
            methods += 1
            access = _first_child(member, "accessibility_modifier")
            hidden = access is not None and _text(src, access) in ("private", "protected")
            if not hidden and not (name is not None and _text(src, name).startswith("#")):
                public_methods += 1
                overrides = _first_child(member, "override_modifier") is not None
                if not overrides and not (name is not None and INHERITS_DOC.match(_text(src, name))):
                    documentable += 1
                    documented += _has_doc(src, member)
    angular = _angular_metadata(src, decorators)
    return {
        **({"angular": angular} if angular else {}),
        "annotations": _unique([_decorator_name(src, d) for d in decorators]),
        "extends": _unique(extends),
        "implements": _unique(implements),
        "injects": _unique(injects),
        "fields": _unique(fields),
        "methods": methods,
        "public_methods": public_methods,
        "field_count": field_count,
        "doc": _has_doc(src, node),
        "documentable_methods": documentable,
        "documented_methods": documented,
        **_ts_members(src, body, node.type in ("class_declaration", "abstract_class_declaration")),
    }


def _ts_static(member) -> bool:
    return any(child.type == "static" for child in member.children)


def _ts_members(src: bytes, body, is_class: bool) -> dict:
    if body is None:
        return {"cohesion": None, "functions": []}
    cohesion, uses, calls = _ts_cohesion(src, body)
    functions = []
    for member in body.named_children:
        name_node = member.child_by_field_name("name")
        if name_node is None:
            continue
        name = _text(src, name_node)
        if member.type == "method_definition":
            target = member.child_by_field_name("body")
        elif member.type == "public_field_definition":
            value = member.child_by_field_name("value")
            if value is None or value.type != "arrow_function":
                continue
            target = value
        elif member.type == "method_signature":
            target = None
        else:
            continue
        access = _first_child(member, "accessibility_modifier")
        public = not (access is not None and _text(src, access) in ("private", "protected")) and not name.startswith("#")
        functions.append(_function(
            name, member, _complexity(src, target, TS_BRANCHES) if target is not None else 1, public,
            _ts_static(member), uses.get(name, set()), calls.get(name, set()),
        ))
    return {"cohesion": cohesion if is_class else None, "functions": functions}


def _ts_cohesion(src: bytes, body) -> tuple[dict | None, dict, dict]:
    fields, deps, bodies = set(), set(), {}
    for member in body.named_children:
        name_node = member.child_by_field_name("name")
        if name_node is None or _ts_static(member):
            continue
        name = _text(src, name_node)
        if member.type == "public_field_definition":
            value = member.child_by_field_name("value")
            if value is not None and value.type == "arrow_function":
                bodies[name] = value
            else:
                fields.add(name)
                if value is not None and value.type == "call_expression" and _inject_call(src, value):
                    deps.add(name)
        elif member.type == "method_definition":
            if name == "constructor":
                params = member.child_by_field_name("parameters")
                for param in params.named_children if params is not None else []:
                    if _first_child(param, "accessibility_modifier") is not None or any(
                        c.type == "readonly" for c in param.children
                    ):
                        pattern = param.child_by_field_name("pattern")
                        if pattern is not None:
                            fields.add(_text(src, pattern))
                            deps.add(_text(src, pattern))
            else:
                bodies[name] = member.child_by_field_name("body")
    uses: dict[str, set] = {}
    calls: dict[str, set] = {}
    for name, node in bodies.items():
        used, called = uses.setdefault(name, set()), calls.setdefault(name, set())
        for expr in _descendants(node, ("member_expression",)):
            obj = expr.child_by_field_name("object")
            prop = expr.child_by_field_name("property")
            if obj is None or prop is None or obj.type != "this":
                continue
            text = _text(src, prop)
            if text in fields:
                used.add(text)
            elif text in bodies:
                called.add(text)
    return _lcom4(uses, calls, fields, deps), uses, calls


def _walk_types(node, types: tuple, stop: str):
    stack = list(node.children)
    while stack:
        current = stack.pop()
        if current.type in types:
            yield current
        elif current.type != stop:
            stack.extend(current.children)


def _inject_call(src: bytes, call) -> list[str]:
    fn = call.child_by_field_name("function")
    args = call.child_by_field_name("arguments")
    if fn is None or _text(src, fn) != "inject" or args is None or not args.named_children:
        return []
    return [_text(src, args.named_children[0]).rsplit(".", 1)[-1]]


ANGULAR_DECORATORS = {"Component", "Directive", "Pipe"}
ANGULAR_KEYS = {"selector", "templateUrl", "template", "name", "styleUrl"}


def _angular_metadata(src: bytes, decorators: list) -> dict | None:
    for decorator in decorators:
        if _decorator_name(src, decorator) not in ANGULAR_DECORATORS:
            continue
        call = decorator.named_children[0] if decorator.named_children else None
        args = call.child_by_field_name("arguments") if call is not None and call.type == "call_expression" else None
        config = args.named_children[0] if args is not None and args.named_children else None
        if config is None or config.type != "object":
            return None
        meta = {"decorator": _decorator_name(src, decorator)}
        for pair in config.named_children:
            if pair.type != "pair":
                continue
            key = pair.child_by_field_name("key")
            value = pair.child_by_field_name("value")
            if key is not None and value is not None and value.type == "array" and _text(src, key) == "styleUrls":
                meta["styleUrls"] = [_text(src, v)[1:-1] for v in value.named_children if v.type == "string"]
                continue
            if key is None or value is None or value.type not in ("string", "template_string"):
                continue
            name = _text(src, key).strip("'\"")
            if name in ANGULAR_KEYS:
                meta[name] = _text(src, value)[1:-1]
                if name == "template":
                    meta["template_line"] = _line(value)
        return meta
    return None


def _decorator_name(src: bytes, decorator) -> str:
    target = decorator.named_children[0] if decorator.named_children else decorator
    if target.type == "call_expression":
        target = target.child_by_field_name("function") or target
    return _text(src, target).rsplit(".", 1)[-1]


def _is_top_level(node) -> bool:
    parent = node.parent
    if parent is not None and parent.type == "export_statement":
        parent = parent.parent
    return parent is not None and parent.type == "program"
