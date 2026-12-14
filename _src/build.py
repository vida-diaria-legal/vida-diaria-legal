"""Gera o site vidadiariaapp.com a partir de modelos + textos por idioma.

Uso (a partir da raiz do repositório do site):
    python _src/build.py

Os textos próprios do site estão em _src/i18n/<idioma>.json. O que já existe na app
(nomes dos módulos, perguntas frequentes, vídeo de apresentação) é lido diretamente
do repositório da app, para o site nunca ficar desatualizado em relação a ela — por isso
APP_DIR tem de apontar para a pasta `app` do projeto.

A pasta _src começa com "_", por isso o GitHub Pages (Jekyll) não a publica.
Os Termos e a Privacidade também são gerados aqui, a partir do texto em
_src/legal/<idioma>/. Em português continuam nos endereços de sempre, /termos/ e
/privacidade/, porque é para lá que a app aponta — não mudar esses dois endereços.
"""
import html
import json
import re
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent
APP_DIR = Path('C:/Users/Eduardo/Desktop/Claude Code/app')
DOMAIN = 'https://vidadiariaapp.com'

# No dia da publicação, preencher estes dois e correr o build. É a única coisa que
# muda: os botões das lojas passam de "Em breve" a links a sério, e /baixar/ começa
# a mandar cada telemóvel para a loja certa.
#
# Isto importa mais do que parece. Os QR dos cartões finais dos 60 vídeos apontam
# todos para https://vidadiariaapp.com — nunca para uma loja — precisamente para
# que o destino se possa mudar aqui. Os vídeos estão congelados e já publicados no
# YouTube; um QR desenhado dentro de uma imagem não se corrige.
PLAY_URL = ''       # ex.: 'https://play.google.com/store/apps/details?id=com.vidadiariaapp.app'
APPSTORE_URL = ''   # ex.: 'https://apps.apple.com/app/id0000000000'
STORES_LIVE = bool(PLAY_URL and APPSTORE_URL)

# Ordem da grelha e ícones: iguais aos da tela inicial da app (app/lib/modules.ts).
MODULES = [
    ('meuDia', 'today-outline'),
    ('saude', 'fitness-outline'),
    ('financas', 'wallet-outline'),
    ('listaCompras', 'cart-outline'),
    ('contas', 'receipt-outline'),
    ('agenda', 'calendar-outline'),
    ('entretenimento', 'film-outline'),
    ('notasEscolares', 'school-outline'),
    ('veiculoPessoal', 'car-outline'),
]
FAQ_COUNT = 24

# Submódulos com texto próprio (janela ao clicar), na ordem e com os ícones das telas da
# app (ver app/app/modules/saude/index.tsx). Os nomes vêm da app: health.hub.<chave>.
SUBMODULES = {
    'saude': [
        ('dailyLog', 'scale-outline'),
        ('exams', 'flask-outline'),
        ('vaccines', 'medkit-outline'),
        ('hydration', 'water-outline'),
        ('bloodPressure', 'pulse-outline'),
        ('sleep', 'moon-outline'),
        ('medications', 'medical-outline'),
    ],
}
SUBMODULE_NAMES = {'saude': lambda app, k: app['health']['hub'][k]}

# Endereço de cada página de módulo (iguais em todos os idiomas: /pt/modules/health/ ...).
MODULE_SLUGS = {
    'meuDia': 'my-day',
    'saude': 'health',
    'financas': 'expenses',
    'listaCompras': 'groceries',
    'contas': 'bills',
    'agenda': 'schedule',
    'entretenimento': 'entertainment',
    'notasEscolares': 'school',
    'veiculoPessoal': 'vehicle',
}

esc = lambda s: html.escape(s, quote=True)

# Contador de visitas: Cloudflare Web Analytics (sem cookies, nao segue pessoas). O token e
# publico por natureza: vai escrito em todas as paginas. Fica so nas paginas do page() - de
# fora ficam a raiz e o /baixar/ (redirecionam logo) e o /conta/, que recebe os tokens da
# sessao no fragmento do endereco e nao deve ter scripts de terceiros. O site e servido pelo
# GitHub e nao passa pela Cloudflare, por isso a "configuracao automatica" do painel nao chega
# as paginas: e este script que conta. Painel: dash.cloudflare.com -> Web Analytics.
ANALYTICS = (
    "<!-- Cloudflare Web Analytics --><script defer src='https://static.cloudflareinsights.com/beacon.min.js' "
    "data-cf-beacon='{\"token\": \"a6ce70a0349145af92b5ebb1c9143d7b\"}'></script><!-- End Cloudflare Web Analytics -->"
)


def asset(path):
    """Endereço de um ficheiro de /assets com marca de versão (resumo do conteúdo).
    Sem isso, o navegador reaproveita a versão antiga guardada em cache e as mudanças de
    estilo ou do leitor não aparecem para quem já tinha visitado o site."""
    import hashlib
    digest = hashlib.sha1((SITE / path.lstrip('/')).read_bytes()).hexdigest()[:10]
    return f'{path}?v={digest}'


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


LANG_ORDER = ['pt', 'en', 'es', 'fr', 'de', 'it']


def site_languages():
    return sorted(p.stem for p in (SITE / '_src' / 'i18n').glob('*.json'))


def video_id(key, lang):
    """ID do vídeo daquele módulo (ou 'welcome') no idioma, lido da tabela da app."""
    src = (APP_DIR / 'lib' / 'module-videos.ts').read_text(encoding='utf-8')
    row = re.search(rf"^\s*{key}: \{{(.*?)\}},", src, re.M).group(1)
    m = re.search(rf"\b{lang}: '([^']*)'", row)
    return m.group(1) if m and m.group(1) else None


def welcome_video_id(lang):
    return video_id('welcome', lang)


def player_html(video, title, play_label):
    """Leitor igual ao da app — ver assets/player.js."""
    return f"""
  <div class="player" data-video="{video}">
    <div class="player-frame"><div class="player-slot"></div></div>
    <div class="player-head">
      <img src="/assets/mascot.png" alt="" width="36" height="36" />
      <span><strong>{esc(title)}</strong><span>Vida Diária App</span></span>
    </div>
    <div class="player-click"></div>
    <div class="player-progress"><span></span></div>
    <button class="player-poster" type="button" aria-label="{esc(play_label)}">
      <img src="/assets/mascot-blue.png" alt="" />
      <span class="player-play"><ion-icon name="play" aria-hidden="true"></ion-icon></span>
    </button>
  </div>
  <script src="{asset('/assets/player.js')}" defer></script>"""


def legal_links(lang):
    # Em português ficam os endereços de sempre, para onde a app aponta.
    if lang == 'pt':
        return '/termos/', '/privacidade/'
    return f'/{lang}/terms/', f'/{lang}/privacy/'


def name_html(text):
    """Nome de módulo: permite quebrar a linha depois da barra ("Ausgaben/Verbrauch"),
    senão o nome inteiro conta como uma só palavra e passa da largura do telemóvel."""
    return esc(text).replace('/', '/<wbr>')


def paragraphs(text):
    """Converte o texto da app (com quebras de linha) em parágrafos HTML."""
    blocks = [b.strip() for b in text.split('\n') if b.strip()]
    return ''.join(f'<p>{esc(b)}</p>' for b in blocks)


def page(lang, s, langs, current, title, body, path_suffix, alt_paths=None):
    terms, privacy = legal_links(lang)
    href_for = (lambda l: alt_paths[l]) if alt_paths else (lambda l: f'/{l}/{path_suffix}')
    # Escolha do idioma: um só botão (globo + idioma atual) que abre a lista, cada idioma
    # escrito no próprio idioma. Leva à mesma página no idioma escolhido.
    names = {l: load_json(SITE / '_src' / 'i18n' / f'{l}.json')['lang_name'] for l in langs}
    ordered = [l for l in LANG_ORDER if l in langs] + [l for l in langs if l not in LANG_ORDER]
    items = ''.join(
        f'<li><a href="{href_for(l)}" hreflang="{l}" lang="{l}"'
        f'{" aria-current=\"true\"" if l == lang else ""}>{esc(names[l])}'
        f'{"<ion-icon name=\"checkmark\" aria-hidden=\"true\"></ion-icon>" if l == lang else ""}</a></li>'
        for l in ordered
    )
    switch = (
        f'<details class="lang-menu"><summary aria-label="{esc(s["nav"]["language"])}">'
        f'<ion-icon name="globe-outline" aria-hidden="true"></ion-icon>'
        f'<span>{esc(names[lang])}</span>'
        f'<ion-icon class="chev" name="chevron-down" aria-hidden="true"></ion-icon></summary>'
        f'<ul>{items}</ul></details>'
    )
    alternates = ''.join(
        f'<link rel="alternate" hreflang="{l}" href="{DOMAIN}{href_for(l)}" />' for l in langs
    )
    # x-default: para quem não fala nenhum dos seis, e para o Google saber qual é a porta
    # de entrada do conjunto. É a raiz, que é precisamente a página que escolhe o idioma.
    alternates += f'<link rel="alternate" hreflang="x-default" href="{DOMAIN}/" />'
    nav_items = [('home', ''), ('faq', 'faq/'), ('support', 'support/')]
    nav = ''.join(
        f'<a href="/{lang}/{href}"{" aria-current=\"page\"" if key == current else ""}>{esc(s["nav"][key])}</a>'
        for key, href in nav_items
    )
    full_title = f'{title} — Vida Diária' if current != 'home' else 'Vida Diária'
    return f"""<!doctype html>
<html lang="{s['html_lang']}">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<script>
  // Marca o sistema de quem visita para a folha de estilo poder apagar o botão da
  // loja que não serve. Corre no <head>, antes de pintar, para o botão não chegar a
  // piscar aceso. iPad moderno diz ser Mac: o toque é o que o denuncia.
  (function (u) {{
    var d = document.documentElement;
    if (/iPhone|iPad|iPod/i.test(u) || (/Macintosh/.test(u) && navigator.maxTouchPoints > 1)) d.dataset.os = 'ios';
    else if (/Android/i.test(u)) d.dataset.os = 'android';
  }})(navigator.userAgent || '');
</script>
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(s['meta_description'])}" />
<link rel="icon" href="/assets/icon.png" />
<link rel="canonical" href="{DOMAIN}{href_for(lang)}" />
<meta property="og:type" content="website" />
<meta property="og:site_name" content="Vida Diária" />
<meta property="og:title" content="{esc(full_title)}" />
<meta property="og:description" content="{esc(s['meta_description'])}" />
<meta property="og:url" content="{DOMAIN}{href_for(lang)}" />
<meta property="og:image" content="{DOMAIN}/assets/og-image.png" />
<meta property="og:image:width" content="1200" />
<meta property="og:image:height" content="630" />
<meta property="og:image:alt" content="{esc(s['hero_title'])}" />
<meta property="og:locale" content="{s['html_lang']}" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:title" content="{esc(full_title)}" />
<meta name="twitter:description" content="{esc(s['meta_description'])}" />
<meta name="twitter:image" content="{DOMAIN}/assets/og-image.png" />
{alternates}
<link rel="stylesheet" href="{asset('/assets/site.css')}" />
<script type="module" src="https://unpkg.com/ionicons@7.1.0/dist/ionicons/ionicons.esm.js"></script>
</head>
<body class="page-{current}">
<header class="topbar">
<script>
  // Fecha a lista de idiomas ao tocar fora dela ou ao carregar em Esc.
  document.addEventListener('click', function (e) {{
    document.querySelectorAll('details.lang-menu[open]').forEach(function (d) {{ if (!d.contains(e.target)) d.open = false; }});
  }});
  // Abre a lista para o lado onde houver espaço (o botão pode ficar à esquerda quando o topo quebra linha).
  document.addEventListener('toggle', function (e) {{
    var d = e.target;
    if (!d.classList || !d.classList.contains('lang-menu') || !d.open) return;
    var ul = d.querySelector('ul');
    ul.classList.remove('to-right');
    if (ul.getBoundingClientRect().left < 8) ul.classList.add('to-right');
  }}, true);
  document.addEventListener('keydown', function (e) {{
    if (e.key === 'Escape') document.querySelectorAll('details.lang-menu[open]').forEach(function (d) {{ d.open = false; }});
  }});
</script>
  <div class="topbar-inner">
    <a class="brand" href="/{lang}/">
      <img src="/assets/mascot.png" alt="" width="40" height="40" />
      <span>Vida Diária</span>
    </a>
    {store_buttons(s, 'stores-top')}
    <nav class="nav" aria-label="{esc(s['nav']['home'])}">{nav}</nav>
    <nav class="langs" aria-label="{esc(s['nav']['language'])}">{switch}</nav>
  </div>
</header>
<main>
{body}
</main>
<footer class="footer">
  <div class="footer-inner">
    <a href="{terms}">{esc(s['footer_terms'])}</a>
    <a href="{privacy}">{esc(s['footer_privacy'])}</a>
    <a href="/{lang}/delete-account/">{esc(s['footer_delete'])}</a>
    <a href="mailto:contato@vidadiariaapp.com">contato@vidadiariaapp.com</a>
  </div>
</footer>
{ANALYTICS}
</body>
</html>
"""


def store_buttons(s, extra_class=''):
    # Enquanto PLAY_URL/APPSTORE_URL estiverem vazios, os botões são `<span>` mortos
    # com "Em breve"; assim que forem preenchidos, passam a `<a>` a sério sozinhos.
    # A classe `store-for-android`/`store-for-ios` deixa a folha de estilo dar
    # destaque ao botão da loja do aparelho de quem visita (ver `data-os` no <html>).
    def button(icon, name, href, platform):
        inner = (
            f'<ion-icon name="{icon}" aria-hidden="true"></ion-icon>'
            f'<span class="store-text"><span class="store-soon">{esc(s["stores_soon"])}</span>'
            f'<span class="store-name">{esc(name)}</span></span>'
        )
        if not href:
            return f'<span class="store" aria-disabled="true">{inner}</span>'
        live = (
            f'<ion-icon name="{icon}" aria-hidden="true"></ion-icon>'
            f'<span class="store-text"><span class="store-soon">{esc(s["stores_get"])}</span>'
            f'<span class="store-name">{esc(name)}</span></span>'
        )
        return f'<a class="store store-live store-for-{platform}" href="{href}">{live}</a>'

    cls = f'stores {extra_class}'.strip()
    play = button('logo-google-playstore', s['store_google'], PLAY_URL, 'android')
    apple = button('logo-apple', s['store_apple'], APPSTORE_URL, 'ios')
    return f'<div class="{cls}">{play}{apple}</div>'


def download_page(langs):
    """/baixar/ — manda cada aparelho para a sua loja.

    É o endereço a usar em QR novos, ligações curtas e no convite da app: um só
    link que serve Android e iPhone. Não tem texto nenhum de propósito, para não
    precisar de tradução — quando não consegue decidir (computador, ou lojas ainda
    por publicar), empurra para a raiz, que trata do idioma.
    """
    destinos = json.dumps({'android': PLAY_URL, 'ios': APPSTORE_URL})
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<meta name="robots" content="noindex" />
<title>Vida Diária</title>
<link rel="icon" href="/assets/icon.png" />
<script>
  (function () {{
    var destinos = {destinos};
    var ua = navigator.userAgent || '';
    // iPad moderno diz ser Mac: o toque é o que o denuncia.
    var ios = /iPhone|iPad|iPod/i.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
    var alvo = ios ? destinos.ios : (/Android/i.test(ua) ? destinos.android : '');
    window.location.replace(alvo || '/');
  }})();
</script>
</head>
<body>
<p><a href="/">Vida Diária</a></p>
</body>
</html>
"""


def account_page():
    """/conta/ — para onde os links de e-mail do Supabase levam depois de verificar.

    É o destino do **Site URL** do projeto Supabase, e por isso recebe o retorno de
    dois caminhos: a confirmação de conta (`type=signup`) e a troca de endereço
    (`type=email_change`). A recuperação de senha **não** passa por aqui — essa usa
    `{{ .RedirectTo }}`, que aponta para a própria app.

    Antes desta página, os dois caíam na raiz do site: a pessoa clicava no link, a
    conta ficava confirmada, e o que ela via era a página inicial, sem uma palavra.

    ⚠️ LIMPA O FRAGMENTO NO PRIMEIRO INSTANTE. O Supabase devolve os tokens da sessão
    em `#access_token=…&refresh_token=…`. O site não tem Supabase JS e não os usa, mas
    sem isto ficavam no histórico do navegador de quem clicou.

    ⚠️ DEGRADA BEM: se não reconhecer o `type`, mostra a mensagem neutra em vez de
    afirmar o que não sabe. Nunca diz "conta confirmada" sem o ter lido.

    ⚠️ O idioma vem do navegador, como na raiz — o Supabase redireciona para um URL
    fixo e não há como lhe passar o idioma escolhido na app.

    ⚠️ A "1 hora" do texto do link expirado é a definição **Email OTP expiration** do
    painel (Authentication → Sign In / Providers → Email), que a 24/11/2026 está em
    3600 s. Mudar lá obriga a mudar aqui.
    """
    textos = {
        'pt': {
            'signup': ['Conta confirmada!', 'Tudo certo. Já pode entrar no aplicativo Vida Diária com o seu e-mail e a sua senha.'],
            'email': ['E-mail alterado!', 'O seu novo endereço já está ativo. É com ele que vai entrar a partir de agora.'],
            'expirou': ['Este link expirou', 'Os links de confirmação valem 1 hora. Peça um novo no aplicativo — é rápido.'],
            'erro': ['Este link não funcionou', 'Ele pode já ter sido usado ou ter expirado. Peça um novo no aplicativo.'],
            'neutro': ['Pronto', 'Pode voltar ao aplicativo Vida Diária.'],
            'botao': 'Conhecer o Vida Diária',
        },
        'en': {
            'signup': ['Account confirmed!', 'All set. You can now sign in to the Vida Diária app with your email and password.'],
            'email': ['Email changed!', 'Your new address is active. Use it to sign in from now on.'],
            'expirou': ['This link has expired', 'Confirmation links are valid for 1 hour. Just request a new one in the app.'],
            'erro': ['This link did not work', 'It may have already been used, or it has expired. Request a new one in the app.'],
            'neutro': ['Done', 'You can go back to the Vida Diária app.'],
            'botao': 'Discover Vida Diária',
        },
        'es': {
            'signup': ['¡Cuenta confirmada!', 'Todo listo. Ya puede entrar en la aplicación Vida Diária con su correo y su contraseña.'],
            'email': ['¡Correo cambiado!', 'Su nueva dirección ya está activa. Es la que usará para entrar a partir de ahora.'],
            'expirou': ['Este enlace ha caducado', 'Los enlaces de confirmación duran 1 hora. Pida uno nuevo en la aplicación.'],
            'erro': ['Este enlace no funcionó', 'Puede que ya se haya usado o que haya caducado. Pida uno nuevo en la aplicación.'],
            'neutro': ['Listo', 'Puede volver a la aplicación Vida Diária.'],
            'botao': 'Descubrir Vida Diária',
        },
        'fr': {
            'signup': ['Compte confirmé !', 'Tout est prêt. Vous pouvez maintenant vous connecter à l\u2019application Vida Diária avec votre e-mail et votre mot de passe.'],
            'email': ['E-mail modifié !', 'Votre nouvelle adresse est active. C\u2019est avec elle que vous vous connecterez désormais.'],
            'expirou': ['Ce lien a expiré', 'Les liens de confirmation sont valables 1 heure. Demandez-en un nouveau dans l\u2019application.'],
            'erro': ['Ce lien n\u2019a pas fonctionné', 'Il a peut-être déjà été utilisé, ou il a expiré. Demandez-en un nouveau dans l\u2019application.'],
            'neutro': ['C\u2019est fait', 'Vous pouvez retourner dans l\u2019application Vida Diária.'],
            'botao': 'Découvrir Vida Diária',
        },
        'de': {
            'signup': ['Konto bestätigt!', 'Alles bereit. Sie können sich jetzt mit Ihrer E-Mail-Adresse und Ihrem Passwort in der Vida Diária App anmelden.'],
            'email': ['E-Mail-Adresse geändert!', 'Ihre neue Adresse ist aktiv. Melden Sie sich ab jetzt damit an.'],
            'expirou': ['Dieser Link ist abgelaufen', 'Bestätigungslinks gelten 1 Stunde. Fordern Sie einfach einen neuen in der App an.'],
            'erro': ['Dieser Link hat nicht funktioniert', 'Er wurde möglicherweise schon verwendet oder ist abgelaufen. Fordern Sie einen neuen in der App an.'],
            'neutro': ['Fertig', 'Sie können zur Vida Diária App zurückkehren.'],
            'botao': 'Vida Diária entdecken',
        },
        'it': {
            'signup': ['Account confermato!', 'Tutto pronto. Ora puoi accedere all\u2019app Vida Diária con la tua e-mail e la tua password.'],
            'email': ['E-mail modificata!', 'Il tuo nuovo indirizzo è attivo. È con quello che accederai d\u2019ora in poi.'],
            'expirou': ['Questo link è scaduto', 'I link di conferma valgono 1 ora. Richiedine uno nuovo nell\u2019app.'],
            'erro': ['Questo link non ha funzionato', 'Potrebbe essere già stato usato oppure è scaduto. Richiedine uno nuovo nell\u2019app.'],
            'neutro': ['Fatto', 'Puoi tornare all\u2019app Vida Diária.'],
            'botao': 'Scopri Vida Diária',
        },
    }
    dados = json.dumps(textos, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<meta name="robots" content="noindex" />
<title>Vida Diária</title>
<link rel="icon" href="/assets/icon.png" />
<style>
  body {{ margin:0; min-height:100vh; display:flex; align-items:center; justify-content:center;
         background:#D9D5CC; font-family:Helvetica,Arial,sans-serif; padding:24px; box-sizing:border-box; }}
  .cartao {{ max-width:420px; width:100%; background:#fff; border:1px solid #B8AC94; border-radius:18px;
            padding:32px 28px; text-align:center; box-sizing:border-box; }}
  img {{ width:84px; height:84px; border-radius:18px; display:block; margin:0 auto 18px; }}
  h1 {{ font-size:22px; color:#2E2A26; margin:0 0 12px; }}
  p {{ font-size:15px; line-height:22px; color:#6B6459; margin:0 0 24px; }}
  a.botao {{ display:inline-block; background:#1F6350; color:#fff; text-decoration:none;
             font-size:15px; font-weight:700; padding:13px 26px; border-radius:10px; }}
</style>
</head>
<body>
<div class="cartao">
  <img src="/assets/mascot.png" alt="Vida Diária" />
  <h1 id="t">Vida Diária</h1>
  <p id="m"></p>
  <a class="botao" id="b" href="/">Vida Diária</a>
</div>
<script>
  (function () {{
    var textos = {dados};

    // 1) Ler o fragmento e LIMPA-LO JA. O Supabase devolve aqui os tokens da sessao;
    //    sem isto ficavam no historico do navegador de quem clicou no link.
    var frag = (location.hash || '').replace(/^#/, '');
    if (frag) {{
      try {{ history.replaceState(null, '', location.pathname); }} catch (e) {{}}
    }}
    var p = {{}};
    frag.split('&').forEach(function (par) {{
      var i = par.indexOf('=');
      if (i > 0) p[decodeURIComponent(par.slice(0, i))] = decodeURIComponent(par.slice(i + 1).replace(/\+/g, ' '));
    }});

    // 2) O idioma vem do navegador, como na raiz do site.
    var disp = Object.keys(textos);
    var querem = (navigator.languages || [navigator.language || 'pt']).map(function (l) {{ return l.slice(0, 2).toLowerCase(); }});
    var lang = querem.find(function (l) {{ return disp.indexOf(l) !== -1; }}) || 'pt';
    var t = textos[lang];
    document.documentElement.lang = lang === 'pt' ? 'pt-BR' : lang;

    // 3) Escolher a mensagem. NUNCA afirmar o que nao foi lido: sem `type`
    //    reconhecido, fica a neutra.
    var caso = 'neutro';
    if (p.error || p.error_code || p.error_description) {{
      caso = /expired/i.test(p.error_code || p.error_description || '') ? 'expirou' : 'erro';
    }} else if (p.type === 'signup' || p.type === 'email') {{
      caso = 'signup';
    }} else if (p.type === 'email_change') {{
      caso = 'email';
    }}

    document.getElementById('t').textContent = t[caso][0];
    document.getElementById('m').textContent = t[caso][1];
    var b = document.getElementById('b');
    b.textContent = t.botao;
    b.href = '/' + lang + '/';
  }})();
</script>
</body>
</html>
"""


# Imagem das tres paletas da app (tela inicial em Classico, Areia e Lavanda), uma por idioma.
# Gerada fora daqui; mudar o tamanho da imagem obriga a mudar estes dois numeros.
PALETTES_IMG_W, PALETTES_IMG_H = 1500, 993

def home_body(lang, s, app):
    video = welcome_video_id(lang)
    video_html = ''
    if video:
        # Mesmo leitor da app (ver assets/player.js): o nosso cabeçalho no lugar do título
        # do YouTube. Na app, o vídeo de apresentação tem o nome do app como título.
        video_html = f"""
<section class="video">
  <h2>{esc(s['video_title'])}</h2>
  {player_html(video, app['app']['name'], app['day']['watchVideoButton'])}
</section>"""
    # Mesmo arranjo da tela inicial da app: o primeiro (Meu Dia) em destaque a toda a
    # largura, os outros oito em duas colunas, na mesma ordem.
    cards = ''.join(
        f'<li class="module{" module-wide" if i == 0 else ""}"><a href="/{lang}/modules/{MODULE_SLUGS[key]}/">'
        f'<span class="chip"><ion-icon name="{icon}" aria-hidden="true"></ion-icon></span>'
        f'<span class="module-text"><strong>{name_html(app["modules"][key])}</strong><span>{esc(s["modules"][key])}</span>'
        f'<span class="module-more">{esc(s["module_labels"]["more"])} →</span></span></a></li>'
        for i, (key, icon) in enumerate(MODULES)
    )
    features = ''.join(
        f'<li><strong>{esc(f["title"])}</strong><span>{esc(f["text"])}</span></li>' for f in s['features']
    )
    return f"""
<section class="hero">
  <img class="hero-mascot" src="/assets/mascot.png" alt="DAY" width="180" height="180" />
  <div class="hero-text">
    <h1>{esc(s['hero_title'])}</h1>
    <p>{esc(s['hero_sub'])}</p>
    {store_buttons(s)}
  </div>
</section>
<div class="home-grid{' has-video' if video else ''}">
<section class="modules" id="modules">
  <h2>{esc(s['modules_title'])}</h2>
  <p class="lead">{esc(s['modules_sub'])}</p>
  <div class="module-board"><ul class="module-grid">{cards}</ul></div>
</section>
{video_html}
</div>
<section class="palettes">
  <h2>{esc(s['palettes_title'])}</h2>
  <p class="lead">{esc(s['palettes_text'])}</p>
  <img src="/assets/paletas-{lang}.webp" alt="{esc(s['palettes_alt'])}" width="{PALETTES_IMG_W}" height="{PALETTES_IMG_H}" loading="lazy" decoding="async" />
</section>
<section class="features">
  <ul>{features}</ul>
</section>"""


def submodules_html(lang, s, app, key):
    """Botões das telas do módulo; cada um abre uma janela com os dois parágrafos."""
    items = SUBMODULES.get(key)
    texts = s.get('submodules', {}).get(key)
    if not items or not texts:
        return ''
    labels = s['module_labels']
    name = SUBMODULE_NAMES[key]
    buttons, dialogs = [], []
    for sub, icon in items:
        t = texts[sub]
        title = name(app, sub)
        buttons.append(
            f'<li><button type="button" class="submodule-btn" data-dialog="sub-{sub}">'
            f'<span class="chip"><ion-icon name="{icon}" aria-hidden="true"></ion-icon></span>'
            f'<span>{esc(title)}</span></button></li>'
        )
        dialogs.append(f"""
<dialog id="sub-{sub}" class="submodule-dialog" aria-labelledby="sub-{sub}-title">
  <div class="submodule-dialog-head">
    <span class="chip"><ion-icon name="{icon}" aria-hidden="true"></ion-icon></span>
    <h2 id="sub-{sub}-title">{esc(title)}</h2>
    <button type="button" class="submodule-close" aria-label="{esc(labels['close'])}">
      <ion-icon name="close" aria-hidden="true"></ion-icon>
    </button>
  </div>
  <h3>{esc(labels['what'])}</h3>
  <p>{esc(t['p1'])}</p>
  <h3>{esc(labels['start'])}</h3>
  <p>{esc(t['p2'])}</p>
</dialog>""")
    return f"""
      <section class="submodules">
        <h2>{esc(labels['submodules'])}</h2>
        <p class="submodules-hint">{esc(labels['submodules_hint'])}</p>
        <ul class="submodule-grid">{''.join(buttons)}</ul>
      </section>
      {''.join(dialogs)}
      <script>
        // Abre a janela da tela escolhida; fecha no "X", no Esc ou tocando fora dela.
        document.querySelectorAll('.submodule-btn').forEach(function (btn) {{
          btn.addEventListener('click', function () {{
            document.getElementById(btn.dataset.dialog).showModal();
          }});
        }});
        document.querySelectorAll('.submodule-dialog').forEach(function (dlg) {{
          dlg.querySelector('.submodule-close').addEventListener('click', function () {{ dlg.close(); }});
          dlg.addEventListener('click', function (e) {{ if (e.target === dlg) dlg.close(); }});
        }});
      </script>"""


def gallery_html(lang, s, app, key):
    """Telas e relatórios do módulo (ver _src/galeria.py). Tocar numa miniatura abre a
    imagem grande numa janela, com setas para a anterior e a seguinte; num relatório a
    janela tem também o botão para abrir o PDF completo."""
    path = SITE / '_src' / 'galeria.json'
    if not path.exists():
        return ''
    # Cada idioma usa as suas imagens se as tiver (hoje pt, en, es, fr e de); os outros usam as portuguesas.
    todas = load_json(path)
    img_lang = lang if lang in todas else 'pt'
    data = todas[img_lang].get(key)
    if not data or not (data['telas'] or data['relatorios']):
        return ''
    labels = s['module_labels']
    module = app['modules'][key]
    base = f'/assets/galeria/{"" if img_lang == "pt" else img_lang + "/"}{MODULE_SLUGS[key]}/'
    items, blocks = [], []
    for kind, title, word in (('telas', labels['gallery_screens'], labels['gallery_screen']),
                              ('relatorios', labels['gallery_reports'], labels['gallery_report'])):
        if not data[kind]:
            continue
        thumbs = []
        for n, it in enumerate(data[kind], 1):
            idx = len(items)
            alt = f'{word} {n} — {module}'
            pdf = base + it['pdf'] if 'pdf' in it else ''
            items.append({'src': base + it['img'], 'alt': alt, 'pdf': pdf})
            extra = f'<span class="gallery-pages">{it["pages"]} {esc(labels["gallery_pages"])}</span>' if pdf else ''
            thumbs.append(
                f'<li><button type="button" class="gallery-thumb{" is-report" if pdf else ""}" data-i="{idx}">'
                f'<img src="{base + it["mini"]}" alt="{esc(alt)}" loading="lazy" decoding="async" />{extra}</button></li>'
            )
        blocks.append(f'<h3>{esc(title)}</h3><ul class="gallery-strip">{"".join(thumbs)}</ul>')
    return f"""
<section class="gallery" id="galeria">
  {''.join(blocks)}
  <p class="gallery-note">{esc(labels['gallery_note'])}</p>
  <dialog class="gallery-dialog" aria-label="{esc(module)}">
    <div class="gallery-bar">
      <button type="button" class="gallery-prev" aria-label="{esc(labels['gallery_prev'])}"><ion-icon name="chevron-back" aria-hidden="true"></ion-icon></button>
      <span class="gallery-count"></span>
      <button type="button" class="gallery-next" aria-label="{esc(labels['gallery_next'])}"><ion-icon name="chevron-forward" aria-hidden="true"></ion-icon></button>
      <button type="button" class="gallery-close" aria-label="{esc(labels['close'])}"><ion-icon name="close" aria-hidden="true"></ion-icon></button>
    </div>
    <div class="gallery-view"><img alt="" /></div>
    <a class="gallery-pdf" href="#" target="_blank" rel="noopener">{esc(labels['gallery_open_pdf'])}</a>
  </dialog>
  <script>
    (function () {{
      var items = {json.dumps(items, ensure_ascii=False)};
      var dlg = document.querySelector('.gallery-dialog'), img = dlg.querySelector('.gallery-view img');
      var view = dlg.querySelector('.gallery-view'), pdf = dlg.querySelector('.gallery-pdf');
      var count = dlg.querySelector('.gallery-count'), cur = 0;
      function show(i) {{
        cur = (i + items.length) % items.length;
        var it = items[cur];
        img.src = it.src; img.alt = it.alt; view.scrollTop = 0;
        count.textContent = it.alt + '  (' + (cur + 1) + '/' + items.length + ')';
        pdf.hidden = !it.pdf; if (it.pdf) pdf.href = it.pdf;
      }}
      document.querySelectorAll('.gallery-thumb').forEach(function (b) {{
        b.addEventListener('click', function () {{ show(+b.dataset.i); dlg.showModal(); }});
      }});
      dlg.querySelector('.gallery-prev').addEventListener('click', function () {{ show(cur - 1); }});
      dlg.querySelector('.gallery-next').addEventListener('click', function () {{ show(cur + 1); }});
      dlg.querySelector('.gallery-close').addEventListener('click', function () {{ dlg.close(); }});
      dlg.addEventListener('click', function (e) {{ if (e.target === dlg) dlg.close(); }});
      document.addEventListener('keydown', function (e) {{
        if (!dlg.open) return;
        if (e.key === 'ArrowLeft') show(cur - 1);
        if (e.key === 'ArrowRight') show(cur + 1);
      }});
    }})();
  </script>
</section>"""


def module_body(lang, s, app, key):
    labels = s['module_labels']
    texts = s['module_pages'][key]
    icon = dict(MODULES)[key]
    keys = [k for k, _ in MODULES]
    i = keys.index(key)
    prev_key, next_key = keys[i - 1], keys[(i + 1) % len(keys)]
    video = video_id(key, lang)
    subs_html = submodules_html(lang, s, app, key)
    aside = f'<aside class="module-video"><h2>{esc(labels["video"])}</h2>{player_html(video, app["modules"][key], app["day"]["watchVideoButton"])}</aside>' if video else ''
    return f"""
<section class="module-page{' has-video' if video else ''}">
  <a class="back" href="/{lang}/#modules">← {esc(labels['back'])}</a>
  <div class="module-page-grid">
    <div class="module-page-text">
      <div class="module-page-title">
        <span class="chip"><ion-icon name="{icon}" aria-hidden="true"></ion-icon></span>
        <h1>{name_html(app['modules'][key])}</h1>
      </div>
      <h2>{esc(labels['what'])}</h2>
      <p>{esc(texts['p1'])}</p>
      <h2>{esc(labels['start'])}</h2>
      <p>{esc(texts['p2'])}</p>
      {subs_html}
    </div>
    {aside}
  </div>
  {gallery_html(lang, s, app, key)}
  <nav class="module-pager">
    <a href="/{lang}/modules/{MODULE_SLUGS[prev_key]}/">← {esc(labels['prev'])}<strong>{name_html(app['modules'][prev_key])}</strong></a>
    <a class="next" href="/{lang}/modules/{MODULE_SLUGS[next_key]}/">{esc(labels['next'])} →<strong>{name_html(app['modules'][next_key])}</strong></a>
  </nav>
</section>"""


def faq_body(lang, s, app):
    items = ''.join(
        f'<details><summary>{esc(app["faq"][f"q{i}"])}</summary>{paragraphs(app["faq"][f"a{i}"])}</details>'
        for i in range(1, FAQ_COUNT + 1)
    )
    return f"""
<section class="doc"><article class="doc-card">
  <h1>{esc(s['faq_title'])}</h1>
  <p class="lead">{esc(s['faq_intro'])} <a href="/{lang}/support/">{esc(s['nav']['support'])} →</a></p>
  <div class="faq">{items}</div>
</article></section>"""


def support_body(lang, s, app):
    channels = ''.join(
        f'<li><span>{esc(c["label"])}</span><a href="mailto:{c["email"]}">{c["email"]}</a></li>' for c in s['support_channels']
    )
    return f"""
<section class="doc"><article class="doc-card">
  <h1>{esc(s['support_title'])}</h1>
  <p class="lead">{esc(s['support_intro'])} <a href="/{lang}/faq/">{esc(s['nav']['faq'])} →</a></p>
  <h2>{esc(s['support_channels_title'])}</h2>
  <ul class="channels">{channels}</ul>
  <h2>{esc(s['support_in_app_title'])}</h2>
  <p>{esc(s['support_in_app_text'])}</p>
  <h2>{esc(s['support_password_title'])}</h2>
  <p>{esc(s['support_password_text'])}</p>
  <h2>{esc(s['support_delete_title'])}</h2>
  <p>{esc(s['support_delete_text'])} <a href="/{lang}/delete-account/">{esc(s['footer_delete'])} →</a></p>
</article></section>"""


def delete_body(lang, s, app):
    email = 'privacidade@vidadiariaapp.com'
    steps = ''.join(f'<li>{esc(step)}</li>' for step in s['delete_app_steps'])
    noapp = esc(s['delete_noapp_text']).replace('{email}', f'<a href="mailto:{email}">{email}</a>')
    _, privacy = legal_links(lang)
    what = esc(s['delete_what_text']).replace(
        esc(s['footer_privacy']), f'<a href="{privacy}">{esc(s["footer_privacy"])}</a>'
    )
    return f"""
<section class="doc"><article class="doc-card">
  <h1>{esc(s['delete_title'])}</h1>
  <p class="lead">{esc(s['delete_intro'])}</p>
  <h2>{esc(s['delete_app_title'])}</h2>
  <ol class="steps">{steps}</ol>
  <p class="note">{esc(s['delete_app_note'])}</p>
  <h2>{esc(s['delete_noapp_title'])}</h2>
  <p>{noapp}</p>
  <h2>{esc(s['delete_what_title'])}</h2>
  <p>{what}</p>
</article></section>"""


LEGAL_PAGES = [('termos', 'terms'), ('privacidade', 'privacy')]


def legal_path(lang, pt_name, slug):
    # Em português, os endereços de sempre (a app aponta para eles).
    return f'/{pt_name}/' if lang == 'pt' else f'/{lang}/{slug}/'


def build_legal(langs):
    """Termos e Privacidade: o texto de cada idioma vive em _src/legal/<idioma>/ e entra
    num cartão branco, com o mesmo topo e rodapé do resto do site."""
    for pt_name, slug in LEGAL_PAGES:
        available = [l for l in langs if (SITE / '_src' / 'legal' / l / f'{pt_name}.html').exists()]
        alt = {l: legal_path(l, pt_name, slug) for l in available}
        for lang in available:
            s = load_json(SITE / '_src' / 'i18n' / f'{lang}.json')
            frag = (SITE / '_src' / 'legal' / lang / f'{pt_name}.html').read_text(encoding='utf-8')
            title = s['footer_terms'] if pt_name == 'termos' else s['footer_privacy']
            body = f'<section class="doc"><article class="doc-card legal">\n{frag}</article></section>'
            out = SITE / legal_path(lang, pt_name, slug).strip('/') / 'index.html'
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(page(lang, s, available, 'legal', title, body, '', alt_paths=alt), encoding='utf-8')
        print(f'{pt_name}: {available}')


def root_redirect(langs):
    # Esta é a página que o WhatsApp e as redes leem quando alguém partilha
    # vidadiariaapp.com (o convite da app aponta para aqui), por isso leva as
    # mesmas etiquetas de pré-visualização das outras páginas, em português.
    pt = load_json(SITE / '_src' / 'i18n' / 'pt.json')
    links = ''.join(f'<li><a href="/{l}/">{l.upper()}</a></li>' for l in langs)
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Vida Diária</title>
<link rel="icon" href="/assets/icon.png" />
<meta name="description" content="{esc(pt['meta_description'])}" />
<meta property="og:type" content="website" />
<meta property="og:site_name" content="Vida Diária" />
<meta property="og:title" content="Vida Diária" />
<meta property="og:description" content="{esc(pt['meta_description'])}" />
<meta property="og:url" content="{DOMAIN}/" />
<meta property="og:image" content="{DOMAIN}/assets/og-image.png" />
<meta property="og:image:width" content="1200" />
<meta property="og:image:height" content="630" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:title" content="Vida Diária" />
<meta name="twitter:description" content="{esc(pt['meta_description'])}" />
<meta name="twitter:image" content="{DOMAIN}/assets/og-image.png" />
<!-- Verificação do site no Pinterest (conta vidadiariaapp, 13/12/2026). Não apagar:
     sem ela o Pinterest deixa de dar o site como nosso. -->
<meta name="p:domain_verify" content="8d2e76f881f98d8e93f92ac55b60a4b4"/>
<script>
  // Abre o site no idioma do navegador de quem visita; português se não houver versão.
  (function () {{
    var available = {json.dumps(langs)};
    var wanted = (navigator.languages || [navigator.language || 'pt']).map(function (l) {{ return l.slice(0, 2).toLowerCase(); }});
    var pick = wanted.find(function (l) {{ return available.indexOf(l) !== -1; }}) || 'pt';
    location.replace('/' + pick + '/');
  }})();
</script>
</head>
<body>
<noscript><ul>{links}</ul></noscript>
</body>
</html>
"""


def build_sitemap():
    """O sitemap.xml e o robots.txt, a partir das páginas que FORAM escritas.

    Percorre o site em vez de repetir a lista de páginas: assim uma página nova entra
    sozinha, e nenhuma pode ficar de fora por esquecimento.

    Ficam de fora a raiz, o /baixar/ e o /conta/: os dois primeiros são
    redirecionamentos e o terceiro é a página de retorno dos links de e-mail. Nenhum tem
    conteúdo próprio — pô-los aqui seria pedir ao Google que indexasse páginas que elas
    próprias mandam ignorar (`noindex`).

    Sem <lastmod>, de propósito: o gerador reescreve os 90 ficheiros a cada build, por
    isso a data do ficheiro diria que tudo mudou sempre que se corrige uma vírgula numa
    página. Uma data que mente é pior do que nenhuma — o Google desconfia dela e passa a
    ignorá-la em todo o sitemap.
    """
    urls = []
    for ficheiro in SITE.rglob('index.html'):
        partes = ficheiro.relative_to(SITE).parts
        if '_src' in partes or '.git' in partes:
            continue
        rel = ficheiro.parent.relative_to(SITE).as_posix()
        if rel in ('.', 'baixar', 'conta'):
            continue
        urls.append(f'{DOMAIN}/{rel}/')
    urls.sort()

    corpo = ''.join(f'  <url><loc>{u}</loc></url>\n' for u in urls)
    (SITE / 'sitemap.xml').write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'{corpo}'
        '</urlset>\n',
        encoding='utf-8',
    )
    (SITE / 'robots.txt').write_text(
        'User-agent: *\n'
        'Allow: /\n'
        '\n'
        f'Sitemap: {DOMAIN}/sitemap.xml\n',
        encoding='utf-8',
    )
    print(f'sitemap.xml: {len(urls)} páginas · robots.txt escrito')


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    langs = site_languages()
    pages = [('home', '', home_body), ('faq', 'faq/', faq_body), ('support', 'support/', support_body),
             ('delete', 'delete-account/', delete_body)]
    for lang in langs:
        s = load_json(SITE / '_src' / 'i18n' / f'{lang}.json')
        app = load_json(APP_DIR / 'locales' / f'{lang}.json')
        titles = {'home': 'Vida Diária', 'faq': s['faq_title'], 'support': s['support_title'], 'delete': s['delete_title']}
        for key, suffix, body_fn in pages:
            out = SITE / lang / suffix / 'index.html'
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(page(lang, s, langs, key, titles[key], body_fn(lang, s, app), suffix), encoding='utf-8')
        for key, _ in MODULES:
            suffix = f'modules/{MODULE_SLUGS[key]}/'
            out = SITE / lang / suffix / 'index.html'
            out.parent.mkdir(parents=True, exist_ok=True)
            body = module_body(lang, s, app, key)
            out.write_text(page(lang, s, langs, 'module', app['modules'][key], body, suffix), encoding='utf-8')
        print(f'{lang}: {len(pages)} páginas + {len(MODULES)} de módulos')
    build_legal(langs)
    (SITE / 'index.html').write_text(root_redirect(langs), encoding='utf-8')
    print('raiz: redireciona para', langs)
    baixar = SITE / 'baixar'
    baixar.mkdir(exist_ok=True)
    (baixar / 'index.html').write_text(download_page(langs), encoding='utf-8')
    print('/baixar/:', 'manda para as lojas' if STORES_LIVE else 'ainda sem lojas, empurra para a raiz')
    conta = SITE / 'conta'
    conta.mkdir(exist_ok=True)
    (conta / 'index.html').write_text(account_page(), encoding='utf-8')
    print('/conta/: retorno dos links de e-mail (Site URL do Supabase)')
    build_sitemap()


if __name__ == '__main__':
    main()
