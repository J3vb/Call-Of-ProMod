"""Compare tracked Unreal test declarations with the mandatory report entries."""

from pathlib import Path
import re


TEST_DIR = "CallOfProMod/Source/CallOfProMod/Tests/"
MACRO = re.compile(r"\b(?:IMPLEMENT_\w+_AUTOMATION_TEST|(?:BEGIN_)?DEFINE_SPEC)\b")
# Keep quoted strings intact when stripping comments, then skip them when
# looking for declarations. Only Unreal can check which branches compile.
TOKEN = re.compile(
    r'(?P<comment>//[^\n]*|/\*.*?\*/)'
    r'|R"(?P<delimiter>[^()\\\s]{0,16})\(.*?\)(?P=delimiter)"'
    r'|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\''
    rf'|(?P<macro>{MACRO.pattern})',
    re.DOTALL,
)
# Custom automation macros take a base class before the display name.
ARGUMENTS = re.compile(r'\s*\(\s*\w+\s*,\s*(?:[\w:]+\s*,\s*)?"(CallOfProMod\.[^"\\\n]+)"\s*,')


def check_registration(paths, required):
    if not required:
        raise ValueError("Empty Unreal REQUIRED_TESTS")
    found = {}
    for path in sorted(paths):
        if not path.startswith(("CallOfProMod/Source/", "CallOfProMod/Plugins/")):
            continue
        if Path(path).suffix.lower() not in {".cpp", ".cc", ".cxx", ".h", ".hpp", ".inl"}:
            continue
        source = Path(path).read_text(encoding="utf-8-sig").replace("\\\n", "")
        if not MACRO.search(source):
            continue
        code = TOKEN.sub(lambda m: " " if m["comment"] else m[0], source)
        for token in TOKEN.finditer(code):
            if not token["macro"]:
                continue
            args = ARGUMENTS.match(code, token.end())
            if not args:
                raise ValueError(f"Expected a literal CallOfProMod. test name in {path}")
            name = args[1]
            if not path.startswith(TEST_DIR) or not path.endswith(".cpp"):
                raise ValueError(f"Move {name} from {path} to a .cpp file in {TEST_DIR}")
            if name in found:
                raise ValueError(f"Duplicate Unreal test {name} in {found[name]} and {path}")
            found[name] = path

    missing = required - found.keys()
    extra = found.keys() - required
    if missing or extra:
        raise ValueError(f"Missing test definitions: {sorted(missing)}. "
                         f"Missing from tools/unreal.py REQUIRED_TESTS: {sorted(extra)}")
    print(f"Checked {len(found)} required Unreal tests")
