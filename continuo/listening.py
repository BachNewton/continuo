"""What Kyle has to listen to, and what he said about it. The Score app shows it as "To listen".

    from continuo import listening
    listening.add("The climb", "Which arrival should bar 13 have?", [
        ("27-howto-music/climb-1-violins.wav", "High violins", "a line opening above your tune at Cmaj9")])

    .venv\\Scripts\\python -m continuo.listening          his notes that haven't been read yet, then marks them read
    .venv\\Scripts\\python -m continuo.listening all      everything still waiting, and every note

Paths are under renders/. Each clip gets the next number, for good, so either of us can say "14". A clip leaves his list
when he sends a note on it or ticks it off; a new take of the same file is a new clip, and takes the old one's place if he
hadn't answered it. Two files, so the app and Claude never write the same one: listening/clips.json is Claude's and
listening/notes.json the app's.
"""
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLIPS, NOTES = ROOT / "listening" / "clips.json", ROOT / "listening" / "notes.json"


def load(path):
    try:
        return json.loads(path.read_text(encoding="utf8"))
    except FileNotFoundError:
        return {"clips": [], "read": 0} if path == CLIPS else {"notes": [], "drafts": {}}


def save(path, data):
    path.parent.mkdir(exist_ok=True)
    new = path.with_suffix(".new")
    new.write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf8")
    new.replace(path)  # whole or not at all: the other side may be reading it


def answered():
    """The numbers he's done with. A note on a group finishes the clips it had then."""
    return {n for note in load(NOTES)["notes"] for n in note["clips"]}


def add(group, question, clips, score=None):
    """`clips`: [(path under renders/, title, what to listen for)]. `score`: {path: a score's file name in renders/scores}."""
    data, done = load(CLIPS), answered()
    for wav, title, about in clips:
        if not (ROOT / "renders" / wav).is_file():
            raise FileNotFoundError(wav)
        data["clips"] = [c for c in data["clips"] if c["wav"] != wav or c["n"] in done]
        data["next"] = data.get("next", 0) + 1
        data["clips"].append({"n": data["next"], "wav": wav, "title": title, "about": about, "group": group,
                              "question": question, "score": (score or {}).get(wav), "added": time.strftime("%Y-%m-%d %H:%M")})
    save(CLIPS, data)
    return data["next"]


if __name__ == "__main__":
    data, notes = load(CLIPS), load(NOTES)["notes"]
    clips = {c["n"]: c for c in data["clips"]}
    everything = "all" in sys.argv
    for note in notes if everything else notes[data["read"]:]:
        about = note.get("group") or ", ".join(f"{n} {clips[n]['title']} ({clips[n]['wav']})" for n in note["clips"] if n in clips)
        print(f"{note['at']}  {about}: {note['text'] or '(ticked off, no note)'}")
    if everything:
        done = answered()
        for c in data["clips"]:
            if c["n"] not in done:
                print(f"waiting  {c['n']} [{c['group']}] {c['title']}")
    else:
        data["read"] = len(notes)
        save(CLIPS, data)
