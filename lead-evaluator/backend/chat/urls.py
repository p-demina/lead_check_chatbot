from django.urls import path

from .views import ChatView, SessionView

urlpatterns = [
    path("session/", SessionView.as_view(), name="session-create"),
    path("chat/", ChatView.as_view(), name="chat-send"),
]

