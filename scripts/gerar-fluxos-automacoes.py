"""Gera os fluxogramas animados (SVG + SMIL) da página automacoes.html e grava dentro dela.

Por que um gerador: os dois fluxos (n8n e Make) são desenhos com dezenas de coordenadas e de tempos
sincronizados. Escrever à mão é fácil de errar; aqui eles são DADOS (nós, ligações, horários) e o
script monta o SVG. O resultado vai estático no HTML: aparece sem JavaScript, não baixa nada e o
Google/IA leem o texto ao redor normalmente (o desenho é decorativo, aria-hidden).

Animação: SMIL (<animate>, <animateMotion>), suportado no Chrome, Safari e Firefox. Todas as peças usam
o mesmo ciclo (dur = T), então ficam sincronizadas sem script (sem JS, o ciclo repete sozinho).
Com JS, a página roda UMA execução quando a tela aparece, para no "Sucesso" (data-still) e o <button>
real posto sobre o botão desenhado roda de novo. Com "reduzir movimento", começa parado no fim.

Uso:  python3 scripts/gerar-fluxos-automacoes.py   (reescreve os trechos entre <!--GEN:x--> e <!--/GEN:x-->)
"""
import math
import pathlib
import re

PAGE = pathlib.Path(__file__).resolve().parent.parent / "automacoes.html"

# Ícones (grade 24, traço) — os mesmos de js/fluxos.js. Nada de logo de marca.
IC = {
    "chat": "M20 11.5a8 8 0 0 1-11.6 7.1L4 20l1.2-4A8 8 0 1 1 20 11.5zM9 10h6M9 13.5h4",
    "spark": "M12 3l1.9 5.1L19 10l-5.1 1.9L12 17l-1.9-5.1L5 10l5.1-1.9zM19 15.5l.7 1.8 1.8.7-1.8.7-.7 1.8-.7-1.8-1.8-.7 1.8-.7z",
    "chip": "M7 7h10v10H7zM10 10h4v4h-4zM9.5 3v4M14.5 3v4M9.5 17v4M14.5 17v4M3 9.5h4M3 14.5h4M17 9.5h4M17 14.5h4",
    "db": "M4 6c0-1.7 3.6-3 8-3s8 1.3 8 3-3.6 3-8 3-8-1.3-8-3zM4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3",
    "split": "M3 12h4c4 0 5-6 9-6h3M7 12c4 0 5 6 9 6h3M17 3l3 3-3 3M17 15l3 3-3 3",
    "crm": "M3 5h18v14H3zM10 11a2 2 0 1 1-4 0 2 2 0 0 1 4 0zM5 16.5c.6-1.4 1.7-2 3-2s2.4.6 3 2M14 10h4M14 14h4",
    "mail": "M3 6h18v12H3zM3 7l9 6 9-6",
    "router": "M3 12h4M7 12c4 0 5-6 10-6M7 12h10M7 12c4 0 5 6 10 6M16 4l2 2-2 2M16 10l2 2-2 2M16 16l2 2-2 2",
    "sheet": "M4 4h16v16H4zM4 9h16M4 14.5h16M10 4v16",
    "funnel": "M4 5h16l-6 7.5V18l-4 2v-7.5z",
    "check": "M5 12.5l4.5 4.5L19 7.5",
    "bolt": "M13 2L4 14h7l-1 8 9-12h-7z",
    "cart": "M3 4h2.5l2.2 11h10.6L20.5 7H7M9.5 20a1 1 0 1 0 0-2 1 1 0 0 0 0 2zM17 20a1 1 0 1 0 0-2 1 1 0 0 0 0 2z",
    "doc": "M6 3h8l4 4v14H6zM14 3v4h4M9 12h6M9 16h6",
    "flask": "M9 3h6M10 3v6.2L4.6 18.4A1.8 1.8 0 0 0 6.2 21h11.6a1.8 1.8 0 0 0 1.6-2.6L14 9.2V3M7.4 15h9.2",
    "play": "M8 5.5v13l10.5-6.5z",
}
FILLED = {"bolt", "play"}

FONT = "Outfit,'Outfit Fallback',Arial,sans-serif"


def f(v):
    """Número curto no SVG (sem 12.000000)."""
    s = f"{v:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def icon(k, cx, cy, size, color, width=1.8):
    sc = size / 24
    fill = color if k in FILLED else "none"
    stroke = "none" if k in FILLED else color
    return (f'<path d="{IC[k]}" transform="translate({f(cx - size / 2)} {f(cy - size / 2)}) scale({f(sc)})" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{f(width / sc)}" stroke-linecap="round" stroke-linejoin="round"/>')


class TL:
    """Linha do tempo de um ciclo de T segundos (todas as animações repetem juntas)."""

    def __init__(self, T):
        self.T = T

    def anim(self, attr, pts, extra=""):
        T = self.T
        pts = sorted(pts, key=lambda p: p[0])
        if pts[0][0] > 0:
            pts = [(0, pts[0][1])] + pts
        if pts[-1][0] < T:
            pts = pts + [(T, pts[-1][1])]
        vals = ";".join(str(v) for _, v in pts)
        kts = ";".join(f(t / T) for t, _ in pts)
        return (f'<animate attributeName="{attr}" dur="{f(T)}s" repeatCount="indefinite" '
                f'values="{vals}" keyTimes="{kts}"{extra}/>')

    def show(self, a, b, fade=0.15, lo=0, hi=1):
        """Opacidade: some até a, aparece em a, fica até b, some (b = início do reset)."""
        return self.anim("opacity", [(0, lo), (a, lo), (a + fade, hi), (b, hi), (b + fade * 2, lo)])

    def motion(self, path_id, a, b, keep=False):
        T = self.T
        kp = "0;0;1;1"
        kt = f"0;{f(a / T)};{f(b / T)};1"
        return (f'<animateMotion dur="{f(T)}s" repeatCount="indefinite" calcMode="linear" keyPoints="{kp}" '
                f'keyTimes="{kt}"><mpath href="#{path_id}"/></animateMotion>')


def run_button(tl, R, btn, color, ic, t_done, label_idle="Executar de novo"):
    """Botão desenhado no canvas (o clique é de um <button> HTML posto exatamente em cima, ver wrap()).
    Enquanto roda: apagado e "Executando…"; ao terminar: aceso e pronto para rodar de novo."""
    x, y, w, h = btn
    cy = y + h / 2
    tx = x + 34
    return (f'<g><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{f(h / 2)}" fill="{color}" opacity=".55">'
            f'{tl.anim("opacity", [(0, .55), (t_done, .55), (t_done + .15, 1), (R, 1), (R + .2, .55)])}</rect>'
            f'{icon(ic, x + 19, cy, 14, "#fff", 2)}'
            f'<text x="{tx}" y="{f(cy + 4.3)}" font-size="12.5" font-weight="700" fill="#fff">{tl.show(0, t_done, .1)}Executando…</text>'
            f'<text x="{tx}" y="{f(cy + 4.3)}" font-size="12.5" font-weight="700" fill="#fff" opacity="0">{tl.show(t_done, R)}{label_idle}</text></g>')


def wrap(svg, vb, btn, label):
    """SVG + <button> real sobre o botão desenhado (posição em % do viewBox: acompanha qualquer largura)."""
    W, H = vb
    x, y, w, h = btn
    pad = 4
    st = (f"left:{f((x - pad) / W * 100)}%;top:{f((y - pad) / H * 100)}%;"
          f"width:{f((w + 2 * pad) / W * 100)}%;height:{f((h + 2 * pad) / H * 100)}%")
    return (f'<div class="flow-box">{svg}<button type="button" class="flow-run" style="{st}" '
            f'aria-label="{label}" data-umami-event="executar-fluxo-automacoes"></button></div>')


# ======================================================================================
# n8n — "Atendimento com IA no WhatsApp"
# ======================================================================================
N8N = dict(bg="#1c1b25", dot="rgba(255,255,255,.08)", nb="#2a2935", ns="#77768a", t="#ebeaf2", ts="#a2a1b4",
           eg="#6d6c80", ok="#3ac47d", run="#ff9b45", acc="#b26bff")

# tempos (s) — ciclo de 10 s
N8N_T = 10.0
N8N_RESET = 9.0
RUN = {  # nó: (começa a rodar, termina)
    "in": (0.3, 0.8), "agent": (1.3, 3.0), "model": (1.5, 2.5), "mem": (1.7, 2.2), "tool": (2.2, 2.8),
    "if": (3.5, 3.9), "crm": (4.4, 4.9), "out": (5.4, 5.9),
}
EDGE_T = {"e1": (0.8, 1.3), "e2": (3.0, 3.5), "e3": (3.9, 4.4), "e4": (4.9, 5.4)}
DONE_AT = 6.0

N8N_NODES = {
    "in": dict(kind="trigger", icon="chat", ic="#25d366", label="WhatsApp", sub="nova mensagem"),
    "agent": dict(kind="agent", icon="spark", ic="#b26bff", label="Agente de IA", sub="entende e responde"),
    "model": dict(kind="sub", icon="chip", ic="#d9c2ff", label="Modelo de IA"),
    "mem": dict(kind="sub", icon="db", ic="#d9c2ff", label="Memória"),
    "tool": dict(kind="sub", icon="crm", ic="#d9c2ff", label="Ferramenta"),
    "if": dict(kind="node", icon="split", ic="#7fd3a8", label="Lead quente?", sub="condição"),
    "crm": dict(kind="node", icon="crm", ic="#7cc4ff", label="CRM", sub="criar negócio"),
    "out": dict(kind="node", icon="chat", ic="#25d366", label="WhatsApp", sub="avisar vendedor"),
    "sheet": dict(kind="node", icon="sheet", ic="#3ac47d", label="Planilha", sub="nutrir depois"),
}

# Duas montagens: larga (computador/tablet) e em coluna (celular)
LAYOUT_H = dict(
    vb=(780, 322), lab="below",
    box={"in": (24, 92, 76, 76), "agent": (150, 92, 172, 76), "if": (384, 92, 76, 76),
         "crm": (534, 24, 76, 76), "out": (680, 24, 76, 76), "sheet": (534, 186, 76, 76),
         "model": (166, 262, 20), "mem": (236, 262, 20), "tool": (306, 262, 20)},
    edges=[("e1", "in", "r", "agent", "l", None), ("e2", "agent", "r", "if", "l", None),
           ("e3", "if", "r1", "crm", "l", "sim"), ("e4", "crm", "r", "out", "l", None),
           ("e5", "if", "r2", "sheet", "l", "não")],
    subs=[("model", 186), ("mem", 236), ("tool", 286)],
    status=(18, 20), btn=(360, 276, 150, 32),
)
LAYOUT_V = dict(
    vb=(360, 640), lab="right",
    box={"in": (26, 64, 64, 64), "agent": (26, 176, 250, 64), "if": (26, 360, 64, 64),
         "crm": (26, 466, 64, 64), "out": (26, 566, 64, 64), "sheet": (262, 466, 64, 64),
         "model": (128, 290, 17), "mem": (196, 290, 17), "tool": (264, 290, 17)},
    edges=[("e1", "in", "b", "agent", "t", None), ("e2", "agent", "b", "if", "t", None),
           ("e3", "if", "b", "crm", "t", "sim"), ("e4", "crm", "b", "out", "t", None),
           ("e5", "if", "r2", "sheet", "t", "não")],
    subs=[("model", 128), ("mem", 196), ("tool", 264)],
    status=(18, 18), btn=(192, 15, 150, 32),
)


def port(box, side, vertical):
    x, y, w, h = box
    if side == "r":
        return (x + w, y + h / 2)
    if side == "r1":
        return (x + w, y + h / 2 - 14)
    if side == "r2":
        return (x + w, y + h / 2 + 14)
    if side == "l":
        return (x, y + h / 2)
    if side == "b":
        return (x + (32 if vertical else w / 2), y + h)
    if side == "t":
        return (x + (32 if vertical else w / 2), y)
    raise ValueError(side)


def bez(p1, s1, p2, s2):
    (x1, y1), (x2, y2) = p1, p2
    d = max(26, abs(x2 - x1) / 2 if s1.startswith("r") and s2 == "l" else abs(y2 - y1) / 2)
    c1 = (x1 + d, y1) if s1.startswith("r") else (x1, y1 + d)
    c2 = (x2 - d, y2) if s2 == "l" else (x2, y2 - max(26, abs(y2 - y1) / 2))
    return (p1, c1, c2, p2)


def bez_pt(b, t):
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = b
    m = 1 - t
    return (m**3 * x0 + 3 * m * m * t * x1 + 3 * m * t * t * x2 + t**3 * x3,
            m**3 * y0 + 3 * m * m * t * y1 + 3 * m * t * t * y2 + t**3 * y3)


def bez_d(b):
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = b
    return f"M{f(x0)} {f(y0)}C{f(x1)} {f(y1)} {f(x2)} {f(y2)} {f(x3)} {f(y3 if True else y3)}"


def n8n_svg(L, pid):
    tl = TL(N8N_T)
    W, H = L["vb"]
    vertical = L["lab"] == "right"
    C = N8N
    o = []
    o.append(f'<svg class="flow-svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
             f'aria-labelledby="{pid}-t" xmlns="http://www.w3.org/2000/svg" font-family="{FONT}">')
    o.append(f'<title id="{pid}-t">Fluxo de exemplo no n8n: mensagem no WhatsApp, agente de IA, condição '
             f'"lead quente?", criação do negócio no CRM e aviso ao vendedor.</title>')
    o.append(f'<defs><pattern id="{pid}-dots" width="22" height="22" patternUnits="userSpaceOnUse">'
             f'<circle cx="1.2" cy="1.2" r="1.2" fill="{C["dot"]}"/></pattern>'
             f'<marker id="{pid}-ar" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
             f'<path d="M0 1L9 5L0 9z" fill="{C["eg"]}"/></marker>'
             f'<marker id="{pid}-ag" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
             f'<path d="M0 1L9 5L0 9z" fill="{C["ok"]}"/></marker></defs>')
    o.append(f'<rect width="{W}" height="{H}" fill="url(#{pid}-dots)"/>')

    R = N8N_RESET
    # ---- ligações de sub-nós (tracejadas, embaixo do agente)
    ax, ay, aw, ah = L["box"]["agent"]
    for sid, px in L["subs"]:
        cx, cy, r = L["box"][sid]
        d = f"M{f(px)} {f(ay + ah)}C{f(px)} {f(ay + ah + 30)} {f(cx)} {f(cy - r - 30)} {f(cx)} {f(cy - r)}"
        o.append(f'<path d="{d}" fill="none" stroke="{C["eg"]}" stroke-width="1.6" stroke-dasharray="4 4"/>')
        a, b = RUN[sid]
        o.append(f'<path d="{d}" fill="none" stroke="{C["acc"]}" stroke-width="2" stroke-dasharray="4 4" opacity="0">'
                 f'{tl.show(a - .1, b, .1)}'
                 f'<animate attributeName="stroke-dashoffset" from="16" to="0" dur=".6s" repeatCount="indefinite"/></path>')
        o.append(f'<path d="{d}" fill="none" stroke="{C["ok"]}" stroke-width="1.6" stroke-dasharray="4 4" opacity="0">'
                 f'{tl.show(b, R)}</path>')
        o.append(f'<circle cx="{f(px)}" cy="{f(ay + ah)}" r="3.5" fill="{C["nb"]}" stroke="{C["ns"]}" stroke-width="1.4"/>')

    # ---- ligações principais
    for eid, a_, sa, b_, sb, lab in L["edges"]:
        p1 = port(L["box"][a_], sa, vertical)
        p2 = port(L["box"][b_], sb, vertical)
        bz = bez(p1, sa, p2, sb)
        d = bez_d(bz)
        path_id = f"{pid}-{eid}"
        o.append(f'<path id="{path_id}" d="{d}" fill="none" stroke="{C["eg"]}" stroke-width="2" marker-end="url(#{pid}-ar)"/>')
        if lab:
            if not vertical:  # perto da saída do IF, acima da linha
                lx, ly = bez_pt(bz, .22)
                o.append(f'<text x="{f(lx)}" y="{f(ly - 8)}" font-size="10.5" fill="{C["ts"]}" text-anchor="middle">{lab}</text>')
            elif sa == "b":  # descendo: à esquerda da linha
                lx, ly = bez_pt(bz, .45)
                o.append(f'<text x="{f(lx - 9)}" y="{f(ly + 4)}" font-size="10.5" fill="{C["ts"]}" text-anchor="end">{lab}</text>')
            else:  # saindo para a direita: acima da curva
                lx, ly = bez_pt(bz, .3)
                o.append(f'<text x="{f(lx)}" y="{f(ly - 8)}" font-size="10.5" fill="{C["ts"]}" text-anchor="middle">{lab}</text>')
        if eid in EDGE_T:
            a, b = EDGE_T[eid]
            o.append(f'<path d="{d}" fill="none" stroke="{C["ok"]}" stroke-width="2.2" marker-end="url(#{pid}-ag)" opacity="0">{tl.show(b, R)}</path>')
            mx, my = bez_pt(bz, .5)
            if vertical:
                tx, ty, anc = mx + 10, my + 4, "start"
            else:
                tx, ty, anc = mx, my - 9, "middle"
            if not (vertical and eid == "e2") and not (not vertical and eid == "e3"):
                o.append(f'<text x="{f(tx)}" y="{f(ty)}" font-size="10" font-weight="600" fill="{C["ok"]}" text-anchor="{anc}" opacity="0">1 item{tl.show(b, R)}</text>')
            # pacote de dados andando na ligação
            o.append(f'<g opacity="0">{tl.anim("opacity", [(0, 0), (a, 0), (a + .05, 1), (b - .05, 1), (b, 0)])}'
                     f'<circle r="8" fill="{C["run"]}" opacity=".28"/><circle r="4" fill="#fff"/>'
                     f'{tl.motion(path_id, a, b)}</g>')

    # ---- nós
    for nid, n in N8N_NODES.items():
        bx = L["box"][nid]
        run = RUN.get(nid)
        if n["kind"] == "sub":
            cx, cy, r = bx
            o.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{C["nb"]}" stroke="{C["ns"]}" stroke-width="1.5"/>')
            if run:
                a, b = run
                o.append(f'<circle cx="{cx}" cy="{cy}" r="{r + 4}" fill="none" stroke="{C["run"]}" stroke-width="2" opacity="0">{tl.show(a, b, .1)}</circle>')
                o.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{C["ok"]}" stroke-width="2" opacity="0">{tl.show(b, R)}</circle>')
            o.append(icon(n["icon"], cx, cy, r * 1.05, n["ic"], 1.6))
            o.append(f'<text x="{cx}" y="{f(cy + r + 16)}" font-size="{10.5 if vertical else 11}" fill="{C["ts"]}" text-anchor="middle">{n["label"]}</text>')
            continue
        x, y, w, h = bx
        if n["kind"] == "trigger":
            rr = h / 2 - 4
            shape = (f'M{f(x + rr)} {y}H{x + w - 10}A10 10 0 0 1 {x + w} {y + 10}V{y + h - 10}A10 10 0 0 1 {x + w - 10} {y + h}'
                     f'H{f(x + rr)}A{f(rr)} {f(h / 2)} 0 0 1 {f(x + rr)} {y}Z')
        else:
            shape = f'M{x + 10} {y}H{x + w - 10}A10 10 0 0 1 {x + w} {y + 10}V{y + h - 10}A10 10 0 0 1 {x + w - 10} {y + h}H{x + 10}A10 10 0 0 1 {x} {y + h - 10}V{y + 10}A10 10 0 0 1 {x + 10} {y}Z'
        o.append(f'<path d="{shape}" fill="{C["nb"]}" stroke="{C["ns"]}" stroke-width="1.5"/>')
        if run:
            a, b = run
            o.append(f'<path d="{shape}" fill="none" stroke="{C["run"]}" stroke-width="2.5" opacity="0">{tl.show(a, b, .1)}</path>')
            o.append(f'<path d="{shape}" fill="none" stroke="{C["ok"]}" stroke-width="2.2" opacity="0">{tl.show(b, R)}</path>')
            # selo de "executado" (canto inferior direito, como no n8n)
            o.append(f'<g opacity="0">{tl.show(b, R)}<circle cx="{x + w - 12}" cy="{y + h - 12}" r="8" fill="{C["ok"]}"/>'
                     f'{icon("check", x + w - 12, y + h - 12, 11, "#fff", 2.6)}</g>')
        if n["kind"] == "agent":
            o.append(icon(n["icon"], x + 34, y + h / 2, 30, n["ic"], 1.7))
            o.append(f'<text x="{x + 62}" y="{f(y + h / 2 - 2)}" font-size="15" font-weight="700" fill="{C["t"]}">{n["label"]}</text>')
            o.append(f'<text x="{x + 62}" y="{f(y + h / 2 + 15)}" font-size="11.5" fill="{C["ts"]}">{n["sub"]}</text>')
            continue
        o.append(icon(n["icon"], x + w / 2, y + h / 2, h * .42, n["ic"], 1.8))
        if n["kind"] == "trigger":
            o.append(icon("bolt", x - 2, y + h / 2, 13, C["run"], 1))
        if L["lab"] == "below":
            o.append(f'<text x="{f(x + w / 2)}" y="{y + h + 18}" font-size="13" font-weight="600" fill="{C["t"]}" text-anchor="middle">{n["label"]}</text>')
            o.append(f'<text x="{f(x + w / 2)}" y="{y + h + 33}" font-size="11" fill="{C["ts"]}" text-anchor="middle">{n["sub"]}</text>')
        else:
            if nid == "sheet":
                o.append(f'<text x="{f(x + w / 2)}" y="{y + h + 18}" font-size="13" font-weight="600" fill="{C["t"]}" text-anchor="middle">{n["label"]}</text>')
                o.append(f'<text x="{f(x + w / 2)}" y="{y + h + 33}" font-size="11" fill="{C["ts"]}" text-anchor="middle">{n["sub"]}</text>')
            else:
                ty = y + h / 2 - (6 if nid != "if" else 20)
                o.append(f'<text x="{x + w + 16}" y="{f(ty)}" font-size="14" font-weight="600" fill="{C["t"]}">{n["label"]}</text>')
                o.append(f'<text x="{x + w + 16}" y="{f(ty + 17)}" font-size="11.5" fill="{C["ts"]}">{n["sub"]}</text>')

    # ---- status da execução (canto superior esquerdo)
    sx, sy = L["status"]
    o.append(f'<g font-size="11.5" font-weight="600">'
             f'<g opacity="0">{tl.show(0, DONE_AT - .15, .1)}<rect x="{sx}" y="{sy}" width="148" height="26" rx="13" fill="rgba(255,155,69,.12)" stroke="rgba(255,155,69,.45)"/>'
             f'<circle cx="{sx + 15}" cy="{sy + 13}" r="4" fill="{C["run"]}">{tl.anim("opacity", [(0, 1), (.5, .3), (1, 1), (1.5, .3), (2, 1), (2.5, .3), (3, 1), (3.5, .3), (4, 1), (4.5, .3), (5, 1), (5.5, .3), (6, 1)])}</circle>'
             f'<text x="{sx + 26}" y="{sy + 17}" fill="#ffc48f">Executando fluxo…</text></g>'
             f'<g opacity="0">{tl.show(DONE_AT, R)}<rect x="{sx}" y="{sy}" width="164" height="26" rx="13" fill="rgba(58,196,125,.12)" stroke="rgba(58,196,125,.45)"/>'
             f'{icon("check", sx + 15, sy + 13, 12, C["ok"], 2.6)}'
             f'<text x="{sx + 26}" y="{sy + 17}" fill="#8fe6b6">Sucesso · em 1,9 s</text></g></g>')
    o.append(run_button(tl, R, L["btn"], "#ff6d5a", "flask", DONE_AT))
    o.append("</svg>")
    return "".join(o)


# ======================================================================================
# Make — "Venda aprovada → planilha, e-mail e nota"
# ======================================================================================
MK = dict(bg="#f1f1f6", dot="rgba(40,40,90,.09)", t="#272733", ts="#6e6e82", line="#c7c7d6", run="#6d28d9", ok="#1f9d55")
MK_T = 9.0
MK_RESET = 8.1
MK_VB = (500, 340)
MK_BTN = (16, 294, 148, 32)


def make_svg(pid):
    tl = TL(MK_T)
    W, H = 500, 340
    C = MK
    R = MK_RESET
    o = []
    o.append(f'<svg class="flow-svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="{pid}-t" '
             f'xmlns="http://www.w3.org/2000/svg" font-family="{FONT}">')
    o.append(f'<title id="{pid}-t">Cenário de exemplo no Make: venda aprovada no checkout, roteador e três caminhos: '
             f'registrar na planilha, enviar o acesso por e-mail e emitir a nota fiscal.</title>')
    o.append(f'<defs><pattern id="{pid}-dots" width="20" height="20" patternUnits="userSpaceOnUse"><circle cx="1.2" cy="1.2" r="1.2" fill="{C["dot"]}"/></pattern></defs>')
    o.append(f'<rect width="{W}" height="{H}" fill="url(#{pid}-dots)"/>')

    trig = (78, 150, 38)
    rout = (196, 150, 22)
    br = [(350, 52, 31, "#18a058", "sheet", "Planilha", "registrar venda", (2.1, 2.7), (2.7, 3.1)),
          (350, 150, 31, "#1d8cf0", "mail", "E-mail", "enviar acesso", (3.1, 3.7), (3.7, 4.1)),
          (350, 248, 31, "#f08c00", "doc", "Nota fiscal", "emitir NF-e", (4.1, 4.9), (4.9, 5.3))]

    def dotted(d, path_id, a, b):
        s = [f'<path id="{path_id}" d="{d}" fill="none" stroke="{C["line"]}" stroke-width="5" stroke-linecap="round" stroke-dasharray="0 10"/>']
        s.append(f'<path d="{d}" fill="none" stroke="{C["run"]}" stroke-width="5" stroke-linecap="round" stroke-dasharray="0 10" opacity="0">'
                 f'{tl.show(a, R)}<animate attributeName="stroke-dashoffset" from="20" to="0" dur=".5s" repeatCount="indefinite"/></path>')
        s.append(f'<g opacity="0">{tl.anim("opacity", [(0, 0), (a, 0), (a + .05, 1), (b - .05, 1), (b, 0)])}'
                 f'<circle r="9" fill="{C["run"]}" opacity=".22"/><circle r="4.5" fill="{C["run"]}"/>{tl.motion(path_id, a, b)}</g>')
        return "".join(s)

    tx, ty, tr = trig
    rx, ry, rr = rout
    o.append(dotted(f"M{tx + tr + 6} {ty}L{rx - rr - 6} {ry}", f"{pid}-c0", 1.2, 1.8))
    for i, (cx, cy, r, col, ic, lab, sub, (a, b), run) in enumerate(br):
        d = f"M{rx + rr + 4} {ry}C{rx + 70} {ry} {cx - 90} {cy} {cx - r - 7} {cy}"
        o.append(dotted(d, f"{pid}-c{i + 1}", a, b))
    # filtro no 3º caminho (só quando o cliente pediu nota)
    fx, fy = 262, 214
    o.append(f'<circle cx="{fx}" cy="{fy}" r="11" fill="#fff" stroke="{C["line"]}" stroke-width="1.5"/>')
    o.append(f'<circle cx="{fx}" cy="{fy}" r="11" fill="#e9f7ef" stroke="{C["ok"]}" stroke-width="1.8" opacity="0">{tl.show(4.45, R)}</circle>')
    o.append(icon("funnel", fx, fy, 12, C["ts"], 1.8))
    o.append(f'<text x="{fx - 16}" y="{fy + 4}" font-size="10.5" fill="{C["ts"]}" text-anchor="end">se pediu nota</text>')

    def module(cx, cy, r, col, ic, lab, sub, run, trigger=False):
        a, b = run
        s = [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{col}"/>',
             f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="rgba(0,0,0,.08)" stroke-width="2"/>',
             icon(ic, cx, cy, r * 1.05, "#fff", 2.1)]
        # anel girando enquanto o módulo processa
        s.append(f'<circle cx="{cx}" cy="{cy}" r="{r + 6}" fill="none" stroke="{C["run"]}" stroke-width="2.5" stroke-dasharray="18 10" opacity="0">'
                 f'{tl.show(a, b, .08)}<animateTransform attributeName="transform" type="rotate" from="0 {cx} {cy}" to="360 {cx} {cy}" dur="1.2s" repeatCount="indefinite"/></circle>')
        # bolha com a quantidade de operações (o "1" do Make)
        bx, by = cx + r * .74, cy - r * .74
        s.append(f'<g opacity="0">{tl.show(b, R, .1)}<circle cx="{f(bx)}" cy="{f(by)}" r="11" fill="{C["run"]}" stroke="#fff" stroke-width="2">'
                 f'{tl.anim("r", [(0, 0), (b, 0), (b + .12, 14), (b + .24, 11)])}</circle>'
                 f'<text x="{f(bx)}" y="{f(by + 4)}" font-size="11.5" font-weight="700" fill="#fff" text-anchor="middle">1</text></g>')
        if trigger:
            s.append(f'<circle cx="{f(cx - r * .74)}" cy="{f(cy - r * .74)}" r="10" fill="#fff" stroke="{C["line"]}" stroke-width="1.5"/>')
            s.append(icon("bolt", cx - r * .74, cy - r * .74, 11, C["run"], 1))
            s.append(f'<text x="{cx}" y="{cy + r + 21}" font-size="14" font-weight="700" fill="{C["t"]}" text-anchor="middle">{lab}</text>')
            s.append(f'<text x="{cx}" y="{cy + r + 37}" font-size="11.5" fill="{C["ts"]}" text-anchor="middle">{sub}</text>')
        else:
            s.append(f'<text x="{cx + r + 14}" y="{cy - 2}" font-size="14" font-weight="700" fill="{C["t"]}">{lab}</text>')
            s.append(f'<text x="{cx + r + 14}" y="{cy + 14}" font-size="11.5" fill="{C["ts"]}">{sub}</text>')
        return "".join(s)

    o.append(module(tx, ty, tr, "#7c3aed", "cart", "Checkout", "venda aprovada", (0.6, 1.2), trigger=True))
    # roteador
    o.append(f'<circle cx="{rx}" cy="{ry}" r="{rr}" fill="#8a8aa0"/>{icon("router", rx, ry, 22, "#fff", 2)}')
    o.append(f'<circle cx="{rx}" cy="{ry}" r="{rr + 5}" fill="none" stroke="{C["run"]}" stroke-width="2.5" opacity="0">{tl.show(1.8, 2.1, .08)}</circle>')
    o.append(f'<text x="{rx}" y="{ry + rr + 17}" font-size="11" fill="{C["ts"]}" text-anchor="middle">roteador</text>')
    for (cx, cy, r, col, ic, lab, sub, _edge, run) in br:
        o.append(module(cx, cy, r, col, ic, lab, sub, run))

    # botão "Executar uma vez" (como o Run once do Make): agora clicável de verdade
    o.append(run_button(tl, R, MK_BTN, C["run"], "play", 5.4))
    o.append(f'<g opacity="0">{tl.show(5.4, R)}<text x="{W - 16}" y="{H - 25}" font-size="11.5" font-weight="600" fill="{C["ok"]}" text-anchor="end">✓ 5 operações · 1,4 s</text></g>')
    o.append("</svg>")
    return "".join(o)


def main():
    blocks = {
        "n8n-h": wrap(n8n_svg(LAYOUT_H, "nh"), LAYOUT_H["vb"], LAYOUT_H["btn"], "Executar o fluxo do n8n de novo"),
        "n8n-v": wrap(n8n_svg(LAYOUT_V, "nv"), LAYOUT_V["vb"], LAYOUT_V["btn"], "Executar o fluxo do n8n de novo"),
        "make": wrap(make_svg("mk"), MK_VB, MK_BTN, "Executar o cenário do Make de novo"),
    }
    html = PAGE.read_text(encoding="utf-8")
    for k, svg in blocks.items():
        pat = re.compile(rf"(<!--GEN:{re.escape(k)}-->).*?(<!--/GEN:{re.escape(k)}-->)", re.S)
        if not pat.search(html):
            raise SystemExit(f"marcador GEN:{k} não encontrado em {PAGE.name}")
        html = pat.sub(lambda m: m.group(1) + svg + m.group(2), html)
    PAGE.write_text(html, encoding="utf-8")
    print("ok:", {k: len(v) for k, v in blocks.items()})


if __name__ == "__main__":
    main()
