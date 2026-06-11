import os

DATASET_DIR = r"C:\Users\Sary\Desktop\dataset"

def rename_files():
    if not os.path.exists(DATASET_DIR):
        print(f"Directory {DATASET_DIR} does not exist.")
        return
        
    files = os.listdir(DATASET_DIR)
    renamed_count = 0
    errors_count = 0
    
    print("Starting file renaming operations...")
    for filename in files:
        filepath = os.path.join(DATASET_DIR, filename)
        if not os.path.isfile(filepath):
            continue
            
        # Split extension
        base, ext = os.path.splitext(filename)
        
        # Trim trailing whitespace from the base name
        new_base = base.rstrip()
        
        # Replace [ and ] with _
        new_base = new_base.replace('[', '_').replace(']', '_')
        
        new_filename = new_base + ext
        
        if new_filename != filename:
            new_filepath = os.path.join(DATASET_DIR, new_filename)
            if os.path.exists(new_filepath):
                print(f"Conflict: Destination already exists. Cannot rename '{filename}' to '{new_filename}'.")
                errors_count += 1
                continue
                
            try:
                os.rename(filepath, new_filepath)
                print(f"SUCCESS: '{filename}' -> '{new_filename}'")
                renamed_count += 1
            except Exception as e:
                print(f"ERROR: Failed to rename '{filename}' to '{new_filename}': {e}")
                errors_count += 1
                
    print(f"\nDone! Renamed {renamed_count} files. Encountered {errors_count} issues.")

if __name__ == '__main__':
    rename_files()
