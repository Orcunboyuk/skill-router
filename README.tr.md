# skill-router

**AI kodlama ajanları için sıfır bağımlılıklı, isteğe bağlı (lazy-loading) skill yönlendirici (CLI + MCP sunucusu).**

[🇬🇧 English](README.md) · [🇹🇷 Türkçe](README.tr.md)

[![CI](https://github.com/Orcunboyuk/skill-router/actions/workflows/ci.yml/badge.svg)](https://github.com/Orcunboyuk/skill-router/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## Problem

Claude Code, Cursor, Codex, Antigravity ve Gemini CLI gibi AI kodlama ajanları `SKILL.md` talimat paketlerini destekler. Kütüphaneniz 20–200+ skill'e ulaştığında tamamını başlangıç bağlamına (context) yüklemek her turda **binlerce token harcar** ve modelin odağını bozar.

## Çözüm

`skill-router`, skill arşivinizi başlangıç prompt'unun dışında tutar; yalnızca o anki görevle ilgili en alakalı 1–2 `SKILL.md` dosyasını **sıfır harici bağımlılıkla** bulur, puanlar ve isteğe bağlı yükler.

- **Otomatik Keşif:** Verilen dizinlerdeki tüm `SKILL.md` dosyalarının YAML başlıklarını (`name`, `description`, `tags`) ve klasör kategorilerini otomatik indeksler.
- **Dahili MCP Stdio Sunucusu (`skill-router mcp`):** Yalnızca Python standart kütüphanesiyle JSON-RPC 2.0 üzerinden `search_skills`, `read_skill` ve `list_categories` araçlarını sunar.
- **Çoklu Dizin & Eklenti Desteği:** `.claude/skills`, `.cursor/skills`, `.codex/skills`, `.agents/skills`, `SKILL_ROUTER_DIRS`, opsiyonel `catalog.json` ve pasif (`disabled`) `plugin.json` paketlerini tarar.
- **Genişletilebilir Eş Anlamlılar:** Dahili teknik + Türkçe/İngilizce alias desteği ve `--aliases custom.json` ile özelleştirme.

---

## Hızlı Başlangıç

### Kurulum

```bash
pip install git+https://github.com/Orcunboyuk/skill-router.git
```

Veya `pipx` ile:

```bash
pipx install git+https://github.com/Orcunboyuk/skill-router.git
```

Yerelde geliştirici modunda kurulum için:

```bash
git clone https://github.com/Orcunboyuk/skill-router.git
cd skill-router
pip install -e .
```

### CLI Kullanımı

```bash
# Otomatik keşfedilen skill dizinlerinde ara
skill-router find esp32 freertos

# Belirli bir dizinde ara ve JSON çıktısı al
skill-router find --root ~/my-skills --top 5 --json guvenlik

# Eşleşen skill'in tam SKILL.md içeriğini oku (lazy-load)
skill-router read --root ~/my-skills esp32-freertos

# Kategorileri ve toplam skill sayısını listele
skill-router list --root ~/my-skills

# Büyük arşivler için statik catalog.json üret
skill-router index --root ~/my-skills --out catalog.json
```

---

## MCP Sunucu Entegrasyonu (Claude Code / Cursor / Antigravity)

Kullandığınız ajanın MCP yapılandırmasına ekleyin:

```json
{
  "mcpServers": {
    "skill-router": {
      "command": "skill-router",
      "args": ["mcp", "--root", "/path/to/your/skills"]
    }
  }
}
```

Sunulan MCP araçları:
1. `search_skills(query, limit=5)` — Skorlanmış eşleşmeleri, dosya yolunu ve kısa açıklamayı döner.
2. `read_skill(name)` — Tam `SKILL.md` içeriğini yalnızca gerektiğinde yükler.
3. `list_categories()` — İndekslenen kategorileri ve sayıları listeler.

---

## Ortam Değişkenleri

- `SKILL_ROUTER_DIRS`: Ek skill kök dizinlerini (`;` Windows, `:` Linux/macOS ayracıyla) belirtir.

---

## Güvenlik ve Gizlilik

- Yalnızca yerel `SKILL.md`, opsiyonel `catalog.json` ve `plugin.json` dosyalarını okur.
- Ağ isteği yapmaz, telemetri toplamaz, üçüncü parti paket gerektirmez. Ayrıntılar için [SECURITY.md](SECURITY.md).

## Lisans

[MIT](LICENSE)
