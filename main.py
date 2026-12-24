"""Arranque de Nexo en Android."""
import os, traceback

# todo se guarda en la memoria privada de la app; debe ir antes de importar nexo
os.environ["HOME"] = os.environ.get("ANDROID_PRIVATE", os.path.expanduser("~"))
try:
    import certifi
    os.environ["SSL_CERT_FILE"] = certifi.where()
except ImportError:
    pass

try:
    import nexo, movil
    movil.apply(vars(nexo))
    nexo.Nexo().run()
except Exception:
    traceback.print_exc()  # visible con: adb logcat -s python
    raise
