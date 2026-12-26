"""Base class for tests that send requests to the web server."""
from cherrypy.test import helper
import portend


def wsgi_server_on_free_port(**conf):
    """CherryPy always uses the same port, so test files that run at the same time would clash."""
    return helper.LocalWSGISupervisor(**{**conf, 'port': portend.find_available_local_port()})


class WebCase(helper.CPWebCase):
    interactive = False
    available_servers = {'wsgi': wsgi_server_on_free_port}
