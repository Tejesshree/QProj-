# qmlroot/qml/benchmark/benchmark_suite.py
import pandas as pd, os
from datetime import datetime
from qmlroot.qml.benchmark.experiment_runner import run_experiment, log
from qmlroot.qml.benchmark.plot_benchmark_utils import plot_summary_bars, plot_heatmap

# === Configurable Inputs ===
datasets = ["xor", "iris"]
feature_maps = ["zz_feature_map", "ry_feature_map"]
ansatzes = ["real_amp_ansatz", "hea_ansatz"]
layers_list = [1, 2, 3]
epochs = 20

# === Output folder setup ===
RESULT_DIR = "qmlroot/qml/benchmark/results"
os.makedirs(RESULT_DIR, exist_ok=True)
timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
csv_file = os.path.join(RESULT_DIR, f"benchmark_results_{timestamp}.csv")

# === Run all combinations ===
results = []
for ds in datasets:
    for fm in feature_maps:
        for ans in ansatzes:
            for L in layers_list:
                res = run_experiment(fm, ans, L, dataset_name=ds, epochs=epochs)
                results.append(res)

# === Save summary ===
df = pd.DataFrame(results)
df.to_csv(csv_file, index=False)
log(f"\n✅ All experiments complete! Results saved to {csv_file}")

# === Global summary plots ===
plot_summary_bars(df, metric="accuracy", title="Accuracy Comparison", filename="accuracy_summary.png")
plot_heatmap(df, x="fm", y="ansatz", value="accuracy", filename="accuracy_heatmap.png")
plot_summary_bars(df, metric="total_time", title="Simulation Time Comparison", filename="runtime_summary.png")

log("✅ Plots saved to /plots/summaries/")
print(df)
