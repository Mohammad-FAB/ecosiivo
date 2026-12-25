#!/usr/bin/env python3
"""Check a complete static website before it leaves GitHub."""
import re
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

root = Path(sys.argv[1] if len(sys.argv) > 1 else 'website').resolve()
required = ('index.html', 'services.html', 'pricing.html', 'contact.html',
            'service-rental.html', 'content.js', 'page-fragments.js', 'content.css')
for name in required:
    if not (root / name).is_file():
        raise SystemExit('Missing website file: ' + name)
errors=[]
class Check(HTMLParser):
    def __init__(self, path):
        super().__init__();self.path=path;self.ids=set()
    def handle_starttag(self, tag, attrs):
        attrs=dict(attrs)
        if attrs.get('id'):
            if attrs['id'] in self.ids:
                errors.append(str(self.path.relative_to(root))+': duplicate id '+attrs['id'])
            self.ids.add(attrs['id'])
        for key in ('href','src'):
            value=attrs.get(key,'');parts=urlsplit(value)
            if not value or parts.scheme or parts.netloc or not parts.path:
                continue
            path=(root / unquote(parts.path).lstrip('/')) if value.startswith('/') else (self.path.parent / unquote(parts.path))
            if not path.is_file() and not (path/'index.html').is_file():
                errors.append(str(self.path.relative_to(root))+': missing '+parts.path)
for path in root.rglob('*'):
    if path.is_symlink():errors.append('Symlink not permitted: '+str(path))
    if path.name.startswith('.') or path.suffix in ('.pem','.key','.p12'):
        errors.append('Private/hidden files are not permitted in website/: '+str(path.relative_to(root)))
    if path.suffix == '.html':
        text=path.read_text();Check(path).feed(text)
        for code in re.findall(r'<script(?:\s[^>]*)?>(.*?)</script>',text,re.S):
            if not code.strip():continue
            with tempfile.NamedTemporaryFile(suffix='.js',mode='w') as script:
                script.write(code);script.flush()
                subprocess.run(['node','--check',script.name],check=True)
    if path.suffix == '.js':
        subprocess.run(['node','--check',str(path)],check=True)
if errors:raise SystemExit('\n'.join(errors))
print('Static page links, asset references and JavaScript syntax passed.')
