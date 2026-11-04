"""Read-only compatibility/packaging verification inside a candidate image."""
import hashlib
import importlib.metadata as metadata
import json
import pathlib
import ssl
import sys

import numpy
import pandas
import pyarrow
import shap
import sklearn
from packaging.requirements import Requirement
from packaging.version import Version

from api.knowledge import DOCUMENTS, answer_repository_question


def main():
    errors = []
    for distribution in metadata.distributions():
        for item in distribution.requires or []:
            requirement = Requirement(item)
            if requirement.marker and not requirement.marker.evaluate({'extra': ''}):
                continue
            try:
                installed = metadata.version(requirement.name)
                if requirement.specifier and Version(installed) not in requirement.specifier:
                    errors.append(f'{distribution.name}: {requirement}, installed {installed}')
            except metadata.PackageNotFoundError:
                errors.append(f'{distribution.name}: missing {requirement}')
    root = pathlib.Path('/app')
    hashfile = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    assert all(document.path.is_file() for document in DOCUMENTS)
    installers_absent = all(not (pathlib.Path(prefix) / 'lib/python3.12/site-packages/pip').exists()
                            for prefix in ['/usr/local', '/opt/venv'])
    assert installers_absent and not errors
    assert answer_repository_question('SHAP evaluation MLOps')['response_type'] == 'grounded_repository_answer'
    print(json.dumps({'source': {str(p.relative_to(root)): hashfile(p) for p in (root / 'api').rglob('*.py')},
                      'knowledge_documents': {d.relative_path: hashfile(d.path) for d in DOCUMENTS},
                      'python': sys.version, 'openssl': ssl.OPENSSL_VERSION,
                      'native_imports': True, 'installers_absent': installers_absent,
                      'dependency_errors': errors}, indent=2))


if __name__ == '__main__':
    main()
