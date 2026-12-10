// Port of continuo/riff.py. One token per sixteenth note:
//   "5"  fret 5 on the low string      "A3"  fret 3 on the A string (strings: D A d g)
//   "-"  keep the previous note ringing "."   silence (the previous note stops)
//   ">0" accented note
export const STRING_NAMES = ["D", "A", "d", "g"];

// Returns {events: [{step, len, string, fret, accent}], steps}.
export function parseRiff(text) {
  const tokens = text.split(/\s+/).filter(Boolean);
  const events = [];
  const open = () => events.length && events[events.length - 1].len === null;
  tokens.forEach((tok, step) => {
    if (tok === "-" || tok === ".") {
      if (tok === "." && open()) events[events.length - 1].len = step - events[events.length - 1].step;
      return;
    }
    if (open()) events[events.length - 1].len = step - events[events.length - 1].step;
    const accent = tok.startsWith(">");
    tok = tok.replace(/^>+/, "");
    const named = STRING_NAMES.includes(tok[0]);
    const string = named ? STRING_NAMES.indexOf(tok[0]) : 0;
    const fret = parseInt(named ? tok.slice(1) : tok, 10);
    events.push({ step, len: null, string, fret, accent });
  });
  if (open()) events[events.length - 1].len = tokens.length - events[events.length - 1].step;
  return { events, steps: tokens.length };
}
