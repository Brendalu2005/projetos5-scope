"""Sprint 6: contagens mensais e tendência observacional por ponto."""
from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
PROCESSED = ROOT / 'dados' / 'processado'
OUTPUT = ROOT / 'saidas'
MESES_CHUVOSOS = tuple(range(3, 9))
ANTECEDENCIA_CHUVA_DIAS = 30
MESES_POR_PERIODO = 3


def janela_chuvosa_proxima(data_referencia: date | datetime | str | None = None) -> bool:
    """Indica período chuvoso ativo ou início a até 30 dias da referência."""
    referencia = pd.Timestamp(data_referencia or date.today()).date()
    if referencia.month in MESES_CHUVOSOS:
        return True
    mes_inicio = MESES_CHUVOSOS[0]
    inicio_ano = referencia.year if referencia.month < mes_inicio else referencia.year + 1
    inicio_proxima_janela = date(inicio_ano, mes_inicio, 1)
    dias = (inicio_proxima_janela - referencia).days
    return 0 <= dias <= ANTECEDENCIA_CHUVA_DIAS


def calcular_trajetoria(denuncias: pd.DataFrame, pontos: pd.DataFrame,
                        data_referencia: date | datetime | str | None = None
                        ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Retorna contagem por mês/ponto e resumo com comparação de períodos iguais."""
    campos = {'ID_LINHA', 'ID_PONTO', 'DATA_DEMANDA'}
    if not campos.issubset(denuncias.columns):
        raise ValueError(f'Histórico sem campos obrigatórios: {sorted(campos - set(denuncias.columns))}')
    if not {'ID_PONTO'}.issubset(pontos.columns):
        raise ValueError('Tabela de pontos sem ID_PONTO.')
    if denuncias.empty or pontos.empty:
        raise ValueError('Histórico de denúncias e pontos não podem estar vazios.')
    if denuncias.ID_LINHA.isna().any() or denuncias.ID_LINHA.duplicated().any():
        raise ValueError('ID_LINHA deve estar preenchido e ser único no histórico.')
    if denuncias.ID_PONTO.isna().any() or pontos.ID_PONTO.isna().any() or pontos.ID_PONTO.duplicated().any():
        raise ValueError('ID_PONTO deve estar preenchido e ser único na tabela de pontos.')

    dados = denuncias[['ID_LINHA', 'ID_PONTO', 'DATA_DEMANDA']].copy()
    dados['DATA_DEMANDA'] = pd.to_datetime(dados.DATA_DEMANDA, errors='coerce')
    if dados.DATA_DEMANDA.isna().any():
        raise ValueError('Há DATA_DEMANDA ausente ou inválida no histórico.')
    if set(dados.ID_PONTO) != set(pontos.ID_PONTO):
        raise ValueError('IDs do histórico e da tabela de pontos não correspondem.')
    contagens_ponto = dados.ID_PONTO.value_counts().sort_index()
    if 'N_DENUNCIAS' in pontos.columns:
        esperadas = pontos.set_index('ID_PONTO').N_DENUNCIAS.sort_index()
        if contagens_ponto.astype('int64').tolist() != esperadas.astype('int64').tolist():
            raise ValueError('Contagens do histórico diferem da tabela de pontos.')

    dados['MES'] = dados.DATA_DEMANDA.dt.to_period('M')
    primeiro_mes = dados.MES.min()
    ultimo_mes = dados.MES.max()
    ids_pontos = pontos.ID_PONTO.sort_values().tolist()
    contagens_mensais = dados.groupby(['ID_PONTO', 'MES']).size()
    primeiros_meses = dados.groupby('ID_PONTO').MES.min()
    series = []
    for id_ponto in ids_pontos:
        meses_ponto = pd.period_range(primeiros_meses.loc[id_ponto], ultimo_mes, freq='M')
        indice_ponto = pd.MultiIndex.from_product([[id_ponto], meses_ponto],
                                                  names=['ID_PONTO', 'MES'])
        series.append(contagens_mensais.reindex(indice_ponto, fill_value=0)
                      .rename('N_DENUNCIAS_MES').reset_index())
    mensal = pd.concat(series, ignore_index=True)
    mensal['MES'] = mensal.MES.astype(str)
    mensal['MES_COMPLETO'] = mensal.MES.map(
        lambda mes: primeiro_mes < pd.Period(mes, freq='M') < ultimo_mes)
    mes_anterior_chuvoso = (MESES_CHUVOSOS[0] - 2) % 12 + 1
    mensal['MES_NA_JANELA_CHUVOSA'] = mensal.MES.map(
        lambda mes: pd.Period(mes, freq='M').month in (mes_anterior_chuvoso, *MESES_CHUVOSOS))

    fim_recente = ultimo_mes - 1
    inicio_recente = fim_recente - (MESES_POR_PERIODO - 1)
    fim_anterior = inicio_recente - 1
    inicio_anterior = fim_anterior - (MESES_POR_PERIODO - 1)
    primeira_completa = primeiro_mes + 1
    primeiras_datas = dados.groupby('ID_PONTO').DATA_DEMANDA.min().dt.to_period('M')
    mensal_indexado = mensal.assign(MES=pd.PeriodIndex(mensal.MES, freq='M')).set_index(['ID_PONTO', 'MES'])
    janela_proxima = janela_chuvosa_proxima(data_referencia)
    referencia = pd.Timestamp(data_referencia or date.today()).date().isoformat()
    resumo = []

    for id_ponto in ids_pontos:
        historico_suficiente = (
            primeira_completa <= inicio_anterior and primeiras_datas.loc[id_ponto] <= inicio_anterior
        )
        anterior = recente = pd.NA
        tendencia = 'HISTORICO_INSUFICIENTE'
        if historico_suficiente:
            anterior = int(mensal_indexado.loc[(id_ponto, inicio_anterior):(id_ponto, fim_anterior),
                                               'N_DENUNCIAS_MES'].sum())
            recente = int(mensal_indexado.loc[(id_ponto, inicio_recente):(id_ponto, fim_recente),
                                              'N_DENUNCIAS_MES'].sum())
            if recente > anterior:
                tendencia = 'CRESCENTE'
            elif recente < anterior:
                tendencia = 'DECRESCENTE'
            else:
                tendencia = 'ESTAVEL'
        resumo.append({
            'ID_PONTO': id_ponto,
            'N_ANTERIOR_3_MESES': anterior,
            'N_RECENTE_3_MESES': recente,
            'PERIODO_ANTERIOR': f'{inicio_anterior}/{fim_anterior}',
            'PERIODO_RECENTE': f'{inicio_recente}/{fim_recente}',
            'TENDENCIA': tendencia,
            'JANELA_CHUVOSA_PROXIMA': janela_proxima,
            'DATA_REFERENCIA_JANELA': referencia,
        })

    mensal['MES'] = mensal.MES.astype(str)
    return mensal, pd.DataFrame(resumo)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data-referencia', type=date.fromisoformat,
                        help='Data YYYY-MM-DD para avaliar proximidade da janela chuvosa; padrão: hoje.')
    args = parser.parse_args(argv)
    historico_path = PROCESSED / 'denuncias_pontos.parquet'
    pontos_path = PROCESSED / 'pontos_agrupados.parquet'
    for caminho in (historico_path, pontos_path):
        if not caminho.exists():
            raise FileNotFoundError(f'Arquivo necessário não encontrado: {caminho}')
    denuncias = pd.read_parquet(historico_path)
    pontos = pd.read_parquet(pontos_path)
    mensal, resumo = calcular_trajetoria(denuncias, pontos, args.data_referencia)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    mensal.to_csv(OUTPUT / 'trajetoria_mensal_por_ponto.csv', index=False, encoding='utf-8-sig')
    resumo.to_csv(OUTPUT / 'trajetoria_por_ponto.csv', index=False, encoding='utf-8-sig')
    print(f'Contagens mensais: {len(mensal):,} linhas ({mensal.ID_PONTO.nunique():,} pontos)')
    print(f'Tendências: {resumo.TENDENCIA.value_counts().to_dict()}')
    print(f'Janela chuvosa próxima na referência {resumo.DATA_REFERENCIA_JANELA.iloc[0]}: '
          f'{janela_chuvosa_proxima(args.data_referencia)}')
    print('Saídas: trajetoria_mensal_por_ponto.csv e trajetoria_por_ponto.csv')


if __name__ == '__main__':
    main()
