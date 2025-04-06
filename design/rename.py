import pathlib

dataset_dir = ""

def renameFile(path):
    for file_path in pathlib.Path(path).rglob("*.avi"):
        file_clean = file_path.name.replace(" ", "_")  # Replace spaces with underscores
        
        # Rename the file
        new_name = f"{file_clean}"
        new_path = file_path.parent / new_name
        
        print(f"Renaming: {file_path} -> {new_path}")
        file_path.rename(new_path)

renameFile(dataset_dir)
