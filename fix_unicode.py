    """
Script to replace Unicode emoji characters with ASCII text
"""

import re

# Read the file
with open('parties_automation.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace emojis with ASCII text
replacements = {
    '✅': '[OK]',
    '❌': '[ERROR]',
    '⚠️': '[WARNING]',
    '📋': '[INFO]',
    '🔄': '[REFRESH]',
    '📝': '[NOTE]',
    '⏭️': '[SKIP]',
    '⭕': '[CIRCLE]',
}

for emoji, text in replacements.items():
    content = content.replace(emoji, text)

# Write back
with open('parties_automation.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Replaced Unicode emojis with ASCII text in parties_automation.py")
