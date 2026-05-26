import os
import re

directories = ['src', 'notebooks']
patterns = [
    (re.compile(r'hf_[A-Za-z0-9]{34}'), 'hf_REDACTED_TOKEN'),
    (re.compile(r'gsk_[A-Za-z0-9]{52}'), 'gsk_REDACTED_KEY')
]

for d in directories:
    for root, dirs, files in os.walk(d):
        for f in files:
            if f.endswith('.py') or f.endswith('.ipynb'):
                path = os.path.join(root, f)
                with open(path, 'r', encoding='utf-8') as file:
                    content = file.read()
                
                original_content = content
                for pattern, replacement in patterns:
                    content = pattern.sub(replacement, content)
                
                if content != original_content:
                    with open(path, 'w', encoding='utf-8') as file:
                        file.write(content)
                    print(f"Redacted secrets in {path}")
