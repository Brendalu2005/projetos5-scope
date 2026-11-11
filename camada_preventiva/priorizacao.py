"""Sprint 7: lista explicável de priorização por regras fixas."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / 'saidas'
PESOS = {'CONFIANCA': 40, 'TRAJETORIA': 35, 'EXPOSICAO': 25}
FAIXA_ALTA_MIN = 70
FAIXA_MEDIA_MIN = 40


def _validar_ids(tabela: pd.DataFrame, nome: str) -> pd.DataFrame:
    if 'ID_PONTO' not in tabela:
        raise ValueError(f'Tabela {nome} sem ID_PONTO.')
    resultado = tabela.copy()
    ids = pd.to_numeric(resultado.ID_PONTO, errors='coerce')
    if ids.isna().any() or not np.isfinite(ids.to_numpy(dtype=float)).all():
        raise ValueError(f'ID_PONTO ausente ou inválido na tabela {nome}.')
    if not ids.mod(1).eq(0).all():
        raise ValueError(f'ID_PONTO deve conter apenas inteiros na tabela {nome}.')
    resultado['ID_PONTO'] = ids.astype('int64')
    if resultado.ID_PONTO.duplicated().any():
        raise ValueError(f'ID_PONTO duplicado na tabela {nome}.')
    return resultado


def _exigir_colunas(tabela: pd.DataFrame, colunas: set[str], nome: str) -> None:
    ausentes = colunas - set(tabela.columns)
    if ausentes:
        raise ValueError(f'Tabela {nome} sem campos obrigatórios: {sorted(ausentes)}')


def _texto_confiança(linha: pd.Series) -> str:
    classe = linha.CLASSIFICACAO
    tipo = linha.TIPO_SINAL
    bairro = linha.BAIRRO_AREA if pd.notna(linha.BAIRRO_AREA) else 'não atribuído'
    observado = linha.OBSERVADO_AREA
    esperado = linha.ESPERADO_AREA
    if tipo == 'TERRITORIO_PENDENTE':
        return 'Confiança: centro fora dos bairros oficiais do piloto; território pendente de revisão.'
    if classe == 'CONFIRMADO':
        return (f'Confiança: bairro {bairro}, observado {observado:.0f} e esperado '
                f'{esperado:.1f} (valores da área, não do ponto), classificado CONFIRMADO.')
    if tipo == 'DEFICIT_POSSIVEL_SILENCIO' and pd.notna(observado) and pd.notna(esperado):
        return (f'Confiança: possível silêncio a verificar no bairro {bairro}; observado '
                f'{observado:.0f} abaixo de {esperado:.1f} esperado (valores da área, '
                'não do ponto; não é ausência comprovada).')
    return f'Confiança: bairro {bairro} classificado A_VERIFICAR por dados ou cobertura insuficientes.'


def _texto_trajetoria(linha: pd.Series) -> str:
    tendencia = linha.TENDENCIA
    anterior = linha.N_ANTERIOR_3_MESES
    recente = linha.N_RECENTE_3_MESES
    periodos = f'{linha.PERIODO_ANTERIOR} e {linha.PERIODO_RECENTE}'
    if tendencia == 'CRESCENTE':
        return f'Trajetória: crescente, de {int(anterior)} para {int(recente)} denúncias ({periodos}).'
    if tendencia == 'DECRESCENTE':
        return f'Trajetória: decrescente, de {int(anterior)} para {int(recente)} denúncias ({periodos}).'
    if tendencia == 'ESTAVEL' and (anterior > 0 or recente > 0):
        return f'Trajetória: estável, {int(anterior)} denúncias em cada bloco ({periodos}).'
    if tendencia == 'ESTAVEL':
        return f'Trajetória: zero denúncias nos dois blocos ({periodos}); isso não demonstra estabilidade física.'
    return 'Trajetória: histórico insuficiente para comparar dois blocos completos de três meses.'


def _componentes_exposicao(linha: pd.Series) -> tuple[int, str]:
    distancia = linha.DISTANCIA_DRENAGEM_M
    tipo = linha.TIPO_DRENAGEM_PROXIMA
    perto = linha.DRENAGEM_ATE_100M
    if perto == 'Sim' and pd.notna(distancia):
        tipo_texto = tipo if pd.notna(tipo) and str(tipo).strip() else 'tipo não informado'
        return 1, (f'Exposição: elemento cadastrado de drenagem mais próximo a {distancia:.1f} m '
                   f'({tipo_texto}); proximidade é contexto, não comprova risco.')
    if perto == 'Não' and pd.notna(distancia):
        return 0, f'Exposição: elemento cadastrado mais próximo a {distancia:.1f} m (mais de 100 m).'
    return 0, 'Exposição: distância de drenagem indisponível; não pontuada.'


def _pendencias(linha: pd.Series) -> str:
    itens = []
    if linha.TIPO_SINAL == 'TERRITORIO_PENDENTE':
        itens.append('centro fora dos bairros oficiais do piloto')
    elif linha.CLASSIFICACAO == 'A_VERIFICAR':
        itens.append('sinal de confiança requer verificação')
    if linha.TENDENCIA == 'HISTORICO_INSUFICIENTE':
        itens.append('histórico temporal insuficiente')
    if linha.DRENAGEM_ATE_100M not in ('Sim', 'Não'):
        itens.append('distância de drenagem indisponível')
    if linha.STATUS_COLETA != 'UNICA':
        itens.append('cobertura de coleta não única ou não mapeada')
    if linha.STATUS_ROTEIRO != 'SEM_CORRESPONDENCIA':
        itens.append('roteiro textual é candidato e não confirma cobertura')
    return '; '.join(itens) if itens else 'Nenhuma pendência conhecida nas três fichas.'


def _recomendacao(linha: pd.Series) -> str:
    if linha.TIPO_SINAL == 'TERRITORIO_PENDENTE':
        return 'REVISAR_TERRITORIO'
    if linha.CLASSIFICACAO == 'A_VERIFICAR' and linha.TIPO_SINAL != 'DEFICIT_POSSIVEL_SILENCIO':
        return 'REVISAR_DADOS_ANTES_DA_DECISAO'
    if linha.TIPO_SINAL == 'DEFICIT_POSSIVEL_SILENCIO':
        return 'INVESTIGAR_POSSIVEL_SILENCIO'
    if linha.FAIXA_PRIORIDADE == 'ALTA':
        return 'AVALIAR_PARA_PRIORIZACAO'
    if linha.FAIXA_PRIORIDADE == 'MEDIA':
        return 'ACOMPANHAR'
    return 'MANTER_EM_MONITORAMENTO'


def montar_lista_priorizada(exposicao: pd.DataFrame, confianca: pd.DataFrame,
                            trajetoria: pd.DataFrame) -> pd.DataFrame:
    """Integra as três fichas e ordena todos os pontos por score fixo 0-100."""
    exposicao = _validar_ids(exposicao, 'exposição')
    confianca = _validar_ids(confianca, 'confiança')
    trajetoria = _validar_ids(trajetoria, 'trajetória')
    _exigir_colunas(exposicao, {
        'N_DENUNCIAS', 'DISTANCIA_DRENAGEM_M', 'TIPO_DRENAGEM_PROXIMA',
        'DRENAGEM_ATE_100M', 'STATUS_COLETA', 'STATUS_ROTEIRO',
    }, 'exposição')
    _exigir_colunas(confianca, {
        'CLASSIFICACAO', 'TIPO_SINAL', 'BAIRRO_AREA', 'OBSERVADO_AREA', 'ESPERADO_AREA',
    }, 'confiança')
    _exigir_colunas(trajetoria, {
        'N_ANTERIOR_3_MESES', 'N_RECENTE_3_MESES', 'PERIODO_ANTERIOR',
        'PERIODO_RECENTE', 'TENDENCIA', 'JANELA_CHUVOSA_PROXIMA',
        'DATA_REFERENCIA_JANELA',
    }, 'trajetória')

    conjuntos = [set(t.ID_PONTO) for t in (exposicao, confianca, trajetoria)]
    if not conjuntos[0] == conjuntos[1] == conjuntos[2]:
        raise ValueError('As três fichas não contêm o mesmo conjunto de ID_PONTO.')
    if 'N_DENUNCIAS' in confianca:
        contagens_exposicao = pd.to_numeric(
            exposicao.set_index('ID_PONTO').N_DENUNCIAS, errors='coerce'
        ).reindex(sorted(conjuntos[0]))
        contagens_confianca = pd.to_numeric(
            confianca.set_index('ID_PONTO').N_DENUNCIAS, errors='coerce'
        ).reindex(sorted(conjuntos[0]))
        if (contagens_exposicao.isna().any() or contagens_confianca.isna().any() or
                not contagens_exposicao.equals(contagens_confianca)):
            raise ValueError('N_DENUNCIAS diverge entre as fichas de exposição e confiança.')
        confianca = confianca.drop(columns='N_DENUNCIAS')
    if not confianca.CLASSIFICACAO.isin(['CONFIRMADO', 'A_VERIFICAR']).all():
        raise ValueError('CLASSIFICACAO contém valor não reconhecido.')
    if not trajetoria.TENDENCIA.isin([
        'CRESCENTE', 'ESTAVEL', 'DECRESCENTE', 'HISTORICO_INSUFICIENTE',
    ]).all():
        raise ValueError('TENDENCIA contém valor não reconhecido.')
    if not exposicao.DRENAGEM_ATE_100M.fillna('Sem dado').isin(['Sim', 'Não', 'Sem dado']).all():
        raise ValueError('DRENAGEM_ATE_100M contém valor não reconhecido.')

    lista = exposicao.merge(confianca, on='ID_PONTO', how='inner', validate='one_to_one',
                            suffixes=('_EXPOSICAO', '_CONFIANCA'))
    lista = lista.merge(trajetoria, on='ID_PONTO', how='inner', validate='one_to_one')
    lista['SCORE_CONFIANCA'] = 0
    lista.loc[lista.CLASSIFICACAO.eq('CONFIRMADO'), 'SCORE_CONFIANCA'] = 2
    lista.loc[lista.TIPO_SINAL.eq('DEFICIT_POSSIVEL_SILENCIO'), 'SCORE_CONFIANCA'] = 1

    lista['SCORE_TRAJETORIA'] = 0
    lista.loc[lista.TENDENCIA.eq('CRESCENTE'), 'SCORE_TRAJETORIA'] = 2
    atividade = (pd.to_numeric(lista.N_ANTERIOR_3_MESES, errors='coerce').fillna(0).gt(0) |
                 pd.to_numeric(lista.N_RECENTE_3_MESES, errors='coerce').fillna(0).gt(0))
    lista.loc[lista.TENDENCIA.eq('ESTAVEL') & atividade, 'SCORE_TRAJETORIA'] = 1
    lista['SCORE_EXPOSICAO'] = lista.DRENAGEM_ATE_100M.eq('Sim').astype(int)

    lista['PONTOS_CONFIANCA'] = lista.SCORE_CONFIANCA / 2 * PESOS['CONFIANCA']
    lista['PONTOS_TRAJETORIA'] = lista.SCORE_TRAJETORIA / 2 * PESOS['TRAJETORIA']
    lista['PONTOS_EXPOSICAO'] = lista.SCORE_EXPOSICAO * PESOS['EXPOSICAO']
    lista['SCORE_PRIORIDADE'] = (
        lista.PONTOS_CONFIANCA + lista.PONTOS_TRAJETORIA + lista.PONTOS_EXPOSICAO
    ).round(1)
    lista['FAIXA_PRIORIDADE'] = np.select(
        [lista.SCORE_PRIORIDADE.ge(FAIXA_ALTA_MIN), lista.SCORE_PRIORIDADE.ge(FAIXA_MEDIA_MIN)],
        ['ALTA', 'MEDIA'], default='BAIXA',
    )
    lista['PENDENCIAS_DADOS'] = lista.apply(_pendencias, axis=1)
    lista['JUSTIFICATIVA'] = lista.apply(
        lambda r: ' '.join((_texto_confiança(r), _texto_trajetoria(r), _componentes_exposicao(r)[1])),
        axis=1,
    )
    lista['RECOMENDACAO'] = lista.apply(_recomendacao, axis=1)

    lista = lista.sort_values(
        ['SCORE_PRIORIDADE', 'PONTOS_CONFIANCA', 'PONTOS_TRAJETORIA',
         'PONTOS_EXPOSICAO', 'N_DENUNCIAS', 'ID_PONTO'],
        ascending=[False, False, False, False, False, True], kind='stable',
    ).reset_index(drop=True)
    lista.insert(0, 'POSICAO', np.arange(1, len(lista) + 1))
    return lista


def main() -> None:
    caminhos = {
        'exposição': OUTPUT / 'ficha_exposicao_por_ponto.csv',
        'confiança': OUTPUT / 'confianca_por_ponto.csv',
        'trajetória': OUTPUT / 'trajetoria_por_ponto.csv',
    }
    for nome, caminho in caminhos.items():
        if not caminho.exists():
            raise FileNotFoundError(f'Execute a Sprint correspondente antes da priorização: {caminho} ({nome}).')
    exposicao = pd.read_csv(caminhos['exposição'])
    confianca = pd.read_csv(caminhos['confiança'])
    trajetoria = pd.read_csv(caminhos['trajetória'])
    lista = montar_lista_priorizada(exposicao, confianca, trajetoria)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    lista.to_csv(OUTPUT / 'lista_priorizada.csv', index=False, encoding='utf-8-sig')
    resumo = (lista.groupby(['FAIXA_PRIORIDADE', 'RECOMENDACAO'], dropna=False)
              .agg(N_PONTOS=('ID_PONTO', 'size'), SCORE_MEDIO=('SCORE_PRIORIDADE', 'mean'))
              .reset_index().sort_values(['FAIXA_PRIORIDADE', 'RECOMENDACAO']))
    resumo.to_csv(OUTPUT / 'resumo_priorizacao.csv', index=False, encoding='utf-8-sig')
    print(f'Lista priorizada: {len(lista)} pontos')
    print(f'Faixas: {lista.FAIXA_PRIORIDADE.value_counts().to_dict()}')
    print(f'Recomendações: {lista.RECOMENDACAO.value_counts().to_dict()}')
    print(f'Períodos temporais: {lista.PERIODO_ANTERIOR.iloc[0]} e {lista.PERIODO_RECENTE.iloc[0]}')
    print(f'Pesos: confiança {PESOS["CONFIANCA"]}%, trajetória {PESOS["TRAJETORIA"]}%, '
          f'exposição {PESOS["EXPOSICAO"]}%')
    print('Saídas: lista_priorizada.csv e resumo_priorizacao.csv')


if __name__ == '__main__':
    main()