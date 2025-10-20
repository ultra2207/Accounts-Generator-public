import os
import glob
import sys
sys.path.insert(0, r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator")

from utils.logger import get_custom_logger

logger = get_custom_logger()

def count_lines_in_python_files(directory=r"C:\Users\Sivasai\Documents\GitHub\Accounts-Generator"):
    total_lines = 0
    # Use glob to get all .py files in the specified directory
    python_files = glob.glob(os.path.join(directory, "*.py"))
    
    # Loop through each Python file
    for file_path in python_files:
        with open(file_path, 'r') as file:
            # Count the lines in the file
            lines = file.readlines()
            total_lines += len(lines)
    
    logger.info(f"Total number of lines in Python files: {total_lines}")

# Run the function with the specified directory
count_lines_in_python_files()
