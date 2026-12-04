"""Sprint 9: execução e conferência do piloto, sem novos modelos."""
from __future__ import annotations

import argparse
from contextlib import redirect_stdout, redirect_stderr
from datetime import date
from functools import partial
import hashlib
from http.server import ThreadingHTTPServer
import json
import os
import re
from pathlib import Path
import subprocess
import sys
from threading import Thread
from urllib.request import urlopen

import numpy as np
import pandas as pd

from camada_preventiva import visualizacao

ROOT = Path(__file__).resolve().parent


def conferir(root: Path = ROOT) -> dict:
    """Confere conservação dos registros e coerência entre as entregas."""
    proc, saidas = root / 'dados/processado', root / 'saidas'
    base = pd.read_parquet(proc / '156_limpo.parquet')
    historico = pd.read_parquet(proc / 'denuncias_pontos.parquet')
    pontos = pd.read_parquet(proc / 'pontos_agrupados.parquet')
    lista = pd.read_csv(saidas / 'lista_priorizada.csv')
    mensal = pd.read_csv(saidas / 'trajetoria_mensal_por_ponto.csv')
    areas = pd.read_csv(saidas / 'confianca_por_area.csv')
    verificacoes = []

    def exigir(condicao, descricao):
        if not bool(condicao):
            raise ValueError(descricao)
        verificacoes.append(descricao)

    validos = base[base.COORD_VALIDA.eq(True)]
    exigir(base.ID_LINHA.is_unique and historico.ID_LINHA.is_unique,
           'IDs de denúncia únicos na base e no histórico')
    exigir(set(validos.ID_LINHA) == set(historico.ID_LINHA),
           'Todas as denúncias georreferenciadas preservadas')
    exigir(pontos.ID_PONTO.is_unique and lista.ID_PONTO.is_unique and
           set(pontos.ID_PONTO) == set(lista.ID_PONTO), 'Pontos preservados no ranking')
    contagens = historico.groupby('ID_PONTO').size().to_dict()
    exigir(contagens == pontos.set_index('ID_PONTO').N_DENUNCIAS.to_dict() ==
           lista.set_index('ID_PONTO').N_DENUNCIAS.to_dict(), 'Contagens por ponto conservadas')
    exigir(contagens == mensal.groupby('ID_PONTO').N_DENUNCIAS_MES.sum().to_dict(),
           'Série mensal conserva a contagem de cada ponto')
    exigir(historico.DISTANCIA_M.between(0, 80 + 1e-6).all(),
           'Todas as denúncias dentro do raio de 80 metros')
    exigir(base.SITUACAO_TIPO.isin(['ABERTA', 'FINAL']).all(), 'Situações classificadas')
    exigir(np.isclose(areas.OBSERVADO.sum(), areas.ESPERADO.sum()),
           'Esperados e observados somam o mesmo total')
    exigir(lista.SCORE_PRIORIDADE.between(0, 100).all() and
           np.allclose(lista.SCORE_PRIORIDADE, lista[
               ['PONTOS_CONFIANCA', 'PONTOS_TRAJETORIA', 'PONTOS_EXPOSICAO']].sum(axis=1)),
           'Scores finitos de 0 a 100 e componentes consistentes')
    exigir(lista.SCORE_PRIORIDADE.is_monotonic_decreasing and
           lista.POSICAO.tolist() == list(range(1, len(lista) + 1)), 'Ranking ordenado')
    exigir(lista.JUSTIFICATIVA.fillna('').str.strip().ne('').all(), 'Justificativas preenchidas')
    resposta = visualizacao.carregar_pontos(root)
    exigir([p['ID_PONTO'] for p in resposta['pontos']] == lista.ID_PONTO.tolist(),
           'Interface preserva a ordem do ranking')
    denuncias = visualizacao.carregar_denuncias(root)['denuncias']
    exigir({d['ID_LINHA'] for d in denuncias} == set(historico.ID_LINHA),
           'Mapa publica todas as denúncias do histórico')
    json.dumps(resposta, allow_nan=False)
    return {'verificacoes': verificacoes, 'registros_piloto': len(base),
            'georreferenciados': len(historico), 'pontos': len(pontos),
            'areas': len(areas), 'observado_areas': int(areas.OBSERVADO.sum()),
            'sem_coordenada_valida': len(base) - len(historico),
            'fora_rpa_geometrica': len(historico) - int(areas.OBSERVADO.sum()),
            'faixas': lista.FAIXA_PRIORIDADE.value_counts().to_dict(),
            'inicio': str(base.DATA_DEMANDA.min()), 'fim': str(base.DATA_DEMANDA.max())}


def conferir_http() -> dict:
    """Testa o servidor real em porta local livre e fecha ao terminar."""
    servidor = ThreadingHTTPServer(('127.0.0.1', 0), partial(
        visualizacao.Handler, directory=str(visualizacao.FRONTEND)))
    thread = Thread(target=servidor.serve_forever, daemon=True)
    thread.start()
    resultados = {}
    try:
        for rota in ['/', '/api/pontos', '/api/denuncias', '/api/territorios', '/api/bairros']:
            with urlopen(f'http://127.0.0.1:{servidor.server_port}{rota}', timeout=30) as resposta:
                conteudo = resposta.read()
                if rota.startswith('/api/'):
                    json.loads(conteudo)
                resultados[rota] = resposta.status
    finally:
        servidor.shutdown()
        servidor.server_close()
        thread.join()
    return resultados


def executar_notebook():
    """Executa as células originais; a instalação %pip é feita pelo requirements."""
    import matplotlib
    matplotlib.use('Agg')
    notebook = json.loads((ROOT / 'notebooks/camada_preventiva.ipynb').read_text())
    contexto = {'__name__': '__main__'}
    for indice, celula in enumerate(notebook['cells']):
        if celula['cell_type'] != 'code':
            continue
        codigo = ''.join(celula['source'])
        codigo = '\n'.join(linha for linha in codigo.splitlines()
                           if not linha.startswith('%pip install'))
        print(f'Executando célula {indice + 1}', flush=True)
        exec(compile(codigo, f'notebook:celula-{indice + 1}', 'exec'), contexto)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--executar-pipeline', action='store_true')
    parser.add_argument('--data-referencia', type=date.fromisoformat, default=date.today())
    parser.add_argument('--arquivo-evidencia', default='validacao_sprint9.json',
                        help='Nome do JSON a salvar em saidas/.')
    args = parser.parse_args()
    os.chdir(ROOT.parent)
    saidas = ROOT / 'saidas'
    saidas.mkdir(exist_ok=True)
    if Path(args.arquivo_evidencia).name != args.arquivo_evidencia:
        raise ValueError('Informe apenas o nome do arquivo de evidência, sem diretório.')
    evidencia = saidas / args.arquivo_evidencia
    # Uma tentativa interrompida não pode deixar um sucesso anterior como resultado atual.
    evidencia.write_text(json.dumps({'status': 'EM_EXECUCAO',
                                    'data_referencia': str(args.data_referencia)}), encoding='utf-8')
    brutos = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
              for p in (ROOT / 'dados/bruto').iterdir() if p.is_file()}
    with (saidas / 'execucao_validacao.log').open('w', encoding='utf-8') as log:
        if args.executar_pipeline:
            with redirect_stdout(log), redirect_stderr(log):
                executar_notebook()
            for modulo in ['exposicao', 'confianca', 'trajetoria', 'priorizacao']:
                comando = [sys.executable, '-m', f'camada_preventiva.{modulo}']
                if modulo == 'trajetoria':
                    comando += ['--data-referencia', str(args.data_referencia)]
                subprocess.run(comando, stdout=log, stderr=log, check=True)
        resultado = conferir()
        resultado['http'] = conferir_http()
        testes = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
                                stdout=log, stderr=log)
        if testes.returncode:
            raise ValueError('Testes falharam. Consulte execucao_validacao.log.')
    for nome, sha in brutos.items():
        if hashlib.sha256((ROOT / 'dados/bruto' / nome).read_bytes()).hexdigest() != sha:
            raise ValueError(f'Arquivo bruto alterado durante a validação: {nome}')
    resultado.update(data_referencia=str(args.data_referencia),
                     pipeline_executado=args.executar_pipeline, brutos_sha256=brutos,
                     testes='APROVADOS', status='APROVADO',
                     python=sys.version.split()[0], validacao_com_especialista='NAO_REALIZADA')
    texto_log = (saidas / 'execucao_validacao.log').read_text(encoding='utf-8')
    resultado['quantidade_testes'] = int(re.search(r'Ran (\d+) tests', texto_log).group(1))
    evidencia.write_text(
        json.dumps(resultado, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(resultado, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
