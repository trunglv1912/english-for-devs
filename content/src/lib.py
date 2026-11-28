# Helpers shared by the content source files. Content is original, written for this app.
UNITS = []
PRACTICE = []
WORDS = []

def unit(id, level, kind, order, title, goal, rule_vi, form, examples, mistakes, real_use, practice, roles=None, audience=None, rule_en=None):
    u = {
        "id": id, "level": level, "kind": kind, "order": order, "title": title,
        "goal": goal, "rule_en": rule_en or goal, "rule_vi": rule_vi,
        "form": form, "examples": examples,
        "common_mistakes": [{"wrong": w, "right": r, "why_vi": y} for w, r, y in mistakes],
        "use_in_real_writing": real_use,
        "practice_ids": [],
        "pack": "software", "industry": "general" if kind == "tense" else "software",
        "roles": roles or ["any"], "audience": audience or ["any"],
        "core": True,
        "source": "original", "license": "proprietary-draft", "status": "draft",
        "reviewed_by": None, "version": 1,
    }
    for i, p in enumerate(practice, 1):
        pid = f"{id}-P{i:02d}"
        item = {"id": pid, "unit_id": id, "level": level, "status": "draft", "version": 1}
        item.update(p)
        item.setdefault("accept", [])
        PRACTICE.append(item)
        u["practice_ids"].append(pid)
    UNITS.append(u)

def choose(prompt, options, answer, explain_vi):
    return {"type": "choose", "prompt": prompt, "options": options, "answer": answer, "explain_vi": explain_vi}

def fill(prompt, answer, explain_vi, accept=None):
    return {"type": "fill", "prompt": prompt, "answer": answer, "accept": accept or [], "explain_vi": explain_vi}

def rewrite(prompt, source, answer, explain_vi, accept=None, audience=None):
    d = {"type": "rewrite", "prompt": prompt, "source": source, "answer": answer, "accept": accept or [], "explain_vi": explain_vi}
    if audience: d["audience"] = audience
    return d

def topic(level, tid, name, items):
    for i, (term, pos, vi, ex, coll, register) in enumerate(items, 1):
        WORDS.append({
            "id": f"{level}-W-{tid}-{i:02d}", "level": level, "topic": name, "term": term, "pos": pos,
            "meaning_vi": vi, "example": ex, "collocations": coll, "register": register,
            "pack": "software", "source": "original", "status": "draft", "reviewed_by": None, "version": 1,
        })
