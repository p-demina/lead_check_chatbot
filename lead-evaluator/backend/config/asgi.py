import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

django_asgi_app = get_asgi_application()

try:
    from channels.routing import ProtocolTypeRouter, URLRouter
    from channels.auth import AuthMiddlewareStack
    from django.urls import path
    from chat.consumers import ChatConsumer

    application = ProtocolTypeRouter(
        {
            "http": django_asgi_app,
            "websocket": AuthMiddlewareStack(
                URLRouter([path("ws/chat/", ChatConsumer.as_asgi())])
            ),
        }
    )
except Exception:
    # Si Channels no está instalado/configurado, devolvemos el ASGI app estándar.
    application = django_asgi_app

