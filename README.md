# Mikin Reseptikirja

Proteiinipainotteinen reseptikirja verkossa.

**Sivusto (ihmisille):** https://mikinreseptit.fi/

## Anna agentille tämä URL (ei etusivua)

Etusivu on JavaScript-SPA — ChatGPT/Claude näkee siitä usein vain tyhjän kuoren. Anna agentille sen sijaan:

```text
https://mikinreseptit.fi/llms.txt
```

tai suoraan koko kirja:

```text
https://mikinreseptit.fi/reseptikirja.md
```

### Esimerkki Cursorille / ChatGPT:lle / Claudelle

> Käytä lähteenä https://mikinreseptit.fi/llms.txt  
> Hae sieltä linkatut `reseptikirja.md` tai `recipes.json` (älä scrapea etusivun HTML:ää).  
> Suosittele proteiinipitoista illallista ja anna valmistusohjeet suomeksi.

## Data

| Tiedosto | Sisältö |
|---|---|
| `reseptikirja.md` | Koko kirja Markdownina |
| `recipes.json` | Strukturoitu data |
| `images/` | Ateriakuvat (nimeä reseptin mukaan, ks. `images/README.md`) |
| `llms.txt` | Agenttien sisällysluettelo |
| `AGENTS.md` | Agentin käyttöohje |
| `sitemap.xml` | Hakukone-sitemap (generoidaan buildissa) |
| `r/` | Staattiset reseptisivut hakukoneille (generoidaan buildissa) |

Kuvien jälkeen: `python optimize_images.py` sitten `python build_recipes.py`

## Paikallinen ajo

```bash
python3 -m http.server 8080
```
