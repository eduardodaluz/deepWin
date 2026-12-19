"""Opção de paisagem por tela, lida por bin/refresh-deepin-wallpaper.

Sem o arquivo, todas as telas recebem a mesma paisagem. Ativar grava
{"format": 1, "per_screen": true}; desativar remove o arquivo.
"""
import base64
import json
import os
from pathlib import Path
import tempfile

APP_ID = 'devedu.deepin-configs'


class WallpaperScreensError(RuntimeError):
    pass


class WallpaperScreens:
    def __init__(self, home=None, config_home=None):
        home = Path(home or Path.home())
        config = Path(config_home or os.environ.get('XDG_CONFIG_HOME', home / '.config'))
        self.path = config / APP_ID / 'wallpaper.json'

    def read(self):
        if self.path.is_symlink():
            raise WallpaperScreensError('A configuração de telas foi personalizada. Preserve ' + str(self.path) + '.')
        try:
            value = json.loads(self.path.read_text())
        except FileNotFoundError:
            return None
        except (OSError, ValueError) as error:
            raise WallpaperScreensError('Não foi possível ler ' + str(self.path) + '. Preserve-o antes de continuar.') from error
        if not isinstance(value, dict) or not isinstance(value.get('per_screen', False), bool):
            raise WallpaperScreensError('Formato desconhecido em ' + str(self.path) + '. Preserve-o antes de continuar.')
        return value

    def enabled(self):
        value = self.read()
        return bool(value and value.get('per_screen'))

    def capture(self):
        self.read()
        if not self.path.exists():
            return {'absent': True}
        return {'data': base64.b64encode(self.path.read_bytes()).decode()}

    def write(self, data):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(prefix='.wallpaper-', dir=self.path.parent)
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(data)
            os.chmod(name, 0o644)
            os.replace(name, self.path)
        finally:
            if os.path.exists(name):
                os.unlink(name)

    def configure(self, enabled):
        value = self.read() or {'format': 1}
        if enabled:
            value['per_screen'] = True
            self.write((json.dumps(value, indent=2) + '\n').encode())
        elif set(value) - {'format', 'per_screen'}:
            # Outras chaves pertencem ao usuário; só a opção volta ao padrão.
            value['per_screen'] = False
            self.write((json.dumps(value, indent=2) + '\n').encode())
        else:
            self.path.unlink(missing_ok=True)

    def restore(self, value):
        if value.get('absent'):
            self.path.unlink(missing_ok=True)
        else:
            self.write(base64.b64decode(value['data']))
