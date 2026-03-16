"""
Compatibility shim for pkg_resources to fix Resemblyzer dependency issue.
This provides the basic functionality that webrtcvad expects.
"""

try:
    import importlib.metadata as metadata
except ImportError:
    try:
        import importlib_metadata as metadata
    except ImportError:
        metadata = None

class Distribution:
    def __init__(self, name, version):
        self._name = name
        self._version = version
    
    @property
    def project_name(self):
        return self._name
    
    @property
    def version(self):
        return self._version

def require(spec):
    """Minimal implementation of pkg_resources.require"""
    return []

def get_distribution(spec):
    """Minimal implementation of pkg_resources.get_distribution"""
    if metadata:
        try:
            dist = metadata.distribution(spec)
            return Distribution(dist.metadata["Name"], dist.version)
        except:
            pass
    return Distribution(spec, "0.0.0")

# Add commonly used attributes
__version__ = "0.0.0"
