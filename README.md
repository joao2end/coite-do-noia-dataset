# Dataset — Coité do Nóia (AL) no Portal da Transparência de Alagoas

Dados do [Portal da Transparência Graciliano Ramos](https://transparencia.al.gov.br) (Governo do Estado de Alagoas) sobre o município de **Coité do Nóia** (IBGE 2702009, CNPJ da prefeitura 12.198.719/0001-68), coletados pela [API pública do portal](https://transparencia.al.gov.br/portal/api).

Período: 2015 a 2026 (2026 parcial, até a data da coleta).

## Arquivos (`dados/`)

CSV separado por `;`, UTF-8 com BOM (abre direto no Excel). Valores em reais com ponto decimal.

| Arquivo | Conteúdo |
|---|---|
| `repasses_constitucionais_mensais.csv` | Repasses constitucionais do Estado à prefeitura por mês e tributo (ICMS, IPVA, IPI, cotas FUNDEB etc.) |
| `despesas_estado_para_municipio.csv` | Despesas do Estado pagas a órgãos municipais, por ano, órgão estadual e natureza da despesa (empenhado, liquidado, pago) |
| `convenios.csv` | Convênios do Estado com órgãos municipais, por ano de início |
| `orgaos_municipais.csv` | Órgãos municipais identificados como favorecidos (prefeitura e fundos de saúde, educação e assistência social) |

### Observações

- Em `despesas_estado_para_municipio.csv` o portal às vezes separa empenho e pagamento da mesma despesa em linhas diferentes (com subtítulo distinto, por exemplo vazio e "TODO ESTADO"). Some as colunas para ter o total.
- Os órgãos municipais foram encontrados buscando favorecidos com "COITE DO NOIA" no nome. Um órgão com nome diferente no cadastro do Estado ficaria de fora.
- Os repasses são registrados no CNPJ da prefeitura.

## Atualizar os dados

Requer Python 3.9+ (apenas biblioteca padrão):

```bash
python coletar.py            # 2015 até o ano atual
python coletar.py 2020 2024  # intervalo específico
```

A coleta completa leva cerca de 10 a 15 minutos, porque o portal responde devagar.

## Licença dos dados

Os dados do portal são publicados sob [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.pt_BR). Fonte: Governo do Estado de Alagoas, Portal da Transparência.
