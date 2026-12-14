# Galeria de cada página de módulo: telas da app e relatórios em PDF.
#
# Lê o material de "Desktop\Vida Diário - Arquivos - Oficial\Site - Telas e Relatorios"
# (fora do git, de propósito: é a fonte, em tamanho grande) e grava no site:
#   assets/galeria/<slug>/tela-N.webp      a tela inteira, a 720 px de largura
#   assets/galeria/<slug>/tela-N-m.webp    a miniatura (o topo da tela)
#   assets/galeria/<slug>/rel-N.webp       a 1.ª página do relatório
#   assets/galeria/<slug>/rel-N-m.webp     a miniatura dela
#   assets/galeria/<slug>/rel-N.pdf        o relatório completo
# e escreve _src/galeria.json, que o build.py lê para desenhar a galeria.
#
# As telas e os relatórios estão em PORTUGUÊS e servem os seis idiomas do site (decisão
# de 14/12/2026); cada página diz isso numa nota. Os dados são todos fictícios (conta de
# capturas). Uso: python _src/galeria.py   (depois: python _src/build.py)
import json, re, shutil
from pathlib import Path
from PIL import Image
import pymupdf

SITE = Path(__file__).resolve().parent.parent
FONTE = Path.home() / 'Desktop' / 'Vida Diário - Arquivos - Oficial' / 'Site - Telas e Relatorios'
TELAS, RELS = FONTE / 'Telas - Portugues', FONTE / 'Relatorios - Portugues'

# Que ficheiros vão para que módulo (pelo número no início do nome).
TELAS_POR_MODULO = {
    'meuDia': [2],
    'saude': [3, 4, 5, 6, 7, 8, 9, 10],
    'financas': [11, 12, 13, 14],
    'listaCompras': [15, 16, 17, 18],
    'contas': [19, 20],
    'agenda': [21, 22, 23, 24, 25],
    'entretenimento': [26],
    'notasEscolares': [27, 28, 29, 30],
    'veiculoPessoal': [31, 32, 33],
}
RELS_POR_MODULO = {
    'meuDia': [],
    'saude': list(range(1, 17)),
    'financas': [17, 18, 19],
    'listaCompras': [21, 22, 23],
    'contas': [20],
    'agenda': [],
    'entretenimento': [24],
    'notasEscolares': [25, 26, 27, 28],
    'veiculoPessoal': [29],
}
SLUGS = {'meuDia': 'my-day', 'saude': 'health', 'financas': 'expenses', 'listaCompras': 'groceries',
         'contas': 'bills', 'agenda': 'schedule', 'entretenimento': 'entertainment',
         'notasEscolares': 'school', 'veiculoPessoal': 'vehicle'}

LARG, MINI_W, MINI_H = 720, 240, 426  # miniatura com a proporção 9:16 de um ecrã


def por_numero(pasta, ext):
    out = {}
    for f in pasta.glob(f'*.{ext}'):
        m = re.match(r'(\d+)-', f.name)
        if m:
            out[int(m.group(1))] = f
    return out


def miniatura(img, larg, alt):
    """Reduz à largura e corta pelo topo, que é onde está o que identifica a tela."""
    img = img.resize((larg, round(img.height * larg / img.width)), Image.LANCZOS)
    return img.crop((0, 0, larg, min(alt, img.height)))


def main():
    telas, rels = por_numero(TELAS, 'png'), por_numero(RELS, 'pdf')
    destino = SITE / 'assets' / 'galeria'
    if destino.exists():
        shutil.rmtree(destino)
    manifesto = {}
    for chave, slug in SLUGS.items():
        pasta = destino / slug
        pasta.mkdir(parents=True)
        itens = {'telas': [], 'relatorios': []}
        for i, n in enumerate(TELAS_POR_MODULO[chave], 1):
            img = Image.open(telas[n]).convert('RGB')
            grande = img.resize((LARG, round(img.height * LARG / img.width)), Image.LANCZOS)
            grande.save(pasta / f'tela-{i}.webp', 'WEBP', quality=80, method=6)
            miniatura(img, MINI_W, MINI_H).save(pasta / f'tela-{i}-m.webp', 'WEBP', quality=78, method=6)
            itens['telas'].append({'img': f'tela-{i}.webp', 'mini': f'tela-{i}-m.webp',
                                   'w': grande.width, 'h': grande.height})
        for i, n in enumerate(RELS_POR_MODULO[chave], 1):
            doc = pymupdf.open(rels[n])
            pix = doc[0].get_pixmap(dpi=110)
            img = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
            grande = img.resize((900, round(img.height * 900 / img.width)), Image.LANCZOS)
            grande.save(pasta / f'rel-{i}.webp', 'WEBP', quality=82, method=6)
            mini = img.resize((MINI_W, round(img.height * MINI_W / img.width)), Image.LANCZOS)
            mini.crop((0, 0, MINI_W, min(round(MINI_W * 1.294), mini.height))).save(
                pasta / f'rel-{i}-m.webp', 'WEBP', quality=78, method=6)
            shutil.copyfile(rels[n], pasta / f'rel-{i}.pdf')
            itens['relatorios'].append({'img': f'rel-{i}.webp', 'mini': f'rel-{i}-m.webp',
                                        'pdf': f'rel-{i}.pdf', 'pages': doc.page_count,
                                        'w': grande.width, 'h': grande.height})
        manifesto[chave] = itens
        print(slug, len(itens['telas']), 'telas,', len(itens['relatorios']), 'relatórios')
    (SITE / '_src' / 'galeria.json').write_text(json.dumps(manifesto, ensure_ascii=False, indent=1), encoding='utf-8')
    total = sum(f.stat().st_size for f in destino.rglob('*'))
    print(f'total {total / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
