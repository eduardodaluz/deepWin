"""Registro das ações do DeepWin no journal do usuário.

As mensagens usam o identificador "deepwin":
    journalctl --user -t deepwin
"""
import syslog

IDENTIFIER = 'deepwin'


def log(message, error=False):
    # Sem /dev/log (por exemplo, em containers), o syslog descarta a mensagem.
    syslog.openlog(IDENTIFIER, syslog.LOG_PID, syslog.LOG_USER)
    syslog.syslog(syslog.LOG_ERR if error else syslog.LOG_INFO, message)
