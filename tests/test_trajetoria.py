import unittest
from datetime import date

import pandas as pd

from camada_preventiva.trajetoria import calcular_trajetoria, janela_chuvosa_proxima


class TrajetoriaTest(unittest.TestCase):
    def historico(self):
        registros = []
        por_ponto = {
            1: {'2024-05': 1, '2024-06': 1, '2024-07': 1, '2024-08': 1,
                '2024-09': 2, '2024-10': 2, '2024-11': 2},
            2: {'2024-06': 1, '2024-07': 1, '2024-08': 1,
                '2024-09': 1, '2024-10': 1, '2024-11': 1},
            3: {'2024-06': 2, '2024-07': 2, '2024-08': 2,
                '2024-09': 1, '2024-10': 1, '2024-11': 1},
            4: {'2024-10': 1, '2024-11': 1, '2024-12': 1},
        }
        row_id = 1
        for id_ponto, meses in por_ponto.items():
            for mes, quantidade in meses.items():
                for dia in range(1, quantidade + 1):
                    registros.append({'ID_LINHA': row_id, 'ID_PONTO': id_ponto,
                                      'DATA_DEMANDA': f'{mes}-{dia:02d}'})
                    row_id += 1
        denuncias = pd.DataFrame(registros)
        pontos = (denuncias.groupby('ID_PONTO').size().rename('N_DENUNCIAS')
                  .reset_index())
        return denuncias, pontos

    def test_compara_blocos_iguais_e_identifica_quatro_estados(self):
        denuncias, pontos = self.historico()
        mensal, resumo = calcular_trajetoria(denuncias, pontos, date(2024, 11, 5))
        por_id = resumo.set_index('ID_PONTO')
        self.assertEqual(por_id.loc[1, 'TENDENCIA'], 'CRESCENTE')
        self.assertEqual(por_id.loc[2, 'TENDENCIA'], 'ESTAVEL')
        self.assertEqual(por_id.loc[3, 'TENDENCIA'], 'DECRESCENTE')
        self.assertEqual(por_id.loc[4, 'TENDENCIA'], 'HISTORICO_INSUFICIENTE')
        self.assertEqual(por_id.loc[1, 'N_ANTERIOR_3_MESES'], 3)
        self.assertEqual(por_id.loc[1, 'N_RECENTE_3_MESES'], 6)
        self.assertEqual(por_id.loc[1, 'PERIODO_ANTERIOR'], '2024-06/2024-08')
        self.assertEqual(por_id.loc[1, 'PERIODO_RECENTE'], '2024-09/2024-11')
        self.assertEqual(mensal.loc[mensal.MES.eq('2024-12'), 'MES_COMPLETO'].unique().tolist(), [False])
        self.assertEqual(int(mensal.loc[mensal.ID_PONTO.eq(1) & mensal.MES.eq('2024-10'),
                                         'N_DENUNCIAS_MES'].iloc[0]), 2)
        meses_ponto_novo = mensal.loc[mensal.ID_PONTO.eq(4), 'MES']
        self.assertEqual(meses_ponto_novo.min(), '2024-10')

    def test_janela_chuvosa_ativa_ou_a_ate_30_dias(self):
        self.assertTrue(janela_chuvosa_proxima(date(2026, 5, 5)))
        self.assertTrue(janela_chuvosa_proxima(date(2027, 1, 31)))
        self.assertFalse(janela_chuvosa_proxima(date(2027, 1, 29)))
        self.assertFalse(janela_chuvosa_proxima(date(2026, 11, 5)))

    def test_ids_nullable_do_historico_comparam_com_ids_inteiros_dos_pontos(self):
        denuncias, pontos = self.historico()
        denuncias['ID_PONTO'] = pd.array(denuncias.ID_PONTO, dtype='Int64')
        _, resumo = calcular_trajetoria(denuncias, pontos, date(2024, 11, 5))
        self.assertEqual(len(resumo), len(pontos))

    def test_ids_e_datas_invalidos_bloqueiam_calculo(self):
        denuncias, pontos = self.historico()
        with self.assertRaisesRegex(ValueError, 'ID_LINHA'):
            calcular_trajetoria(denuncias.assign(ID_LINHA=1), pontos)
        denuncias.loc[0, 'DATA_DEMANDA'] = pd.NaT
        with self.assertRaisesRegex(ValueError, 'DATA_DEMANDA'):
            calcular_trajetoria(denuncias, pontos)


if __name__ == '__main__':
    unittest.main()
