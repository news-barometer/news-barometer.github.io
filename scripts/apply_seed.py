#!/usr/bin/env python3
"""Применяет новую оценку к блоку SEED в index.html.

Использование:
  python3 scripts/apply_seed.py seed.json [index.html]

seed.json: {"date": "ГГГГ-ММ-ДД", "vals": [27 чисел 0/1/2], "notes": [27 строк],
            "watch": {"s": [6 чисел 0/1/2], "ev": [6 строк]}}
Меняет date, vals, notes, watch и ДОБАВЛЯЕТ запись в hist. Больше ничего не трогает.

watch — сторожа С1–С6 по порядку: 0 — спокойно; 1 — внимание (выполняется принятое ранее
решение или есть сообщения без официального подтверждения); 2 — сработал (официальное решение
за последние 7 дней). ev — основание до 330 знаков: факты с датами и источниками.
"""
import json, re, sys

seed_path = sys.argv[1]
html_path = sys.argv[2] if len(sys.argv) > 2 else __file__.rsplit('/scripts/', 1)[0] + '/index.html'
seed = json.load(open(seed_path, encoding='utf-8'))
s = open(html_path, encoding='utf-8').read()

n_ind = len(re.findall(r"^\s*\{n:'", s, flags=re.M))
assert len(seed['vals']) == n_ind, f"vals: {len(seed['vals'])} != {n_ind} индикаторов"
assert len(seed['notes']) == n_ind, f"notes: {len(seed['notes'])} != {n_ind}"
assert all(v in (0, 1, 2) for v in seed['vals']), "vals только 0/1/2"
assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", seed['date'])

w = seed.get('watch')
assert w, ('нет ключа "watch": раздел «Сторожа» на странице обновляется вместе с оценкой. Добавьте в seed.json '
           '"watch": {"s": [6 чисел 0/1/2], "ev": [6 строк]} по результатам проверки С1–С6 (правила — в начале этого скрипта) и запустите снова')
assert len(w['s']) == 6 and all(v in (0, 1, 2) for v in w['s']), "watch.s: 6 чисел 0/1/2"
assert len(w['ev']) == 6 and all(t.strip() for t in w['ev']), "watch.ev: 6 непустых строк"

def sub_once(pattern, repl, text, flags=0):
    new, n = re.subn(pattern, repl, text, flags=flags)
    assert n == 1, f"{pattern!r}: найдено {n}, ожидалось 1"
    return new

def js_str(t):
    return "'" + t.replace('\\', '\\\\').replace("'", "\\'").replace('\n', ' ') + "'"

vals_js = '[' + ','.join(map(str, seed['vals'])) + ']'
notes_js = ',\n'.join('      ' + js_str(t) for t in seed['notes'])
hist_entry = json.dumps({"d": seed['date'], "v": seed['vals']}, ensure_ascii=False)

s = sub_once(r"(const SEED = \{\n\s*date:)'[^']*'", r"\g<1>'" + seed['date'] + "'", s)
s = sub_once(r"(const SEED = \{\n\s*date:'[^']*',\n\s*vals:)\[[^\]]*\]", r"\g<1>" + vals_js, s)
watch_js = "watch:{date:'" + seed['date'] + "', s:[" + ','.join(map(str, w['s'])) + "], ev:[\n" + ',\n'.join('      ' + js_str(t) for t in w['ev']) + "\n    ]},\n"
s = sub_once(r"(const SEED = \{\n[^\n]*\n[^\n]*\n\s*)watch:\{[\s\S]*?\n\s*\]\},\n", lambda m: m.group(1) + watch_js, s)
s = sub_once(r"(const SEED = \{[\s\S]*?notes:\[\n)[\s\S]*?(\n\s*\],\n\s*hist:)", lambda m: m.group(1) + notes_js + m.group(2), s)
s = sub_once(r"(hist:\[[\s\S]*?)(\]\n\s*\};)", lambda m: m.group(1) + ',' + hist_entry + m.group(2), s)

open(html_path, 'w', encoding='utf-8').write(s)
print('ok: SEED обновлён на', seed['date'])
