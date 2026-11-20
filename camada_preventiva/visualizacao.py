"""Sprint 8: servidor local de leitura para o frontend Orb.

Execute da raiz: python -m camada_preventiva.visualizacao
"""
from __future__ import annotations

import argparse
import json
import logging
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

import pandas as pd

ROOT = Path(__file__).resolve().parent
FRONTEND = ROOT.parent / 'frontend' / 'orb-front'


def carregar_pontos(root: Path = ROOT) -> dict:
    """Lê as saídas existentes; não recalcula scores nem modifica o pipeline."""
    saidas = root / 'saidas'
    lista = pd.read_csv(saidas / 'lista_priorizada.csv')
    centros = pd.read_csv(saidas / 'pontos_agrupados.csv')
    for nome, tabela in [('lista priorizada', lista), ('pontos agrupados', centros)]:
        if tabela.ID_PONTO.isna().any() or tabela.ID_PONTO.duplicated().any():
            raise ValueError(f'IDs ausentes ou duplicados em {nome}.')
    if set(lista.ID_PONTO) != set(centros.ID_PONTO):
        raise ValueError('Ranking e centros de versões diferentes. Reexecute as sprints 3 a 7.')
    if not lista.set_index('ID_PONTO').N_DENUNCIAS.sort_index().equals(
        centros.set_index('ID_PONTO').N_DENUNCIAS.sort_index()
    ):
        raise ValueError('Contagens divergentes entre ranking e centros.')
    adicionais = [c for c in centros if c not in lista or c == 'ID_PONTO']
    pontos = lista.merge(centros[adicionais], on='ID_PONTO', validate='one_to_one', sort=False)
    base_path = root / 'dados/processado/156_limpo.parquet'
    if base_path.exists():
        base = pd.read_parquet(base_path, columns=['ID_LINHA', 'LOGRADOURO', 'NUMERO'])
        base = base.rename(columns={'ID_LINHA': 'ID_LINHA_REFERENCIA'})
        pontos = pontos.merge(base, on='ID_LINHA_REFERENCIA', how='left', validate='many_to_one')
    mensal_path = saidas / 'trajetoria_mensal_por_ponto.csv'
    series = {}
    if mensal_path.exists():
        mensal = pd.read_csv(mensal_path)
        for ponto, grupo in mensal.groupby('ID_PONTO'):
            series[int(ponto)] = json.loads(grupo.sort_values('MES').to_json(orient='records'))
    registros = json.loads(pontos.to_json(orient='records', date_format='iso'))
    for ponto in registros:
        ponto['SERIE_MENSAL'] = series.get(ponto['ID_PONTO'], [])
    return {
        'pontos': registros,
        'meta': {
            'categoria': 'Drenagem', 'rpa': 4,
            'inicio': centros.PRIMEIRA_DATA.dropna().min() if centros.PRIMEIRA_DATA.notna().any() else None,
            'fim': centros.ULTIMA_DATA.dropna().max() if centros.ULTIMA_DATA.notna().any() else None,
            'total': len(pontos), 'fonte': '156/EMLURB · Dados Abertos do Recife',
        },
    }


def carregar_denuncias(root: Path = ROOT) -> dict:
    """Registros georreferenciados, nas coordenadas de cada denúncia."""
    campos = ['ID_LINHA', 'ID_PONTO', 'LAT', 'LON', 'BAIRRO', 'LOGRADOURO',
              'NUMERO', 'DATA_DEMANDA', 'DATA_ULT_SITUACAO', 'SITUACAO',
              'SITUACAO_TIPO', 'SERVICO_DESCRICAO']
    base = pd.read_parquet(root / 'dados/processado/denuncias_pontos.parquet', columns=campos)
    if base.ID_LINHA.isna().any() or base.ID_LINHA.duplicated().any():
        raise ValueError('IDs ausentes ou duplicados no histórico de denúncias.')
    lat = pd.to_numeric(base.LAT, errors='coerce')
    lon = pd.to_numeric(base.LON, errors='coerce')
    base = base[lat.between(-90, 90) & lon.between(-180, 180)].copy()
    base['LAT'] = lat.loc[base.index]
    base['LON'] = lon.loc[base.index]
    return {'denuncias': json.loads(base.to_json(orient='records', date_format='iso'))}


def carregar_bairros(root: Path = ROOT) -> dict:
    """Limites de toda a cidade para navegar mesmo fora do recorte de dados."""
    import geopandas as gpd

    bairros = gpd.read_file(root / 'dados/bruto/bairros.geojson')
    bairros = bairros.rename(columns={'EBAIRRNOME': 'BAIRRO'})
    return json.loads(bairros[['BAIRRO', 'geometry']].to_crs(4326).to_json(drop_id=True))


def carregar_territorios(root: Path = ROOT) -> dict:
    """Polígonos oficiais, inclusive áreas sem pontos, com sinal por área."""
    import geopandas as gpd

    areas = gpd.read_parquet(root / 'dados/processado/confianca_areas.parquet')
    campos = ['ID_AREA', 'BAIRRO_AREA', 'CLASSIFICACAO', 'TIPO_SINAL',
              'OBSERVADO', 'ESPERADO', 'JUSTIFICATIVA', 'geometry']
    return json.loads(areas[campos].to_crs(4326).to_json(drop_id=True))


class Handler(SimpleHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        rotas = {'/api/pontos': carregar_pontos, '/api/territorios': carregar_territorios,
                 '/api/denuncias': carregar_denuncias, '/api/bairros': carregar_bairros}
        if path not in rotas:
            # Somente a pasta de assets é pública; dados brutos e .git ficam fora dela.
            return super().do_GET()
        try:
            resultado = rotas[path]()
            self.responder(HTTPStatus.OK, resultado)
        except FileNotFoundError:
            self.responder(HTTPStatus.SERVICE_UNAVAILABLE, {
                'erro': 'Dados ainda não preparados. Execute as etapas 3 a 7 descritas no README.'})
        except (ValueError, KeyError) as exc:
            logging.exception('Dados incompatíveis na visualização')
            self.responder(HTTPStatus.UNPROCESSABLE_ENTITY, {
                'erro': f'Dados incompatíveis: {exc}'})
        except Exception:
            logging.exception('Falha ao carregar a visualização')
            self.responder(HTTPStatus.INTERNAL_SERVER_ERROR, {
                'erro': 'Não foi possível ler os dados. Consulte o terminal do servidor.'})

    def responder(self, status, resultado):
        body = json.dumps(resultado, ensure_ascii=False, allow_nan=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def list_directory(self, path):
        self.send_error(HTTPStatus.NOT_FOUND)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8000)
    args = parser.parse_args()
    servidor = ThreadingHTTPServer(('127.0.0.1', args.port), partial(Handler, directory=str(FRONTEND)))
    print(f'Orb disponível em http://127.0.0.1:{args.port}', flush=True)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()


if __name__ == '__main__':
    main()
