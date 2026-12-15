"""
Builds deploy.zip for Azure App Service from this project folder.
Leaves out things that must NOT be uploaded: the venv, caches, git history
and config/.env (passwords go into Azure App Settings instead).

Run from the project folder:  python make_deploy_zip.py
"""
import os
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
SKIP_DIRS = {'venv', '.venv', 'env', '__pycache__', '.git', '.vscode', 'node_modules'}
SKIP_FILES = {'.env', 'deploy.zip', 'firebase-service-account.json'}

count = 0
with zipfile.ZipFile(os.path.join(ROOT, 'deploy.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
    for folder, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            if name in SKIP_FILES or name.endswith('.pyc'):
                continue
            path = os.path.join(folder, name)
            z.write(path, os.path.relpath(path, ROOT))
            count += 1

size = os.path.getsize(os.path.join(ROOT, 'deploy.zip')) / 1e6
print(f"deploy.zip created: {count} files, {size:.1f} MB")
for must in ('requirements.txt', 'backend/app.py', 'ml_model/model/compatibility_model.pkl'):
    print(('  ok      ' if os.path.exists(os.path.join(ROOT, must)) else '  MISSING ') + must)
