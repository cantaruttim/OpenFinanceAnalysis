import pandas as pd

file_name = 'transacoes_categorizadas.xlsx'


## PROPORÇÃO DOS CASOS CATEGORIZADOS

transacoes_categorizadas = pd.read_excel(file_name)


df_agg = (
    transacoes_categorizadas
        .groupby(['categoria_macro', 'categoria_l2'])
        .size()
        .reset_index(name='qtd')
)

df_agg['freq_rel_%'] = round((df_agg['qtd'] / df_agg['qtd'].sum()) * 100, 2)

print(df_agg.sort_values(by='freq_rel_%', ascending=False))


print("\nPorcentagem de Outros:")
pct_outros = (
    (df_agg['categoria_macro'] == 'Outros').mean() * 100
)

print(f"% Outros: {pct_outros:.2f}%")


# Porcentagem de Outros: 6.67%

#           categoria_macro                      categoria_l2   qtd  freq_rel_%
# 21  Prioridade Financeira                    Transferências  7542       43.08
# 13  Prioridade Financeira                  Cartão de Débito  2740       15.65
# 26                  Renda  Outras Transferências de Crédito  2621       14.97
# 11                 Outros                            Outros  1175        6.71
# 25                  Renda                     Outras Rendas  1003        5.73
# 3          Estilo de Vida                             Lazer   371        2.12
# 0          Estilo de Vida                       Alimentação   309        1.77
# 4          Estilo de Vida                        Mobilidade   259        1.48
# 29                  Renda           Resgate de investimento   245        1.40
# 1          Estilo de Vida                       Assinaturas   188        1.07
# 7       Gastos Essenciais                 Essenciais Gerais   164        0.94
# 9       Gastos Essenciais                      Supermercado   151        0.86
# 15  Prioridade Financeira               Juros, IOF e Multas   138        0.79
# 12  Prioridade Financeira                        Aplicações    84        0.48
# 17  Prioridade Financeira                Pagamento de conta    76        0.43
# 10                 Outros                  Empresa Genérica    58        0.33
# 5          Estilo de Vida                 Serviços Digitais    54        0.31
# 6       Gastos Essenciais                       Combustível    51        0.29
# 19  Prioridade Financeira              Serviços Financeiros    51        0.29
# 8       Gastos Essenciais                          Farmácia    48        0.27
# 24                  Renda                 Estorno/Reembolso    39        0.22
# 2          Estilo de Vida                    Compras Online    39        0.22
# 18  Prioridade Financeira           Renegociação de Dívidas    33        0.19
# 14  Prioridade Financeira                       Empréstimos    32        0.18
# 20  Prioridade Financeira                   Taxas Bancárias    12        0.07
# 28                  Renda          Resgate de Investimentos    10        0.06
# 27                  Renda                       Renda Ativa     6        0.03
# 16  Prioridade Financeira                            Multas     3        0.02
# 22                  Renda                          Cashback     3        0.02
# 23                  Renda                          Depósito     2        0.01