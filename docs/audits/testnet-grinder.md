# Audit — testnet-grinder (PHANTOM)

Lokasi sumber: `apps/testnet-grinder/`
Audit terbaru: 2026-05-21 (v2.8)

## Ringkasan

v2.8 adalah audit hardening pass di atas v2.7. Sasarannya tiga lapis:

1. **Runtime correctness** — bug nyata yang ditemukan: day-boundary di
   memory backend (lexicographic compare), `WatcherAgent` spamming
   CRITICAL waktu wallet belum pernah hold token, `BrowserHarness`
   menelan `browser.headless` config, `ModelRouter` crash di typo
   fallback, dan empat agent (`grinder/fighter/quester/socializer`) yang
   diam-diam menggantung kalau selector hilang.
2. **Operator UX** — SUPERAGENT-style `/audit` dan `/debug` sekarang
   benar-benar reachable dari Telegram, scheduler menjalankan x1
   SelfAudit mingguan, `scripts/deploy.sh` tidak lagi hard-code IP, dan
   MetaMask installer jadi idempotent + env-overridable.
3. **Truth-in-docs** — `MEMORY.md` sekarang mirror dengan schema SQLite
   yang sebenarnya, `hermes-skills/*` jadi target-agnostic, dan klaim
   enkripsi wallet di config diluruskan (web3-secret-storage-v3, bukan
   aes-256-gcm).

Tests tumbuh dari 91 → 106; semua existing test masih hijau.

## Bukti

- `apps/testnet-grinder/AUDIT.md` — addendum v2.8 berisi setiap finding
  (F1–F16) lengkap dengan reproduksi dan test guard yang dipasang.
- `apps/testnet-grinder/CHANGELOG.md` — daftar perubahan per file.
- `apps/testnet-grinder/tests/test_v28_changes.py`,
  `tests/test_watcher_reserve.py`, `tests/test_orchestrator_surface.py` —
  15 unit test baru yang spesifik mengunci behavior v2.8.

## Dokumen terkait

- @apps/testnet-grinder/AUDIT.md — audit historis v2.1 + addendum v2.2–v2.8
- @apps/testnet-grinder/CHANGELOG.md — changelog implementasi
- @apps/testnet-grinder/README.md — README generik terbaru
- @apps/testnet-grinder/agents/phantom/MEMORY.md — schema SQLite kanonikal
