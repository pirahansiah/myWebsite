#!/usr/bin/env python3
"""Recompute the sha256 digests in .well-known/agent-skills/index.json.

Run after editing any .well-known/agent-skills/<name>/SKILL.md:
    python3 farshid/projects/update_agent_skills_digests.py
"""
import hashlib
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
IDX = os.path.join(ROOT, '.well-known', 'agent-skills', 'index.json')


def main():
    with open(IDX, encoding='utf-8') as f:
        idx = json.load(f)
    changed = 0
    for s in idx.get('skills', []):
        name = s.get('name')
        p = os.path.join(ROOT, '.well-known', 'agent-skills', name, 'SKILL.md')
        if not os.path.isfile(p):
            print('missing file for skill', name)
            continue
        digest = 'sha256:' + hashlib.sha256(open(p, 'rb').read()).hexdigest()
        if s.get('digest') != digest:
            s['digest'] = digest
            changed += 1
    with open(IDX, 'w', encoding='utf-8') as f:
        json.dump(idx, f, indent=1, ensure_ascii=False)
    print(f'{len(idx.get("skills", []))} skills, {changed} digest(s) updated')


if __name__ == '__main__':
    main()
