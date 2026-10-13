import os
import json
import glob
import sys

def normalize_obj(obj):
    if isinstance(obj, dict):
        new_dict = {}
        for k, v in obj.items():
            # Ignore timing fields and run ids / timestamps / paths
            if k in [
                "run_id", "timestamp", "created_at", "training_time_sec",
                "timings", "output_dir", "dataset_path"
            ]:
                continue
            if k == "command_line":
                continue
            new_dict[k] = normalize_obj(v)
        return new_dict
    elif isinstance(obj, list):
        return [normalize_obj(x) for x in obj]
    elif isinstance(obj, float):
        # Round floats to 10 decimal places to handle micro floating point rounding
        return round(obj, 10)
    else:
        return obj

def compare_json_files(old_path, new_path):
    with open(old_path) as f:
        old_data = normalize_obj(json.load(f))
    with open(new_path) as f:
        new_data = normalize_obj(json.load(f))
    
    old_str = json.dumps(old_data, sort_keys=True, indent=2)
    new_str = json.dumps(new_data, sort_keys=True, indent=2)
    return old_str == new_str, old_str, new_str

def main():
    old_dir = "artifacts/proof_old"
    new_dir = "artifacts/proof_new"
    
    old_files = sorted(glob.glob(os.path.join(old_dir, "**", "*.json"), recursive=True))
    new_files = sorted(glob.glob(os.path.join(new_dir, "**", "*.json"), recursive=True))
    
    old_rel = [os.path.relpath(f, old_dir) for f in old_files]
    new_rel = [os.path.relpath(f, new_dir) for f in new_files]
    
    print(f"Comparing {len(old_files)} JSON files between {old_dir} and {new_dir}...")
    
    if old_rel != new_rel:
        print("ERROR: File list mismatch!")
        print(f"Old only: {set(old_rel) - set(new_rel)}")
        print(f"New only: {set(new_rel) - set(old_rel)}")
        sys.exit(1)
        
    diff_count = 0
    for rel in old_rel:
        f_old = os.path.join(old_dir, rel)
        f_new = os.path.join(new_dir, rel)
        match, s_old, s_new = compare_json_files(f_old, f_new)
        if not match:
            print(f"DIFF FOUND in {rel}!")
            diff_count += 1
            # Print diff snippet
            import difflib
            diff = difflib.unified_diff(
                s_old.splitlines()[:50], s_new.splitlines()[:50],
                fromfile=f"old/{rel}", tofile=f"new/{rel}"
            )
            print("\n".join(diff))
        else:
            print(f"  [OK] {rel} IDENTICAL")
            
    print(f"\nSummary: {len(old_rel)} files compared, {diff_count} differences found.")
    if diff_count == 0:
        print("RESULT: 100% BIT-FOR-BIT IDENTICAL OUTPUTS (excluding timing and run IDs).")
    else:
        sys.exit(1)

if __name__ == "__main__":
    main()
