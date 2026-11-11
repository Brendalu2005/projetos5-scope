import unittest

import pandas as pd

from camada_preventiva.priorizacao import montar_lista_priorizada


class PriorizacaoTest(unittest.TestCase):
    def entradas(self):
        exposicao = pd.DataFrame({
            'ID_PONTO': [1, 2, 3, 4],
            'N_DENUNCIAS': [5, 3, 2, 1],
            'DISTANCIA_DRENAGEM_M': [20.0, 130.0, 40.0, float('nan')],
            'TIPO_DRENAGEM_PROXIMA': ['CG', 'PV', 'BL', 'Sem dado'],
            'DRENAGEM_ATE_100M': ['Sim', 'Não', 'Sim', 'Sem dado'],
            'STATUS_COLETA': ['UNICA', 'UNICA', 'SEM_COBERTURA_MAPEADA', 'AMBIGUA'],
            'STATUS_ROTEIRO': ['SEM_CORRESPONDENCIA', 'CANDIDATO_TEXTUAL', 'AMBIGUO', 'SEM_CORRESPONDENCIA'],
        })
        confianca = pd.DataFrame({
            'ID_PONTO': [1.0, 2.0, 3.0, 4.0],
            'N_DENUNCIAS': [5, 3, 2, 1],
            'CLASSIFICACAO': ['CONFIRMADO', 'A_VERIFICAR', 'A_VERIFICAR', 'A_VERIFICAR'],
            'TIPO_SINAL': ['OBSERVADO_IGUAL_OU_ACIMA', 'DEFICIT_POSSIVEL_SILENCIO',
                           'TERRITORIO_PENDENTE', 'OBSERVADO_IGUAL_OU_ACIMA'],
            'BAIRRO_AREA': ['Bairro A', 'Bairro B', None, 'Bairro D'],
            'OBSERVADO_AREA': [10, 2, None, 1],
            'ESPERADO_AREA': [8.0, 5.0, None, 1.0],
        })
        trajetoria = pd.DataFrame({
            'ID_PONTO': [1, 2, 3, 4],
            'N_ANTERIOR_3_MESES': [1, 1, 0, None],
            'N_RECENTE_3_MESES': [3, 4, 0, None],
            'PERIODO_ANTERIOR': ['2025-03/2025-05'] * 4,
            'PERIODO_RECENTE': ['2025-06/2025-08'] * 4,
            'TENDENCIA': ['CRESCENTE', 'CRESCENTE', 'ESTAVEL', 'HISTORICO_INSUFICIENTE'],
            'JANELA_CHUVOSA_PROXIMA': [False] * 4,
            'DATA_REFERENCIA_JANELA': ['2026-11-05'] * 4,
        })
        return exposicao, confianca, trajetoria

    def test_pesos_e_ordem_sao_deterministicos(self):
        entradas = self.entradas()
        lista = montar_lista_priorizada(*entradas)
        self.assertEqual(lista.ID_PONTO.tolist(), [1, 2, 3, 4])
        self.assertEqual(lista.POSICAO.tolist(), [1, 2, 3, 4])
        self.assertEqual(lista.SCORE_PRIORIDADE.tolist(), [100.0, 55.0, 25.0, 0.0])
        self.assertEqual(lista.FAIXA_PRIORIDADE.tolist(), ['ALTA', 'MEDIA', 'BAIXA', 'BAIXA'])

    def test_possivel_silencio_e_territorio_pendente_nao_sao_confirmados(self):
        lista = montar_lista_priorizada(*self.entradas()).set_index('ID_PONTO')
        self.assertEqual(lista.loc[2, 'SCORE_CONFIANCA'], 1)
        self.assertEqual(lista.loc[2, 'RECOMENDACAO'], 'INVESTIGAR_POSSIVEL_SILENCIO')
        self.assertEqual(lista.loc[3, 'SCORE_CONFIANCA'], 0)
        self.assertEqual(lista.loc[3, 'RECOMENDACAO'], 'REVISAR_TERRITORIO')

    def test_roteiro_textual_nao_afeta_score_e_pendencia_fica_visivel(self):
        exposicao, confianca, trajetoria = self.entradas()
        original = montar_lista_priorizada(exposicao, confianca, trajetoria).set_index('ID_PONTO')
        exposicao.loc[1, 'STATUS_ROTEIRO'] = 'AMBIGUO'
        alterado = montar_lista_priorizada(exposicao, confianca, trajetoria).set_index('ID_PONTO')
        self.assertEqual(original.loc[2, 'SCORE_PRIORIDADE'], alterado.loc[2, 'SCORE_PRIORIDADE'])
        self.assertIn('candidato', alterado.loc[2, 'PENDENCIAS_DADOS'])

    def test_meses_sem_registros_nao_recebem_pontos_de_tendencia(self):
        lista = montar_lista_priorizada(*self.entradas()).set_index('ID_PONTO')
        self.assertEqual(lista.loc[3, 'SCORE_TRAJETORIA'], 0)
        self.assertIn('zero denúncias', lista.loc[3, 'JUSTIFICATIVA'])

    def test_conjunto_de_ids_diferente_bloqueia_integracao(self):
        exposicao, confianca, trajetoria = self.entradas()
        trajetoria.loc[0, 'ID_PONTO'] = 99
        with self.assertRaisesRegex(ValueError, 'mesmo conjunto'):
            montar_lista_priorizada(exposicao, confianca, trajetoria)

    def test_contagens_divergentes_bloqueiam_integracao(self):
        exposicao, confianca, trajetoria = self.entradas()
        confianca.loc[0, 'N_DENUNCIAS'] = 99
        with self.assertRaisesRegex(ValueError, 'N_DENUNCIAS diverge'):
            montar_lista_priorizada(exposicao, confianca, trajetoria)


if __name__ == '__main__':
    unittest.main()