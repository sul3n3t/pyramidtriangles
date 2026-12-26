"""Base class for tests that send requests to the web server."""

import socket
from typing import ClassVar

from cherrypy.test import helper


def wsgi_server_on_free_port(**conf):
    """CherryPy always uses the same port, so test files that run at the same time would clash."""
    with socket.create_server((conf['host'], 0)) as free:  # 0 makes the system choose a free port
        conf['port'] = free.getsockname()[1]
    return helper.LocalWSGISupervisor(**conf)


class WebCase(helper.CPWebCase):
    interactive = False
    available_servers: ClassVar = {'wsgi': wsgi_server_on_free_port}
