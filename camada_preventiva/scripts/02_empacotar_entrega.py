"""Empacota código e documentação, sem dados, ambientes ou apresentação."""
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[2]


def main():
    arquivos = [ROOT / nome for nome in [
        'README.md', '.gitignore', 'requirements.txt', 'requirements-lock.txt',
        'requirements-verificacao.txt']]
    for pasta in ['camada_preventiva', 'frontend', 'tests', 'docs']:
        for caminho in (ROOT / pasta).rglob('*'):
            relativo = caminho.relative_to(ROOT)
            if not caminho.is_file() or '__pycache__' in relativo.parts:
                continue
            if pasta == 'camada_preventiva' and any(
                    parte in ('dados', 'saidas') for parte in relativo.parts):
                if caminho.name != '.gitkeep':
                    continue
            arquivos.append(caminho)
    destino = ROOT / 'output/entrega'
    destino.mkdir(parents=True, exist_ok=True)
    pacote = destino / 'Scopo_entrega_tecnica.zip'
    manifesto = {}
    with ZipFile(pacote, 'w', compression=ZIP_DEFLATED) as zipado:
        for caminho in sorted(arquivos):
            relativo = caminho.relative_to(ROOT).as_posix()
            manifesto[relativo] = sha256(caminho.read_bytes()).hexdigest()
            zipado.write(caminho, relativo)
        zipado.writestr('MANIFESTO_PACOTE.json', json.dumps(manifesto, indent=2))
    with ZipFile(pacote) as zipado:
        if zipado.testzip() is not None:
            raise ValueError('Falha na integridade do pacote.')
    (destino / 'Scopo_entrega_tecnica.sha256').write_text(
        f'{sha256(pacote.read_bytes()).hexdigest()}  {pacote.name}\n', encoding='utf-8')
    print(f'Pacote: {pacote} ({len(arquivos)} arquivos; {pacote.stat().st_size} bytes)')


if __name__ == '__main__':
    main()
