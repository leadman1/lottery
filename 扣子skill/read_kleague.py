import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

skill_dir = os.path.dirname(os.path.abspath(__file__))

# Read the integration framework file
target_file = None
for f in os.listdir(skill_dir):
    if f.endswith('.md') and 'v1.0' in f:
        target_file = f
        break

if target_file:
    filepath = os.path.join(skill_dir, target_file)
    with open(filepath, 'r', encoding='utf-8') as file:
        content = file.read()
        print(f"=== {target_file} ===")
        print(content[:8000])
        print("\n[...]")
