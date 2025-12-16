# qmlroot/qml/benchmark/plot_benchmark_utils.py
import seaborn as sns, matplotlib.pyplot as plt, os

PLOT_DIR = "qmlroot/qml/benchmark/plots/summaries"
os.makedirs(PLOT_DIR, exist_ok=True)

def plot_summary_bars(df, metric="accuracy", title="Benchmark Comparison", filename=None):
    plt.figure(figsize=(8,4))
    sns.barplot(data=df, x="fm", y=metric, hue="ansatz", ci=None)
    plt.title(title)
    plt.xticks(rotation=25)
    plt.tight_layout()
    if filename:
        plt.savefig(os.path.join(PLOT_DIR, filename), dpi=300)
        plt.close()
    else:
        plt.show()

def plot_heatmap(df, x="fm", y="ansatz", value="accuracy", title="Accuracy Heatmap", filename=None):
    pivot = df.pivot_table(index=y, columns=x, values=value)
    plt.figure(figsize=(6,4))
    sns.heatmap(pivot, annot=True, cmap="coolwarm", fmt=".2f")
    plt.title(title)
    if filename:
        plt.savefig(os.path.join(PLOT_DIR, filename), dpi=300)
        plt.close()
    else:
        plt.show()
