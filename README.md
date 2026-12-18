# richarddev.com.br — portfólio de Richard Barbosa

Cópia completa do site publicado na Hostinger (site estático, LiteSpeed + CDN da Hostinger).

| Arquivo / pasta | O que é |
|---|---|
| `index.html` | Home (serviços, quem sou, projetos, automações, copy, contato) |
| `automacoes.html` | Página de Automações (n8n, Make, Python e IA), com quatro fluxos de exemplo animados |
| `seo.html` | Página de SEO e SEO para IA |
| `blog.html` | Blog — A Engenharia da Persuasão |
| `privacidade.html`, `termos.html` | Política de Privacidade (LGPD) e Termos de Uso |
| `index.md` | Versão em Markdown da home, para agentes de IA (servida também em `/` quando o pedido traz `Accept: text/markdown`) |
| `llms.txt` | Resumo do site para IAs, com links para as páginas principais |
| `.htaccess` | Negociação de Markdown, cabeçalho `Link` e charset do `llms.txt` |
| `robots.txt`, `sitemap.xml` | Regras para robôs (com `Content-Signal`) e mapa do site |
| `paginas/`, `sistemas/`, `fotos/`, `blog/` | Imagens originais |
| `otimizadas/` | Versões leves das imagens, geradas por `scripts/otimizar-imagens.py` |
| `scripts/gerar-fluxos-automacoes.py` | Gera os fluxogramas (SVG animado) do n8n e do Make dentro de `automacoes.html`; rode de novo após mudar nós, textos ou tempos |
| `css/`, `js/` | Estilos e scripts dos fluxos e da demo de SEO |
| `.hostinger/site.json` | Destino e regras de deploy |

**Ao mudar o conteúdo da home:** atualize também `index.md` e `llms.txt`.

**Analytics:** Umami Cloud (sem cookies), em cloud.umami.is. Cliques de WhatsApp marcados com `data-umami-event`.
