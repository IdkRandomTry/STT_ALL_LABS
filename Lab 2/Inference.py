import csv
from tqdm import tqdm
from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
import sys

# Increase the CSV field size limit to handle large diffs
csv.field_size_limit(sys.maxsize)

def get_llm_inference(msg, diff, tokenizer, model):
    try:
        prompt = f"{msg}"
        inputs = tokenizer(prompt, return_tensors="pt", truncation=True)
        outputs = model.generate(input_ids=inputs.input_ids, max_length=50)
        predicted_text_fix = tokenizer.decode(outputs[0], skip_special_tokens=True)

        prompt = f"{diff}"
        inputs = tokenizer(prompt, return_tensors="pt", truncation=True)
        outputs = model.generate(input_ids=inputs.input_ids, max_length=50)
        predicted_text_rectified = tokenizer.decode(outputs[0], skip_special_tokens=True)
        
        return predicted_text_fix, predicted_text_rectified

    except Exception as e:
        return f"LLM Inference Error: {e}"

# --- MAIN INFERENCE SCRIPT ---
def run_llm_inference(input_csv_path, output_csv_path, tokenizer, model):
    print("Starting LLM inference...")

    fields = [
        "Hash", "Message", "Filename", "Source Code (before)", 
        "Source Code (current)", "Diff", "LLM Inference (fix type)", "Rectified Message"
    ]

    with open(input_csv_path, 'r', encoding='utf-8') as infile, \
         open(output_csv_path, 'w', newline='', encoding='utf-8') as outfile:
        
        reader = csv.DictReader(infile)
        writer = csv.DictWriter(outfile, fieldnames=fields)
        writer.writeheader()

        # Get the total number of rows for the progress bar
        total_rows = sum(1 for row in csv.reader(open(input_csv_path, 'r', encoding='utf-8'))) - 1

        # i = 0
        # Iterate through each row in the input CSV with a progress bar
        for row in tqdm(reader, total=total_rows, desc="Performing LLM Inference"):
            # if i >= 5:
            #     break
            # i += 1
            message = row["Message"]
            diff = row["Diff"]
            
            # Perform LLM inference
            llm_inference, rectified = get_llm_inference(message, diff, tokenizer, model)
            
            # Update the row dictionary with the new information
            row["LLM Inference (fix type)"] = llm_inference
            row["Rectified Message"] = rectified

            # Write the updated row to the output CSV
            writer.writerow(row)

    print("LLM inference complete.")

if __name__ == "__main__":
    # --- MODEL LOADING ---
    model_name = "mamiksik/CommitPredictorT5"
    print(f"Loading model '{model_name}'...")
    try:
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        model = AutoModelForSeq2SeqLM.from_pretrained(model_name)
        print("Model loaded successfully.")
    except Exception as e:
        print(f"Failed to load the model: {e}")
        exit()

    # --- IMPORTANT ---
    # The input CSV is the output of the first script
    input_csv = 'Commit rectifier/manim_bug_fix_commits_with_diff.csv'
    output_csv = 'Commit rectifier/manim_bug_fix_commits_with_llm_inference.csv'

    run_llm_inference(input_csv, output_csv, tokenizer, model)
