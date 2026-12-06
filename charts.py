from datetime import date

from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator, StrMethodFormatter

INK = '#202b36'
BLUE = '#23637e'
ORANGE = '#b36e30'


def make_grid():
    fig = Figure(figsize=(10.5, 5.6), layout='constrained', facecolor='#ffffff')
    axes = fig.subplots(2, 2).flat
    for ax in axes:
        ax.set_axisbelow(True)
        ax.grid(axis='y', color='#e6eaef')
        ax.yaxis.set_major_locator(MaxNLocator(nbins=6, integer=True))
        ax.yaxis.set_major_formatter(StrMethodFormatter('{x:,.0f}'))
        ax.tick_params(axis='both', length=0, pad=5, labelsize=9, colors=INK)
        for side in ('top', 'left', 'right'):
            ax.spines[side].set_visible(False)
        ax.spines['bottom'].set_color('#cbd3dd')
    return fig, axes


def plot_series(ax, title, labels, values, units='', *, colour=BLUE):
    indices = range(len(labels))
    ax.plot(indices, values, color=colour, linewidth=1.8, marker='o', markersize=3)
    ticks = range(0, len(labels), max(1, len(labels) // 6))
    ax.set_xticks(ticks, [labels[index] for index in ticks])
    ax.set_ylim(bottom=0)
    ax.set_title(title, loc='left', fontsize=12, color=INK)
    if units:
        ax.set_ylabel(units, fontsize=9, color=INK)


def plot_kiosks(path, monthly):
    fig, axes = make_grid()
    labels = [date.fromisoformat(row['month']).strftime('%b') for row in monthly]
    plot_series(axes[0], 'Donation value', labels, [row['total_minor'] / 100_000 for row in monthly], 'RUB thousands')
    plot_series(axes[1], 'Donation count', labels, [row['donation_count'] for row in monthly])
    plot_series(axes[2], 'Donations per 1,000 kiosk orders', labels, [row['donations_per_1000_orders'] for row in monthly])
    plot_series(axes[3], 'Average donation', labels, [row['average_minor'] / 100 for row in monthly], 'RUB')
    fig.savefig(path, dpi=155)


def plot_roundups(path, weekly):
    fig, axes = make_grid()
    labels = [date.fromisoformat(row['week_start']).strftime('%d %b') for row in weekly]
    plot_series(axes[0], 'Donation value', labels, [row['total_minor'] / 100_000 for row in weekly], 'RUB thousands')
    plot_series(axes[1], 'Donation count', labels, [row['donation_count'] for row in weekly])
    plot_series(axes[2], 'First and repeat donations', labels, [row['first_donations'] for row in weekly])
    axes[2].lines[0].set_label('First')
    axes[2].plot([row['repeat_donations'] for row in weekly], color=ORANGE, linewidth=1.8, label='Repeat')
    axes[2].set_ylim(0, 1.1 * max(max(row['first_donations'], row['repeat_donations']) for row in weekly))
    axes[2].legend(loc='upper left', frameon=False, fontsize=9)
    plot_series(axes[3], 'Average round-up', labels, [row['average_minor'] / 100 for row in weekly], 'RUB')
    fig.savefig(path, dpi=155)
