import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib import cm
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle
import seaborn as sns
from datetime import datetime

# ─────────────────────────────────────────────────────────────
# LEITURA E LIMPEZA
# ─────────────────────────────────────────────────────────────
df = pd.read_csv(
    './data/sheet_two.csv',
    sep=';',
    encoding='latin1',
    engine='python'
)

df.columns = df.columns.str.strip()

df['transactionDate'] = pd.to_datetime(df['transactionDate'], errors='coerce')
df['transactionAmount'] = pd.to_numeric(
    df['transactionAmount'].astype(str).str.replace(',', '.').str.strip(),
    errors='coerce'
)
df['balance'] = pd.to_numeric(
    df['balance'].astype(str).str.replace(',', '.').str.strip(),
    errors='coerce'
)
df['creditDebitType'] = df['creditDebitType'].astype(str).str.lower().str.strip()
df['transactionName'] = df['transactionName'].fillna('').astype(str).str.lower().str.strip()
df['thirdCategory']   = df['thirdCategory'].fillna('outros').astype(str).str.lower().str.strip()

df['mes']        = df['transactionDate'].dt.to_period('M')
df['tipo_fluxo'] = np.where(df['creditDebitType'] == 'credito', 'entrada', 'saida')
df['valor_abs']  = df['transactionAmount'].abs()

df = df[['transactionDate', 'bank_id', 'mes', 'transactionName', 'tipo_fluxo',
         'creditDebitType', 'completedAuthorisedPaymentType', 'type', 'partieCnpjCpf',
         'partiePersonType', 'brandName', 'transactionAmount', 'balance', 'valor_abs']]


# ─────────────────────────────────────────────────────────────
# BLOCO 1 — FLUXO GERAL
# ─────────────────────────────────────────────────────────────
def return_fluxo(df):
    resumo = df.groupby('tipo_fluxo')['transactionAmount'].sum().reset_index()
    fluxo  = (df.groupby(['mes', 'tipo_fluxo'])['transactionAmount']
                .sum().reset_index())
    fluxo_pivot = fluxo.pivot(index='mes', columns='tipo_fluxo',
                              values='transactionAmount').fillna(0)
    for col in ['entrada', 'saida']:
        if col not in fluxo_pivot:
            fluxo_pivot[col] = 0.0
    fluxo_pivot['saldo'] = fluxo_pivot['entrada'] - fluxo_pivot['saida']
    gastos = df[df['tipo_fluxo'] == 'saida'].fillna(0)
    return fluxo_pivot, gastos, resumo.fillna(0)

fluxo_pivot, gastos, resumo = return_fluxo(df)
print("Fluxo\n",  fluxo_pivot)
print("Resumo\n", resumo)


# ─────────────────────────────────────────────────────────────
# BLOCO 2 — SALDO ACUMULADO (dark theme)
# ─────────────────────────────────────────────────────────────
BG2      = '#0F172A'
CARD2    = '#1E293B'
TEXT2    = '#F1F5F9'
SUBTEXT2 = '#94A3B8'
GRID2    = '#334155'
C_ENT2   = '#10B981'
C_SAI2   = "#DD540A"

fluxo_acum = fluxo_pivot.copy()
fluxo_acum['saldo_acumulado'] = fluxo_acum['saldo'].cumsum()
fluxo_acum['var_pct']         = fluxo_acum['saldo_acumulado'].pct_change()
fluxo_acum['total']           = fluxo_acum['entrada'] + fluxo_acum['saida'].abs()
fluxo_acum['pct_entrada']     = fluxo_acum['entrada'] / fluxo_acum['total']
fluxo_acum['pct_saida']       = fluxo_acum['saida'].abs() / fluxo_acum['total']

max_val = float(fluxo_acum['saldo_acumulado'].max())
min_val = float(fluxo_acum['saldo_acumulado'].min())

fig, ax1 = plt.subplots(figsize=(25, 10), facecolor=BG2)
ax1.set_facecolor(CARD2)

norm   = plt.Normalize(min_val, max_val)
colors = cm.Blues(norm(fluxo_acum['saldo_acumulado'].values))
for i, v in enumerate(fluxo_acum['saldo_acumulado']):
    if v < 0:
        r, g, b = plt.matplotlib.colors.to_rgb(C_SAI2)
        colors[i] = (r, g, b, 0.85)

xi = np.arange(len(fluxo_acum))
ax1.bar(xi, fluxo_acum['saldo_acumulado'].values, color=colors,
        edgecolor='none', width=0.6, alpha=0.92)

ax1.set_ylabel('Saldo Acumulado', color=SUBTEXT2, fontsize=10)
ax1.tick_params(colors=SUBTEXT2, labelsize=9)
ax1.set_ylim(min_val * 1.25, max_val * 1.25)
ax1.yaxis.set_major_formatter(mticker.FuncFormatter(
    lambda v, _: (
        'R${:.1f}M'.format(v/1_000_000) if abs(v) >= 1e6
        else 'R${:.0f}K'.format(v/1_000) if abs(v) >= 1e3
        else 'R${:.0f}'.format(v)
    )
))
ax1.grid(axis='y', color=GRID2, linewidth=0.5, linestyle='--', alpha=0.6)
for s in ax1.spines.values():
    s.set_edgecolor(GRID2)

ax2 = ax1.twinx()
ax2.set_facecolor(CARD2)
ax2.plot(xi, fluxo_acum['pct_entrada'].values, linewidth=2.5, marker='o',
         markersize=6, color=C_ENT2, label='% Entrada')
ax2.plot(xi, fluxo_acum['pct_saida'].values, linewidth=2.5, marker='o',
         markersize=6, linestyle='--', color=C_SAI2, label='% Saida')
ax2.set_ylabel('% Entrada / Saida', color=SUBTEXT2, fontsize=10)
ax2.tick_params(colors=SUBTEXT2, labelsize=9)
ax2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: '{:.0%}'.format(v)))
for s in ax2.spines.values():
    s.set_edgecolor(GRID2)

for i, var in enumerate(fluxo_acum['var_pct']):
    if pd.isna(var) or np.isinf(var):
        continue
    sinal  = chr(9650) if var > 0 else chr(9660)
    texto  = '{} {:.1%}'.format(sinal, abs(var))
    cor    = C_ENT2 if var > 0 else C_SAI2
    y_val  = float(fluxo_acum['saldo_acumulado'].iloc[i])
    offset = max_val * 0.04
    y_text = y_val + offset if y_val >= 0 else y_val - offset
    va     = 'bottom' if y_val >= 0 else 'top'
    ax1.text(i, y_text, texto, ha='center', va=va,
             fontsize=10, color=cor, fontweight='bold')

mes_pior  = fluxo_acum['var_pct'].idxmin()
idx_pior  = list(fluxo_acum.index).index(mes_pior)
ax1.annotate(
    'Maior queda\n{}'.format(mes_pior),
    xy=(idx_pior, fluxo_acum.loc[mes_pior, 'saldo_acumulado']),
    xytext=(idx_pior, max_val * 0.75),
    arrowprops=dict(arrowstyle='->', color=TEXT2, lw=1.5),
    ha='center', color=TEXT2, fontsize=10, fontweight='bold'
)

ax1.set_xticks(xi)
ax1.set_xticklabels(fluxo_acum.index.astype(str), rotation=45,
                    ha='right', fontsize=9, color=SUBTEXT2)
ax1.set_title('Saldo Acumulado + Variacao % + Entrada vs Saida',
              color=TEXT2, fontsize=14, fontweight='bold', pad=14)
ax2.legend(fontsize=10, facecolor=CARD2, edgecolor=GRID2,
           labelcolor=TEXT2, loc='upper left', framealpha=0.9)

plt.tight_layout()
plt.savefig("evolucao_saldo_acumulado.png", dpi=150, bbox_inches='tight', facecolor=BG2)
plt.show()

# ─────────────────────────────────────────────────────────────
# BLOCO 3 — BARRAS EMPILHADAS POR BANCO
# ─────────────────────────────────────────────────────────────
df['mes_str'] = df['transactionDate'].dt.strftime('%b/%y')
df['mes_ord'] = df['transactionDate'].dt.to_period('M').astype(str)

meses_ord = (df[['mes_ord', 'mes_str']]
             .drop_duplicates()
             .sort_values('mes_ord')['mes_str']
             .values)

def safe_pivot(df, index, col, value, agg='sum'):
    if agg == 'count':
        grp = df.groupby([index, col]).size().reset_index(name=value)
    else:
        grp = df.groupby([index, col])[value].sum().reset_index()
    return (grp
            .pivot(index=index, columns=col, values=value)
            .fillna(0)
            .apply(pd.to_numeric, errors='coerce')
            .fillna(0)
            .reindex(meses_ord))

vol     = safe_pivot(df, 'mes_str', 'bank_id', 'qtd',                agg='count')
valor   = safe_pivot(df, 'mes_str', 'bank_id', 'transactionAmount',   agg='sum')
balance = safe_pivot(df, 'mes_str', 'bank_id', 'balance',             agg='sum')
fluxo   = safe_pivot(df, 'mes_str', 'tipo_fluxo', 'transactionAmount', agg='sum')

BG      = '#0F172A'
CARD    = '#1E293B'
TEXT    = '#F1F5F9'
SUBTEXT = '#94A3B8'
GRID    = '#334155'
COLORS  = ['#3B82F6', '#10B981', '#F59E0B', '#EF4444',
           '#8B5CF6', '#EC4899', '#14B8A6', '#F97316']
C_ENT   = '#10B981'
C_SAI   = '#EF4444'

def fmt_brl(x, _):
    if x >= 1_000_000:
        return 'R${:.1f}M'.format(x/1_000_000)
    if x >= 1_000:
        return 'R${:.0f}K'.format(x/1_000)
    return 'R${:.0f}'.format(x)

def style(ax, title, ylabel):
    ax.set_facecolor(CARD)
    for s in ax.spines.values(): s.set_edgecolor(GRID)
    ax.tick_params(colors=SUBTEXT, labelsize=9)
    ax.grid(axis='y', color=GRID, linewidth=0.5, linestyle='--', alpha=0.7)
    ax.set_title(title, color=TEXT, fontsize=12, fontweight='bold', pad=12)
    ax.set_ylabel(ylabel, color=SUBTEXT, fontsize=9)
    ax.set_xlabel('')

def add_pct_labels(ax, x, values, bottom, total):
    for xi, val, bot, tot in zip(x, values, bottom, total):
        if tot == 0:
            continue
        pct = val / tot * 100
        if pct < 4:
            continue
        ax.text(xi, bot + val / 2, '{:.1f}%'.format(pct),
                ha='center', va='center', fontsize=7, fontweight='bold',
                color='white',
                bbox=dict(boxstyle='round,pad=0.15',
                          facecolor='#00000055', edgecolor='none'))

def plot_stack(ax, pivot, colors, title, ylabel, formatter=None):
    bottom = np.zeros(len(pivot))
    x      = np.arange(len(pivot))
    totals = pivot.sum(axis=1).values.astype(float)
    for i, col in enumerate(pivot.columns):
        vals = pivot[col].values.astype(float)
        ax.bar(x, vals, bottom=bottom,
               color=colors[i % len(colors)],
               edgecolor='none', width=0.6, label=col, alpha=0.92)
        add_pct_labels(ax, x, vals, bottom, totals)
        bottom += vals
    ax.set_xticks(x)
    ax.set_xticklabels(pivot.index, rotation=45, ha='right',
                       fontsize=8, color=SUBTEXT)
    if formatter:
        ax.yaxis.set_major_formatter(mticker.FuncFormatter(formatter))
    ax.legend(fontsize=8, facecolor=CARD, edgecolor=GRID,
              labelcolor=TEXT, loc='upper left', framealpha=0.8, ncol=2)
    style(ax, title, ylabel)

fig, axes = plt.subplots(4, 1, figsize=(14, 22), facecolor=BG)
fig.suptitle('Analise Bancaria - Barras Empilhadas por Mes',
             fontsize=16, fontweight='bold', color=TEXT, y=0.995)
fig.subplots_adjust(hspace=0.65, top=0.97, bottom=0.04, left=0.10, right=0.97)

plot_stack(axes[0], vol,     COLORS,
           '① Volumetria de Transacoes por Mes (stack = Bank ID)',
           'Qtd. Transacoes')

plot_stack(axes[1], valor,   COLORS,
           '② Valor Transacionado por Mes (stack = Bank ID)',
           'Valor (R$)', fmt_brl)

plot_stack(axes[2], balance, COLORS,
           '③ Balance Total por Mes (stack = Bank ID)',
           'Balance (R$)', fmt_brl)

cores_fluxo  = {'entrada': C_ENT, 'saida': C_SAI}
bottom       = np.zeros(len(fluxo))
x            = np.arange(len(fluxo))
totals_fluxo = fluxo.sum(axis=1).values.astype(float)

for col in fluxo.columns:
    vals = fluxo[col].values.astype(float)
    axes[3].bar(x, vals, bottom=bottom,
                color=cores_fluxo.get(col, COLORS[0]),
                edgecolor='none', width=0.6, label=col.capitalize(), alpha=0.92)
    add_pct_labels(axes[3], x, vals, bottom, totals_fluxo)
    bottom += vals

axes[3].set_xticks(x)
axes[3].set_xticklabels(fluxo.index, rotation=45, ha='right',
                        fontsize=8, color=SUBTEXT)
axes[3].yaxis.set_major_formatter(mticker.FuncFormatter(fmt_brl))
axes[3].legend(fontsize=9, facecolor=CARD, edgecolor=GRID,
               labelcolor=TEXT, loc='upper left', framealpha=0.8)
style(axes[3], '④ Entrada vs Saida por Mes (stack = tipo_fluxo)', 'Valor (R$)')

plt.savefig('dashboard_stack.png', dpi=150, bbox_inches='tight', facecolor=BG)
print("Salvo: dashboard_stack.png")
plt.show()

# ─────────────────────────────────────────────────────────────
# BLOCO 4 — CLIENTES EM MULTIPLOS BANCOS (TEXTO DINÂMICO + EIXOS CLAROS)
# ─────────────────────────────────────────────────────────────

bancos_por_cliente = (df.groupby('partieCnpjCpf')['bank_id']
                        .nunique()
                        .reset_index(name='qtd_bancos'))

clientes_multi = bancos_por_cliente[bancos_por_cliente['qtd_bancos'] > 1]['partieCnpjCpf']
print(f"Clientes em mais de 1 banco: {len(clientes_multi)}")

balance_multi = (df[df['partieCnpjCpf'].isin(clientes_multi)]
                   .groupby(['partieCnpjCpf', 'bank_id'])
                   .agg(balance_medio=('balance', 'mean'),
                        balance_total=('balance', 'sum'),
                        qtd_tx=('transactionAmount', 'count'),
                        balance_std=('balance', 'std'),
                        balance_min=('balance', 'min'),
                        balance_max=('balance', 'max'))
                   .reset_index())


balance_geral = (balance_multi.groupby('partieCnpjCpf')['balance_medio']
                              .mean()
                              .sort_values(ascending=False))

top_10_clientes = balance_geral.head(10).index

balance_top10 = balance_multi[balance_multi['partieCnpjCpf'].isin(top_10_clientes)]

pivot_heatmap = (balance_top10.pivot_table(
                    index='partieCnpjCpf', 
                    columns='bank_id',
                    values='balance_medio', 
                    fill_value=0))

pivot_heatmap['total_medio'] = pivot_heatmap.mean(axis=1)
pivot_heatmap = pivot_heatmap.sort_values('total_medio', ascending=False)
pivot_heatmap = pivot_heatmap.drop('total_medio', axis=1)

def mask_id(v):
    s = str(v)
    if len(s) > 8:
        return s[:4] + '...' + s[-4:]
    elif len(s) > 5:
        return s[:3] + '***' + s[-2:]
    else:
        return s[:2] + '***'

labels = [mask_id(c) for c in pivot_heatmap.index]
bank_labels = [f'Banco {b}' for b in pivot_heatmap.columns]

# ── Configurações visuais ─────────────────────────────────
BG_COLOR = '#0F172A' 
CARD_COLOR = '#1E293B' 
TEXT_COLOR = '#F1F5F9' 
SUB_COLOR = '#CBD5E1' 

fig, ax = plt.subplots(figsize=(14, 8), facecolor=BG_COLOR)
ax.set_facecolor(CARD_COLOR)

cmap = 'YlGnBu_r' 
# Alternativas: 'viridis_r', 'plasma_r', 'magma_r'

heatmap = sns.heatmap(
    pivot_heatmap,
    annot=False, 
    cmap=cmap,
    cbar_kws={
        'label': 'Balance Médio (R$)', 
        'shrink': 0.8,
        'aspect': 30,
        'pad': 0.02
    },
    linewidths=1.5,
    linecolor=CARD_COLOR,
    square=False,
    ax=ax
)

norm = plt.Normalize(vmin=pivot_heatmap.min().min(), vmax=pivot_heatmap.max().max())
cmap_obj = plt.cm.YlGnBu_r 

for i in range(len(pivot_heatmap.index)):
    for j in range(len(pivot_heatmap.columns)):
        value = pivot_heatmap.iloc[i, j]
        if value > 0:  
            rgba = cmap_obj(norm(value))
            luminancia = 0.299 * rgba[0] + 0.587 * rgba[1] + 0.114 * rgba[2]
            
            text_color = 'white' if luminancia < 0.5 else 'black'
            
            if value >= 1e6:
                text = f'R${value/1e6:.1f}M'
            elif value >= 1e3:
                text = f'R${value/1e3:.0f}K'
            else:
                text = f'R${value:.0f}'
            
            ax.text(j + 0.5, i + 0.5, text,
                   ha='center', va='center',
                   color=text_color,
                   fontsize=10,
                   weight='bold')

cbar = heatmap.collections[0].colorbar
cbar.set_label('Balance Médio (R$)', color=TEXT_COLOR, fontsize=10, weight='bold')
cbar.ax.yaxis.set_tick_params(color=TEXT_COLOR)
plt.setp(plt.getp(cbar.ax.axes, 'yticklabels'), color=TEXT_COLOR)

ax.set_xticklabels(bank_labels, rotation=45, ha='right', fontsize=10, color=TEXT_COLOR, weight='bold')
ax.set_yticklabels(labels, rotation=0, fontsize=10, color=TEXT_COLOR, weight='bold')

ax.set_xlabel('Instituições Bancárias', color=TEXT_COLOR, fontsize=12, weight='bold')
ax.set_ylabel('Clientes (ID Mascarado)', color=TEXT_COLOR, fontsize=12, weight='bold')

title_text = f'Top 10 Clientes Multi-Banco - Heatmap de Balance Médio\n'
title_text += f'Total de clientes com múltiplos bancos: {len(clientes_multi)}'
ax.set_title(title_text, color=TEXT_COLOR, fontsize=14, weight='bold', pad=20)

for col_idx, bank in enumerate(pivot_heatmap.columns):
    max_val = pivot_heatmap[bank].max()
    if max_val > 0:
        max_idx = pivot_heatmap[bank].idxmax()
        row_idx = list(pivot_heatmap.index).index(max_idx)
        # Adicionar um retângulo destacando a célula máxima
        rect = Rectangle((col_idx, row_idx), 1, 1, 
                        fill=False, edgecolor='gold', linewidth=3)
        ax.add_patch(rect)


plt.tight_layout()

plt.savefig('heatmap_clientes_multibanco_top10.png', 
            dpi=200, 
            bbox_inches='tight', 
            facecolor=BG_COLOR,
            edgecolor='none')

print("✅ Heatmap salvo: heatmap_clientes_multibanco_top10.png")
plt.show()

# ─────────────────────────────────────────────────────────────
# GERAR EXCEL COMPLETO COM ANÁLISE DOS CLIENTES MULTI-BANCO
# ─────────────────────────────────────────────────────────────

print("\n" + "="*60)
print("GERANDO EXCEL COM ANÁLISE COMPLETA...")
print("="*60)

# Criar um ExcelWriter com múltiplas abas
output_file = f'analise_clientes_multibanco_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'

with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
    
    # ABA 1: Top 10 Clientes - Matriz de Balance Médio
    df_heatmap = pivot_heatmap.copy()
    df_heatmap.index = [mask_id(idx) for idx in df_heatmap.index]
    df_heatmap.columns = [f'Banco_{col}' for col in df_heatmap.columns]
    df_heatmap['Balance_Medio_Geral'] = df_heatmap.mean(axis=1)
    df_heatmap['Num_Bancos'] = (df_heatmap > 0).sum(axis=1)
    df_heatmap.to_excel(writer, sheet_name='Top10_Matriz_Balance', index=True)
    
    # ABA 2: Detalhes completos dos clientes multi-banco
    df_detalhes = balance_multi.copy()
    df_detalhes['cliente_mascarado'] = df_detalhes['partieCnpjCpf'].apply(mask_id)
    
    # Adicionar métricas agregadas por cliente
    metricas_cliente = balance_multi.groupby('partieCnpjCpf').agg({
        'balance_medio': ['mean', 'std', 'min', 'max'],
        'balance_total': 'sum',
        'qtd_tx': 'sum',
        'bank_id': 'nunique'
    }).round(2)
    
    metricas_cliente.columns = ['balance_medio_global', 'balance_std', 
                                'balance_min', 'balance_max', 
                                'balance_total_global', 'total_transacoes',
                                'num_bancos']
    metricas_cliente['cliente_mascarado'] = metricas_cliente.index.map(mask_id)
    metricas_cliente = metricas_cliente.reset_index()
    
    metricas_cliente.to_excel(writer, sheet_name='Metricas_Agregadas_Cliente', index=False)
    
    # ABA 3: Análise por Banco
    analise_banco = balance_multi.groupby('bank_id').agg({
        'balance_medio': ['mean', 'median', 'std'],
        'balance_total': 'sum',
        'partieCnpjCpf': 'nunique',
        'qtd_tx': 'sum'
    }).round(2)
    
    analise_banco.columns = ['balance_medio_banco', 'balance_mediano_banco',
                            'balance_std_banco', 'balance_total_banco',
                            'clientes_unicos', 'total_transacoes_banco']
    analise_banco = analise_banco.reset_index()
    analise_banco.to_excel(writer, sheet_name='Analise_por_Banco', index=False)
    
    # ABA 4: Distribuição de clientes por número de bancos
    dist_bancos = balance_multi.groupby('partieCnpjCpf')['bank_id'].nunique().value_counts().sort_index()
    df_dist = pd.DataFrame({
        'Num_Bancos': dist_bancos.index,
        'Quantidade_Clientes': dist_bancos.values,
        'Percentual': (dist_bancos.values / len(clientes_multi) * 100).round(2)
    })
    df_dist.to_excel(writer, sheet_name='Distribuicao_Bancos', index=False)
    
    # ABA 5: Top 10 - Análise detalhada por banco
    top10_detalhado = balance_top10.copy()
    top10_detalhado['cliente_mascarado'] = top10_detalhado['partieCnpjCpf'].apply(mask_id)
    top10_detalhado = top10_detalhado.sort_values(['partieCnpjCpf', 'bank_id'])
    top10_detalhado.to_excel(writer, sheet_name='Top10_Detalhado', index=False)
    
    # ABA 6: Resumo estatístico
    resumo = pd.DataFrame({
        'Métrica': [
            'Total de clientes multi-banco',
            'Média de bancos por cliente',
            'Mediana de bancos por cliente',
            'Máximo de bancos por cliente',
            'Balance médio global (R$)',
            'Balance total global (R$)',
            'Total de transações',
            'Banco com maior balance médio',
            'Banco com maior número de clientes'
        ],
        'Valor': [
            len(clientes_multi),
            round(balance_multi.groupby('partieCnpjCpf').size().mean(), 2),
            balance_multi.groupby('partieCnpjCpf').size().median(),
            balance_multi.groupby('partieCnpjCpf').size().max(),
            f"R$ {balance_multi['balance_medio'].mean():,.2f}",
            f"R$ {balance_multi['balance_total'].sum():,.2f}",
            f"{balance_multi['qtd_tx'].sum():,}",
            f"Banco {balance_multi.groupby('bank_id')['balance_medio'].mean().idxmax()}",
            f"Banco {balance_multi.groupby('bank_id')['partieCnpjCpf'].nunique().idxmax()}"
        ]
    })
    resumo.to_excel(writer, sheet_name='Resumo_Geral', index=False)

print(f"\n✅ Excel gerado com sucesso: {output_file}")

# ─────────────────────────────────────────────────────────────
# EXIBIR ANÁLISE NO CONSOLE
# ─────────────────────────────────────────────────────────────

print("\n" + "="*60)
print("ANÁLISE DOS TOP 10 CLIENTES MULTI-BANCO")
print("="*60)

for idx, cliente in enumerate(pivot_heatmap.index):
    cliente_masked = mask_id(cliente)
    print(f"\n{idx+1}. Cliente: {cliente_masked}")
    print(f"   📊 Balance médio geral: R$ {pivot_heatmap.loc[cliente].mean():,.2f}")
    print(f"   🏦 Bancos utilizados: {(pivot_heatmap.loc[cliente] > 0).sum()}")
    
    # Banco com maior balance
    if (pivot_heatmap.loc[cliente] > 0).any():
        banco_max = pivot_heatmap.loc[cliente].idxmax()
        valor_max = pivot_heatmap.loc[cliente].max()
        print(f"   ⭐ Banco com maior balance: Banco {banco_max} (R$ {valor_max:,.2f})")
    
    # Mostrar distribuição entre bancos
    banks_used = pivot_heatmap.loc[cliente][pivot_heatmap.loc[cliente] > 0]
    if len(banks_used) > 1:
        diff_percent = ((banks_used.max() - banks_used.min()) / banks_used.max()) * 100
        print(f"   📈 Diferença entre maior e menor balance: {diff_percent:.1f}%")
        
        # Identificar se é balance concentrado ou distribuído
        if diff_percent < 20:
            print(f"   💡 Perfil: Balance bem distribuído entre os bancos")
        elif diff_percent < 50:
            print(f"   💡 Perfil: Balance moderadamente concentrado")
        else:
            print(f"   💡 Perfil: Balance altamente concentrado em um banco")

# Estatísticas gerais
print("\n" + "="*60)
print("ESTATÍSTICAS GERAIS")
print("="*60)
print(f"📊 Total de clientes multi-banco: {len(clientes_multi):,}")
print(f"🏦 Média de bancos por cliente: {balance_multi.groupby('partieCnpjCpf').size().mean():.2f}")
print(f"🔢 Cliente com maior número de bancos: {balance_multi.groupby('partieCnpjCpf').size().max()}")
print(f"💰 Balance médio entre todos clientes: R$ {balance_multi['balance_medio'].mean():,.2f}")
print(f"💵 Balance total acumulado: R$ {balance_multi['balance_total'].sum():,.2f}")

print("\n" + "="*60)
print("✅ ANÁLISE CONCLUÍDA!")
print("="*60)
