import pandas as pd
import re

transacoes = pd.read_csv(
    './data/sheet_one.csv',
    sep=';',
    encoding='latin1')

transacoes['transactionDate'] = pd.to_datetime(transacoes['transactionDate'], errors='coerce')
transacoes['creditDebitType'] = transacoes['creditDebitType'].str.upper()


def classificar_robusto(row):
    """
    Classifica uma transação em categoria_macro, categoria_l2 e score (0-1).
    """
    desc = str(row.get('transactionName', '')).lower().strip()
    tipo = str(row.get('creditDebitType', '')).lower()
    ttype = str(row.get('type', '')).lower()

    if tipo == 'credito':
        if re.search(r'resgate|aplic', desc) or ttype == 'resgate_aplic_financeira':
            return 'Renda', 'Resgate de investimento', 1.0
        if re.search(r'deposito|dep ', desc):
            return 'Renda', 'Depósito', 0.95
        if re.search(r'rendimento', desc):
            return 'Renda', 'Rendimento', 1.0
        if re.search(r'saque|banco', desc):
            return 'Renda','Outras transações de crédito', 1.0
        if re.search(r'emprest', desc):
            return 'Renda', 'Recebimento de empréstimo', 0.9
        if re.search(r'cashback|pontos', desc):
            return 'Renda', 'Cashback', 0.9
        if re.search(r'estorno|reembolso', desc):
            return 'Renda', 'Estorno/Reembolso', 0.95
        if re.search(r'resg poup|\bcentral\b|\binternet\b|\bapp\b', desc):
            return 'Renda', 'Resgate de Investimentos', 0.95
        if re.search(r'pgto.*cred.*sal[aá]rio|sal[aá]rio.*cred|cred.*sal[aá]rio', desc):
            return 'Renda', 'Renda Ativa', 1.0
        if desc == 'transferência recebida':
            return 'Renda', 'Outras Transferências de Crédito', 1.0
        return 'Renda', 'Outras Rendas', 0.7

    if '|' in desc:
        partes = desc.split('|')
        desc = partes[1].strip()

    casos_diretos = [
        (r'aplica(ç|c)ao|rdb|cdb', 'Prioridade Financeira', 'Aplicações', 1.0),
        (r'resgate de emprest|empréstimo', 'Prioridade Financeira', 'Empréstimos', 0.95),
        (r'pgto.*cred.*sal[aá]rio|sal[aá]rio.*cred|cred.*sal[aá]rio', 'Renda', 'Renda Ativa', 1.0),
        (r'resg poup|\bcentral\b|\binternet\b|\bapp\b', 'Renda', 'Resgate de Investimentos', 0.95),
        (r'transferência enviada|pix|localpay|transfer', 'Prioridade Financeira', 'Transferências', 0.95),
        (r'iof|juros|multa', 'Prioridade Financeira', 'Juros, IOF e Multas', 1.0),
        (r'divida|acordo', 'Prioridade Financeira', 'Multas', 1.0),
        (r'transferência recebida|valor adicionado para pix no crédito', 'Renda', 'Outra Transferências de Crédito', 1.0),
        (r'99|uber', 'Estilo de Vida', 'Mobilidade', 1.0),
        (r'transfer[êe]ncia enviada.*(fidc|supersim|financeira|credito|financ)', 'Prioridade Financeira', 'Aplicação em Investimento', 1.0),
        (r'proventos', 'Renda', 'Recebimento de outros produtos financeiros', 1.0),
        (r'renegocia', 'Prioridade Financeira', 'Renegociação de Dívidas', 1.0),
        (r'nupay', 'Estilo de Vida', 'Compras Online', 0.85),
        (r'apple\.com|apple bill', 'Estilo de Vida', 'Assinaturas', 0.95),
        (r'google', 'Estilo de Vida', 'Assinaturas', 0.9),
        (r'helpdigital', 'Estilo de Vida', 'Serviços Digitais', 0.85)
    ]

    for pattern, cat, l2, s in casos_diretos:
        if re.search(pattern, desc):
            return cat, l2, s

    if desc in ['outros', 'outro']:
        return 'Outros', 'Outros', 0.1
    
    if tipo in ['outro','outros'] and ttype == 'outros':
        return 'Outros', 'Outros', 0.0

    regras = {
        'Gastos Essenciais': {
            r'mercado|supermercado|atacad|comper': 3,
            r'farmacia|drogaria': 3,
            r'posto|combust': 3,
            r'padaria|acougue': 2,
            r'hort':2,
            r'energia|agua|conta|copel|telefone': 2.5,
            r'\buber\b|\b99\b|autopass': 2
        },
        'Estilo de Vida': {
            r'ifood|ifd|restaurant|lanch|pizza|burger|bar': 3,
            r'cafe|cafeteria|foodtosave': 2,
            r'shopping|loja|moda|roupa': 2,
            r'netflix|spotify': 2,
            r'beleza|cosmet|estetica': 2
        },
        'Prioridade Financeira': {
            r'pagseguro|mercadopago|paypal|sumup': 3,
            r'pagarme|ebanx|onepay|\bpay\b': 3,
            r'recv|receb': 3
        }
    }

    scores = {k: 0 for k in regras}

    for categoria, patterns in regras.items():
        for pattern, peso in patterns.items():
            if re.search(pattern, desc):
                scores[categoria] += peso

    melhor_categoria = max(scores, key=scores.get)
    melhor_score = scores[melhor_categoria]

    if melhor_score == 0:
        if re.search(r'^[a-z]+(\s[a-z]+){0,2}$', desc):
            return 'Prioridade Financeira', 'Transferências', 0.6
        if re.search(r'contrata(ç|c)ao', desc):
            return 'Prioridade Financeira', 'Pagamento de outros produtos financeiros', 0.7
        if re.search(r'\d{11,14}', desc):
            return 'Prioridade Financeira', 'Serviços Financeiros', 0.7
        if re.search(r'espetinhos|electron|compra|compra no débito|itau visa|débito',desc):
            return 'Prioridade Financeira','Cartão de Débito', 0.75
        if re.search(r'ltda|s\.a.|me$', desc):
            return 'Outros', 'Empresa Genérica', 0.5
        if re.search(r'imobiliaria|boleto|holding', desc):
            return 'Prioridade Financeira','Pagamento de conta',0.70
        if re.search(r'i.o.f|cobranca', desc):
            return 'Prioridade Financeira','Taxas Bancárias',0.70        
        return 'Outros', 'Outros', 0.2

    if melhor_categoria == 'Gastos Essenciais':
        if re.search(r'mercado|supermercado', desc):
            l2 = 'Supermercado'
        elif re.search(r'farmacia|drogaria', desc):
            l2 = 'Farmácia'
        elif re.search(r'posto|combust', desc):
            l2 = 'Combustível'
        elif re.search(r'\buber\b|\b99\b', desc):
            l2 = 'Transporte'
        else:
            l2 = 'Essenciais Gerais'
    elif melhor_categoria == 'Estilo de Vida':
        if re.search(r'ifood|restaurant|lanch|pizza', desc):
            l2 = 'Alimentação'
        elif re.search(r'netflix|spotify', desc):
            l2 = 'Assinaturas'
        else:
            l2 = 'Lazer'
    else:
        l2 = 'Serviços Financeiros'

    score_final = min(1, melhor_score / 5)
    return melhor_categoria, l2, round(score_final, 2)


transacoes[['categoria_macro', 'categoria_l2', 'score']] = (
    transacoes
        .apply(lambda row: pd.Series(classificar_robusto(row)), axis=1)
    )


print("Ajustes necessários:\n")
outros = transacoes[transacoes['categoria_macro'] == 'Outros']
print(outros['transactionName'].value_counts().head(15))


colunas_desejadas = [
    'bank_id',	
    'account_type',
    'creditDebitType',
    'transactionName',
    'transactionAmount',
    'partiePersonType',
    'partieCnpjCpf',
    'type',
    'categoria_macro',
    'categoria_l2',	
    'score'
]

transacoes = transacoes[
    [col for col in colunas_desejadas if col in transacoes.columns]
]

file_name = 'transacoes_categorizadas.xlsx'

transacoes.to_excel(file_name, index=False)

# | Nível     | % Outros |
# | --------- | -------- |
# | Ruim      | >40%     |
# | OK        | 20–40%   |
# | Bom       | 10–20%   |
# | Excelente | <10%     |
