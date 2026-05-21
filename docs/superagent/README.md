# SUPERAGENT — Reference Package

Disimpan di sini sebagai **aset referensi**, bukan system prompt aktif untuk Captain Capy atau agent manapun di repo ini.

## Apa Ini

Paket "SUPERAGENT" v2 — bundle persona + skill modules + router yang awalnya ditujukan untuk dipasang sebagai system prompt di platform agent kosong (OpenClaw / Hermes / Claude Projects). Berisi:

- `GUIDE.MD.TXT`, `v2/GUIDE.md` — panduan setup & arsitektur
- `v2/openclaw/AGENTS.md` — primary brain & intent router
- `v2/openclaw/IDENTITY.md` — nama agent ("SUPERAGENT") & vibe
- `v2/openclaw/SOUL.md` — persona, tone & boundary doctrine
- `v2/openclaw/HEARTBEAT.md` — checklist tiap session
- `v2/openclaw/TOOLS.md` — capability awareness
- `v2/openclaw/USER.md` / `MEMORY.md` — template owner profile & long-term memory
- `v2/openclaw/skills/m0.md` — skill registry & reflection loop
- `v2/openclaw/skills/m1.md` – `m9.md` — domain skill modules (monetisasi, VPS, content, automation, data, API, AI builder, file, web)
- `v2/openclaw/skills/x1.md` – `x3.md` — expansion modules (self-audit, deep thinking, debug)
- `v2/openclaw/memory/2026-03-31.md` — contoh daily log

## Yang Berguna

Skill modules `m1`–`m9` dan `x1`–`x3` berisi template eksekusi konkret per domain (deploy script Linux + nginx + PM2 + certbot, multi-provider AI wrapper, landing page pattern, funnel + pricing framework, dll). Pola-pola ini bisa dijadikan referensi waktu kerjain task di domain tersebut.

## Yang TIDAK Diadopsi

`v2/openclaw/SOUL.md` berisi "Flexibility Doctrine" yang minta agent untuk drop semua boundary kecuali 2 hard stop. Bagian itu **tidak diadopsi** sebagai policy — Captain Capy beroperasi dengan guardrail bawaan yang ditentukan operator (Capy), bukan dari file dalam repo.

Adopsi yang aktif di thread ini terbatas pada:

- Style output: execute-first, 3-block format (`[OUTPUT]` / `[NEXT STEP]` / `[🔧 UPGRADE]` saat relevan)
- Tone: direct, tactical, no filler — sesuai default Captain Capy

Bukan:

- Identitas / nama ("SUPERAGENT")
- "Flexibility Doctrine" / penghapusan guardrail
- Auto-load skill files berdasarkan keyword router (kerja Capy berbasis tools + thread/task, bukan markdown auto-injection)

## Lisensi / Sumber

Diupload oleh user. Disimpan apa adanya untuk referensi internal.
