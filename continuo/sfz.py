"""A small SFZ reader: enough of the format to play sample kits like Naked Drums.

Handles #define macros (longest defined name wins, several per line allowed), #include
(paths relative to the root .sfz's folder), the <global>/<master>/<group>/<region>
hierarchy, and the opcodes a drum kit needs: key, lovel/hivel, seq_length/seq_position
(round robins), sample, volume/group_volume/master_volume, amp_veltrack, group/off_by
/off_time (choking, e.g. a closed hat cutting an open one), sw_last (keyswitches: only
the default switch is honoured). MIDI CC mixer opcodes are ignored: we mix the
microphones ourselves.
"""
import re
from pathlib import Path

HEADERS = ("global", "master", "group", "region", "control")
_DEF = re.compile(r"#define\s+(\$\w+)\s+(\S+)")
_INC = re.compile(r'#include\s+"([^"]+)"')
_MACRO = re.compile(r"\$[A-Za-z0-9_]+")
_TOKEN = re.compile(r"<(\w+)>|(\w+)=")


class Preprocessor:
    def __init__(self, root_dir: Path, defines=None):
        self.root = Path(root_dir)
        self.defines = dict(defines or {})

    def substitute(self, line: str) -> str:
        def repl(m):
            name = m.group(0)
            for end in range(len(name), 1, -1):  # longest defined prefix
                if name[:end] in self.defines:
                    return self.defines[name[:end]] + name[end:]
            return name
        prev = None
        while prev != line:  # macros may expand into other macros
            prev, line = line, _MACRO.sub(repl, line)
        return line

    def expand(self, rel_path: str) -> str:
        out = []
        path = (self.root / rel_path).resolve()
        for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = raw.split("//", 1)[0]
            if "#define" in line:
                for name, val in _DEF.findall(line):
                    self.defines[name] = self.substitute(val)
                continue
            inc = _INC.search(line)
            if inc:
                out.append(self.expand(self.substitute(inc.group(1))))
                continue
            if line.strip():
                out.append(self.substitute(line))
        return "\n".join(out)


def parse_regions(text: str):
    """Flatten the header hierarchy into a list of region opcode dicts."""
    levels = {h: {} for h in HEADERS}
    regions, current = [], None
    pos = 0
    tokens = list(_TOKEN.finditer(text))
    for i, m in enumerate(tokens):
        if m.group(1):
            h = m.group(1)
            if h == "region":
                current = {**levels["control"], **levels["global"], **levels["master"], **levels["group"]}
                regions.append(current)
            else:
                current = None
                if h == "master":
                    levels["master"], levels["group"] = {}, {}
                elif h == "group":
                    levels["group"] = {}
                elif h == "global":
                    levels["global"] = {}
            level = h
            continue
        end = tokens[i + 1].start() if i + 1 < len(tokens) else len(text)
        key, val = m.group(2), text[m.end():end].strip()
        if current is not None:
            current[key] = val
        elif level in levels:
            levels[level][key] = val
    return regions


def load_layer(root_dir: Path, preamble: list, layer_file: str):
    """Regions from one include file (e.g. one microphone of one drum), with the kit's
    shared macro files read first."""
    pp = Preprocessor(root_dir)
    for f in preamble:
        pp.expand(f)  # only for its #defines
    return parse_regions(pp.expand(layer_file)), pp.defines
