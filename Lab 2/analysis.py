import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

# Load CSV
df = pd.read_csv("Commit rectifier/manim_bug_fix_commits_with_llm_inference.csv")

def compute_similarity(messages, diffs):
    texts = messages + diffs
    vectorizer = TfidfVectorizer(stop_words="english")
    tfidf = vectorizer.fit_transform(texts)

    sims = []
    for i in range(len(messages)):
        msg_vec = tfidf[i]
        diff_vec = tfidf[len(messages) + i]
        sim = cosine_similarity(msg_vec, diff_vec)[0,0]
        sims.append(sim)
    return np.array(sims)

# Developer commit messages
df["sim_dev"] = compute_similarity(df["Message"].astype(str).tolist(),
                                   df["Diff"].astype(str).tolist())

# LLM commit messages
df["sim_llm"] = compute_similarity(df["LLM Inference (fix type)"].astype(str).tolist(),
                                   df["Diff"].astype(str).tolist())

# Rectifier messages (if present)
if "Rectified Message" in df.columns:
    df["sim_rect"] = compute_similarity(df["Rectified Message"].astype(str).tolist(),
                                        df["Diff"].astype(str).tolist())
else:
    df["sim_rect"] = np.nan

# Precision threshold
THRESHOLD = 0.2  # lower than embeddings because TF-IDF sims are smaller

# RQ1: Developer hit rate
rq1 = (df["sim_dev"] > THRESHOLD).mean()

# RQ2: LLM hit rate
rq2 = (df["sim_llm"] > THRESHOLD).mean()

# RQ3: Rectifier usefulness (better than dev or LLM)
if "Rectified Message" in df.columns:
    rect_useful = (df["sim_rect"] > df["sim_llm"]) | (df["sim_rect"] > df["sim_dev"])
    rq3 = rect_useful.mean()
else:
    rq3 = None

print("RQ1 (Developer hit rate):", rq1)
print("RQ2 (LLM hit rate):", rq2)
print("RQ3 (Rectifier improvement rate):", rq3)

import matplotlib.pyplot as plt

def plot_hit_rates(rq1, rq2, rq3, filename="hit_rates.png"):
    labels = ["Developer (RQ1)", "LLM (RQ2)", "Rectifier (RQ3)"]
    values = [rq1, rq2, rq3]

    plt.figure(figsize=(7,5))
    bars = plt.bar(labels, values, color=["#4CAF50", "#2196F3", "#FF9800"], alpha=0.8)

    # Add percentages on top of bars
    for bar, val in zip(bars, values):
        plt.text(bar.get_x() + bar.get_width()/2, 
                 bar.get_height() + 0.01, 
                 f"{val:.2%}", 
                 ha="center", va="bottom", fontsize=10, fontweight="bold")

    plt.ylabel("Hit Rate")
    plt.title("Commit Message Precision Evaluation")
    plt.ylim(0, 1)  # hit rates are fractions
    plt.grid(axis="y", linestyle="--", alpha=0.6)

    # Save figure
    plt.tight_layout()
    plt.savefig(filename, dpi=300)
    plt.close()  # close so it doesn't re-display in notebooks

    print(f"Plot saved as {filename}")

# Example call
plot_hit_rates(rq1, rq2, rq3, filename="hit_rates.png")
