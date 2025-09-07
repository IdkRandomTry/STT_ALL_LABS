import pandas as pd
import numpy as np
import torch
from transformers import AutoTokenizer, AutoModel
from radon.metrics import mi_visit
from radon.complexity import cc_visit
from radon.raw import analyze
import sacrebleu
from sklearn.metrics.pairwise import cosine_similarity
import traceback

# ===============================
# CONFIG
# ===============================
INPUT_FILE = "Diff Analysis/manim_bug_fix_commits_with_llm_inference copy.csv"
OUTPUT_FILE = "lab3_dataset.csv"
SEMANTIC_THRESHOLD = 0.80
TOKEN_THRESHOLD = 0.75

# ===============================
# LOAD DATA
# ===============================
df = pd.read_csv(INPUT_FILE)

# ===============================
# SETUP MODELS
# ===============================
device = "cuda" if torch.cuda.is_available() else "cpu"
tokenizer = AutoTokenizer.from_pretrained("microsoft/codebert-base")
model = AutoModel.from_pretrained("microsoft/codebert-base").to(device)

def get_embedding(text):
    try:
        inputs = tokenizer(text, return_tensors="pt", truncation=True, max_length=512).to(device)
        with torch.no_grad():
            outputs = model(**inputs)
        return outputs.last_hidden_state.mean(dim=1).cpu().numpy().flatten()
    except Exception as e:
        print(f"[!] CodeBERT embedding failed:\n{text[:100]}...\n{traceback.format_exc()}")
        return np.zeros((768,))

def compute_metrics(code: str):
    """Compute MI, CC, LOC using radon."""
    if not isinstance(code, str) or code.strip() == "":
        return 0.0, 0, 0
    try:
        mi_val = mi_visit(code, True)
        if mi_val is None:
            mi_val = 0.0
    except Exception:
        print(f"[!] MI computation failed:\n{code[:100]}...\n{traceback.format_exc()}")
        mi_val = 0.0

    try:
        cc_blocks = cc_visit(code)
        cc_val = sum([b.complexity for b in cc_blocks]) if cc_blocks else 0
    except Exception:
        print(f"[!] CC computation failed:\n{code[:100]}...\n{traceback.format_exc()}")
        cc_val = 0

    try:
        loc_val = analyze(code).loc
    except Exception:
        print(f"[!] LOC computation failed:\n{code[:100]}...\n{traceback.format_exc()}")
        loc_val = 0

    return mi_val, cc_val, loc_val

# ===============================
# MAIN LOOP
# ===============================
results = []

for idx, row in df.iterrows():
    before_code = str(row.get("SourceCode_Before", "")).strip()
    after_code = str(row.get("SourceCode_Current", "")).strip()

    # --- Structural metrics ---
    mi_b, cc_b, loc_b = compute_metrics(before_code)
    mi_a, cc_a, loc_a = compute_metrics(after_code)

    mi_change = mi_a - mi_b
    cc_change = cc_a - cc_b
    loc_change = loc_a - loc_b

    # --- Semantic similarity ---
    try:
        emb_before = get_embedding(before_code)
        emb_after = get_embedding(after_code)
        semantic_sim = float(cosine_similarity([emb_before], [emb_after])[0][0])
    except Exception:
        print(f"[!] Semantic similarity failed at row {idx}:\n{traceback.format_exc()}")
        semantic_sim = 0.0

    # --- Token similarity (BLEU) ---
    try:
        bleu = sacrebleu.corpus_bleu([after_code], [[before_code]])
        token_sim = bleu.score / 100.0
    except Exception:
        print(f"[!] BLEU computation failed at row {idx}:\n{traceback.format_exc()}")
        token_sim = 0.0

    # --- Classifications ---
    semantic_class = "Minor" if semantic_sim >= SEMANTIC_THRESHOLD else "Major"
    token_class = "Minor" if token_sim >= TOKEN_THRESHOLD else "Major"
    classes_agree = "YES" if semantic_class == token_class else "NO"

    # --- Collect results ---
    results.append({
        **row.to_dict(),
        "MI_Before": mi_b, "MI_After": mi_a, "MI_Change": mi_change,
        "CC_Before": cc_b, "CC_After": cc_a, "CC_Change": cc_change,
        "LOC_Before": loc_b, "LOC_After": loc_a, "LOC_Change": loc_change,
        "Semantic_Similarity": semantic_sim,
        "Token_Similarity": token_sim,
        "Semantic_Class": semantic_class,
        "Token_Class": token_class,
        "Classes_Agree": classes_agree
    })

# ===============================
# SAVE RESULTS
# ===============================
df_out = pd.DataFrame(results)
df_out.to_csv(OUTPUT_FILE, index=False)
print(f"[✓] Extended dataset saved to {OUTPUT_FILE}")
