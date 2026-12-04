"""Diagnósticos de encerramento: datas excluídas e território, sem corrigir a origem."""
import json

import geopandas as gpd
import pandas as pd

from camada_preventiva.exposicao import ROOT, CRS_M


def main():
    saidas, proc = ROOT / 'saidas', ROOT / 'dados/processado'
    datas = pd.read_csv(saidas / 'diagnostico_datas_excluidas.csv')
    base = pd.read_parquet(proc / '156_limpo.parquet')
    historico = pd.read_parquet(proc / 'denuncias_pontos.parquet')
    areas = gpd.read_parquet(proc / 'confianca_areas.parquet').to_crs(CRS_M)
    territorio = areas.geometry.union_all()
    ids_fora = pd.read_csv(saidas / 'denuncias_fora_area.csv').ID_LINHA
    fora = historico[historico.ID_LINHA.isin(ids_fora)].copy()
    geo = gpd.GeoSeries(gpd.points_from_xy(fora.X, fora.Y), crs=CRS_M, index=fora.index)
    fora['DISTANCIA_RPA_M'] = geo.distance(territorio)
    campos = ['ID_LINHA', 'ID_PONTO', 'BAIRRO', 'LAT', 'LON', 'DISTANCIA_RPA_M']
    fora[campos].sort_values('DISTANCIA_RPA_M', ascending=False).to_csv(
        saidas / 'diagnostico_territorio.csv', index=False)
    confianca = pd.read_csv(saidas / 'confianca_por_ponto.csv')
    datas['ANO_DEMANDA'] = pd.to_datetime(datas.DATA_DEMANDA, errors='coerce').dt.year
    contagens = (datas.groupby(['ANO_ARQUIVO', 'ANO_DEMANDA', 'MOTIVO_EXCLUSAO'], dropna=False)
                 .size().reset_index(name='N_REGISTROS'))
    contagens.to_csv(saidas / 'resumo_datas_excluidas.csv', index=False)
    resumo = {
        'politica_datas': 'Demanda no mesmo ano do arquivo; demais registros em diagnóstico',
        'datas_excluidas': len(datas),
        'motivos_datas': datas.MOTIVO_EXCLUSAO.value_counts().to_dict(),
        'datas_por_arquivo': {str(k): int(v) for k, v in datas.ANO_ARQUIVO.value_counts().items()},
        'atualizacoes_anteriores_demanda': int(base.DATA_ULT_SITUACAO.lt(base.DATA_DEMANDA).sum()),
        'denuncias_fora_rpa': len(fora),
        'centros_fora_rpa': int(confianca.TIPO_SINAL.eq('TERRITORIO_PENDENTE').sum()),
        'distancia_fora_min_m': float(fora.DISTANCIA_RPA_M.min()) if len(fora) else None,
        'distancia_fora_max_m': float(fora.DISTANCIA_RPA_M.max()) if len(fora) else None,
        'fora_a_mais_de_100m': int(fora.DISTANCIA_RPA_M.gt(100).sum()),
        'decisao_territorio': 'Preservar coordenadas, excluir do observado por área e sinalizar revisão',
    }
    (saidas / 'diagnostico_final.json').write_text(
        json.dumps(resumo, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(resumo, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
