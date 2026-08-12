import os
import sys

# Set UTF-8 encoding for output
sys.stdout.reconfigure(encoding='utf-8')

skill_dir = os.path.dirname(os.path.abspath(__file__))
files = os.listdir(skill_dir)

for f in files:
    if f.endswith('.md') and '整合' in f:
        filepath = os.path.join(skill_dir, f)
        with open(filepath, 'r', encoding='utf-8') as file:
            content = file.read()
            print(f"=== {f} ===")
            print(content[:5000])
            print("\n...")
