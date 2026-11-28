from tree_sitter import Language, Parser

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
    return rel, parse_ts(src, tsx=rel.endswith(".tsx"))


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
            out.append({"name": name, "kind": JAVA_TYPES[child.type], "start_line": start, "end_line": end})
            _java_types(src, child, name + ".", out)
        elif child.type not in JAVA_NO_DESCEND:
            _java_types(src, child, prefix, out)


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
            _add_ts_import(src, node.child_by_field_name("source"), "import", imports)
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
                types.append({"name": _text(src, name_node), "kind": TS_TYPES[node.type], "start_line": start, "end_line": end})
        stack.extend(node.children)
    imports.sort(key=lambda i: (i["line"], i["spec"], i["kind"]))
    types.sort(key=lambda t: (t["start_line"], t["name"]))
    return {"imports": imports, "types": types}


def _add_ts_import(src: bytes, source, kind: str, out: list) -> None:
    if source is None or source.type not in ("string", "template_string"):
        return
    spec = _text(src, source)[1:-1]
    if "${" in spec:
        return
    out.append({"spec": spec, "line": _line(source), "kind": kind})


def _is_top_level(node) -> bool:
    parent = node.parent
    if parent is not None and parent.type == "export_statement":
        parent = parent.parent
    return parent is not None and parent.type == "program"
