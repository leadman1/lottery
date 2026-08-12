import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

skill_dir = os.path.dirname(os.path.abspath(__file__))
files = os.listdir(skill_dir)

print("All files:")
for f in files:
    print(f"  - {f} (contains '整合': {'整合' in f})")

print("\nMD files:")
for f in files:
    if f.endswith('.md'):
        print(f"  - {f}")
